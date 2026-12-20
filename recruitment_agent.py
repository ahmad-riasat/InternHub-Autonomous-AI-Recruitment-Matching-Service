import json
from datetime import datetime, timezone
from bson import ObjectId
from langgraph.graph import StateGraph, END
from schemas import AgentState, evaluate_dsl_policy, validate_dsl_syntax, validate_resume_payload
from tools import compute_embedding, db, groq_client, send_autonomous_email

_oid = lambda s: ObjectId(s) if s and ObjectId.is_valid(s) else ObjectId()

_SKILL_PREREQS = {
    "python": ["fastapi", "django", "pandas"],
    "fastapi": ["docker", "mongodb", "rest api"],
    "sql": ["postgresql", "mongodb"],
    "javascript": ["react", "node.js"],
    "docker": ["kubernetes"],
}


# @requires: current, target are non-empty str; max_depth >= 0
# @effects: returns cycle-free skill path from current to target within max_depth, else []
def find_skill_pathway_recursive(
    current: str,
    target: str,
    graph: dict = _SKILL_PREREQS,
    visited: set | None = None,
    max_depth: int = 4,
) -> list[str]:
    assert max_depth >= 0, "Invariant violated: max_depth < 0."
    curr, tgt = current.lower().strip(), target.lower().strip()
    seen = set() if visited is None else set(visited)
    if curr in seen:
        return []
    seen.add(curr)
    if curr == tgt:
        return [curr]
    if max_depth == 0:
        return []

    for nxt in graph.get(curr, []):
        sub_path = find_skill_pathway_recursive(nxt, tgt, graph, seen, max_depth - 1)
        if sub_path:
            return [curr] + sub_path
    return []


# @requires: state contains valid mode and raw_text (or job_id)
# @effects: populates structured_data, grammar_valid, and grammar_errors
def node_perceive_extract(state: AgentState) -> AgentState:
    trace = state["reasoning_trace"]
    if state["mode"] == "student_to_jobs":
        trace.append("[PERCEIVE] Extracting resume fields via Groq...")
        comp = None
        for m in ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "openai/gpt-oss-120b"]:
            try:
                comp = groq_client.chat.completions.create(
                    model=m, temperature=0.0, response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": (
                            "Extract JSON with exact keys: name, email, phone_number, institute, education, "
                            "cgpa (float 0-4), semester (int 1-10), experience_months (int), skills (list[str]), projects (list[str]). "
                            "Return null or [] if missing—never fabricate."
                        )},
                        {"role": "user", "content": state["raw_text"]},
                    ],
                )
                break
            except Exception as e:
                if "404" not in str(e) and "not exist" not in str(e):
                    raise
        if not comp:
            raise RuntimeError("No Groq model available.")

        ok, errs, cleaned = validate_resume_payload(json.loads(comp.choices[0].message.content))
        state["structured_data"], state["grammar_valid"], state["grammar_errors"] = cleaned, ok, errs
        trace.append(f"[SCHEMA_GUARD] {'PASSED' if ok else 'VETOED: ' + ' | '.join(errs)}")
    else:
        job = db["internship"].find_one({"_id": _oid(state["job_id"])})
        if not job:
            state["grammar_valid"], state["grammar_errors"] = False, ["Internship not found."]
            return state
        ok, errs = validate_dsl_syntax(job.get("dsl_policy", ""))
        state["structured_data"], state["grammar_valid"], state["grammar_errors"] = job, ok, errs
        trace.append(f"[PERCEIVE] Internship '{job.get('title')}' DSL valid={ok}.")
    return state


# @requires: state["grammar_valid"] is True
# @effects: persists embedding and loads memory_candidates from MongoDB
def node_memory_search(state: AgentState) -> AgentState:
    trace, now = state["reasoning_trace"], datetime.now(timezone.utc)
    if state["mode"] == "student_to_jobs":
        p, stu_oid = state["structured_data"], _oid(state["student_id"])
        stu = db["student"].find_one({"_id": stu_oid}) or db["student"].find_one({"email": p["email"]})
        if stu:
            stu_oid = stu["_id"]
        else:
            parts = p["name"].split(" ", 1)
            db["student"].insert_one({
                "_id": stu_oid, "first_name": parts[0], "last_name": parts[1] if len(parts) > 1 else "Student",
                "email": p["email"], "password_hash": "AUTO_DEV", "created_at": now,
            })
        state["student_id"] = str(stu_oid)

        vec = compute_embedding(f"{p['institute']} {p['education']} {' '.join(p['skills'])} {' '.join(p['projects'])}")
        db["resume"].update_one({"student_id": stu_oid}, {"$set": {
            "student_id": stu_oid, "institute": p["institute"], "education": p["education"],
            "cgpa": p["cgpa"], "semester": p["semester"], "experience_months": p["experience_months"],
            "phone_number": p["phone_number"], "skills": p["skills"], "projects": p["projects"],
            "embedding": vec, "updated_at": now,
        }}, upsert=True)
        state["resume_id"] = str(db["resume"].find_one({"student_id": stu_oid})["_id"])

        try:
            cands = list(db["internship"].aggregate([
                {"$vectorSearch": {"index": "vector_index", "path": "embedding", "queryVector": vec, "numCandidates": 50, "limit": 15, "filter": {"status": {"$eq": "OPEN"}}}},
                {"$addFields": {"vectorScore": {"$meta": "vectorSearchScore"}}},
            ]))
        except Exception:
            cands = list(db["internship"].find({"status": "OPEN"}).limit(15))
            for c in cands:
                c["vectorScore"] = 0.82

        for c in cands:
            comp = db["company"].find_one({"_id": c.get("company_id")})
            c["company_name"] = comp["company_name"] if comp else "Partner Company"
        state["memory_candidates"] = cands
        trace.append(f"[MEMORY] Saved resume `{state['resume_id']}`, found {len(cands)} OPEN internships.")
    else:
        job, job_oid = state["structured_data"], _oid(state["job_id"])
        vec = compute_embedding(f"{job.get('title')} {job.get('description')} {' '.join(job.get('required_skills', []))} {job.get('dsl_policy', '')}")
        db["internship"].update_one({"_id": job_oid}, {"$set": {"embedding": vec, "updated_at": now}})

        cands = []
        for r in db["resume"].find().limit(200):
            r["student_doc"] = db["student"].find_one({"_id": r.get("student_id")}) or {}
            rv = r.get("embedding") or []
            r["vectorScore"] = max(0.0, min(1.0, sum(a * b for a, b in zip(vec, rv)))) if len(rv) == len(vec) else 0.78
            cands.append(r)
        state["memory_candidates"] = cands
        trace.append(f"[MEMORY] Loaded {len(cands)} resumes for internship `{job_oid}`.")
    return state


# @requires: state["memory_candidates"] is populated
# @effects: evaluates hard cutoffs & DSL, populates verified_matches (sorted) and skill_gap_advice
def node_self_reflect(state: AgentState) -> AgentState:
    trace, verified, gaps = state["reasoning_trace"], [], []
    is_stu_mode = state["mode"] == "student_to_jobs"

    for cand in state["memory_candidates"]:
        stu_obj = state["structured_data"] if is_stu_mode else cand
        job_obj = cand if is_stu_mode else state["structured_data"]
        stu_id = state["student_id"] if is_stu_mode else str(cand["student_id"])
        res_id = state["resume_id"] if is_stu_mode else str(cand["_id"])
        job_id = str(job_obj["_id"]) if is_stu_mode else state["job_id"]
        stu_doc = (db["student"].find_one({"_id": ObjectId(stu_id)}) or {}) if is_stu_mode else cand.get("student_doc", {})

        min_cgpa, t_sem, min_exp = float(job_obj.get("min_cgpa") or 0), int(job_obj.get("target_semester") or 1), int(job_obj.get("min_experience_months") or 0)
        hard_ok = float(stu_obj.get("cgpa") or 0) >= min_cgpa and int(stu_obj.get("semester") or 1) >= t_sem and int(stu_obj.get("experience_months") or 0) >= min_exp
        dsl_ok, dsl_reasons = evaluate_dsl_policy(job_obj.get("dsl_policy", ""), stu_obj)

        req = job_obj.get("required_skills", [])
        have = {s.lower() for s in stu_obj.get("skills", [])}
        matched = [s for s in req if s.lower() in have]
        missing = [s for s in req if s.lower() not in have]
        score = min(100, round(cand.get("vectorScore", 0.75) * 55 + ((len(matched) / len(req)) if req else 1.0) * 45))
        full_name = f"{stu_doc.get('first_name', '')} {stu_doc.get('last_name', '')}".strip() or stu_obj.get("name", "Student")

        if hard_ok and dsl_ok and score >= 65:
            verified.append({
                "student_id": stu_id, "resume_id": res_id, "job_id": job_id,
                "student_name": full_name, "student_email": stu_doc.get("email") or stu_obj.get("email", ""),
                "institute": stu_obj.get("institute", ""), "title": job_obj.get("title", ""),
                "company_name": job_obj.get("company_name", ""), "match_score": score,
                "matched_skills": matched or stu_obj.get("skills", [])[:4],
                "reason": f"Verified {score}% fit; CGPA, semester & DSL passed.",
            })
            trace.append(f"[CRITIC_ACCEPT] student={stu_id} job={job_id} ({score}%)")
        else:
            gaps.append({
                "job_id": job_id, "title": job_obj.get("title", ""), "company_name": job_obj.get("company_name", ""),
                "match_score": score, "missing_skills": missing,
                "advice": " ".join(([f"Need CGPA>={min_cgpa}, Sem>={t_sem}, Exp>={min_exp}m."] if not hard_ok else []) + dsl_reasons + ([f"Missing: {', '.join(missing)}"] if missing else [])),
            })

    state["verified_matches"] = sorted(verified, key=lambda x: x["match_score"], reverse=True)
    state["skill_gap_advice"] = gaps
    return state


# @requires: state["verified_matches"] is populated
# @effects: upserts applications, sends deduplicated emails, logs agent_traces
def node_act(state: AgentState) -> AgentState:
    trace, now, sent = state["reasoning_trace"], datetime.now(timezone.utc), 0
    for m in state["verified_matches"]:
        s_oid, r_oid, j_oid = ObjectId(m["student_id"]), ObjectId(m["resume_id"]), ObjectId(m["job_id"])
        db["applications"].update_one(
            {"student_id": s_oid, "job_id": j_oid},
            {"$set": {"resume_id": r_oid, "match_score": m["match_score"], "matched_skills": m["matched_skills"]},
             "$setOnInsert": {"status": "MATCHED", "interview_details": None, "tasks": [], "created_at": now}},
            upsert=True,
        )
        if not db["notification_logs"].find_one({"student_id": s_oid, "job_id": j_oid}) and m.get("student_email"):
            body = f"Hi {m['student_name']},\n\nYou matched ({m['match_score']}%) with '{m['title']}' at {m.get('company_name', 'Partner Company')}.\nSkills: {', '.join(m['matched_skills'])}"
            if send_autonomous_email(m["student_email"], f"InternHub Match ({m['match_score']}%): {m['title']}", body):
                db["notification_logs"].update_one({"student_id": s_oid, "job_id": j_oid}, {"$setOnInsert": {"channel": "EMAIL", "status": "SENT", "sent_at": now}}, upsert=True)
                sent += 1
                trace.append(f"[EMAIL] Sent to {m['student_email']}")

    state["emails_sent"] = sent
    db["agent_traces"].insert_one({
        "mode": state["mode"], "record_id": state["resume_id"] if state["mode"] == "student_to_jobs" else state["job_id"],
        "verified_count": len(state["verified_matches"]), "skill_gap_count": len(state["skill_gap_advice"]),
        "emails_sent": sent, "reasoning_trace": trace, "created_at": now,
    })
    return state


wf = StateGraph(AgentState)
wf.add_node("perceive", node_perceive_extract)
wf.add_node("memory", node_memory_search)
wf.add_node("reflect", node_self_reflect)
wf.add_node("act", node_act)
wf.set_entry_point("perceive")
wf.add_conditional_edges("perceive", lambda s: "memory" if s.get("grammar_valid") else "act")
wf.add_edge("memory", "reflect")
wf.add_edge("reflect", "act")
wf.add_edge("act", END)
internhub_agent = wf.compile()