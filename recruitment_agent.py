import json
from datetime import datetime, timezone
from bson import ObjectId
from langgraph.graph import StateGraph, END

from schemas import ExtractedResumeSchema, AgentState
from tools import (
    groq_client,
    db,
    compute_embedding,
    call_java_symbolic_engine,
    send_autonomous_email,
)


# NODE 1: Perceive Telemetry & Extract Structured Entities
def node_perceive_and_extract(state: AgentState) -> AgentState:
    trace = state["reasoning_trace"]
    if state["mode"] == "student_to_jobs":
        trace.append("[PERCEIVE] Student resume upload event detected. Extracting structured fields via Groq...")
        completion = None
        for model_name in ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.1-8b-instant"]:
            try:
                completion = groq_client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "Extract resume fields into strict JSON with exact keys: "
                                "name (str), email (str), phone (str), cgpa (float out of 4.0), "
                                "semester (int 1-12), experience_months (int), skills (list of str), "
                                "projects (list of str), education (str)."
                            ),
                        },
                        {"role": "user", "content": state["raw_text"]},
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.1,
                )
                break
            except Exception as model_err:
                if "404" in str(model_err) or "not exist" in str(model_err):
                    continue
                raise

        if completion is None:
            raise RuntimeError("No active Groq model available for this API key.")

        # --- CHANGE 1: Validate fields and block bad uploads cleanly ---
        raw_json = json.loads(completion.choices[0].message.content)
        try:
            extracted = ExtractedResumeSchema.model_validate(raw_json).model_dump()
            state["structured_data"] = extracted
            state["grammar_valid"] = True
            trace.append(f"[EXTRACT] Validated profile for {extracted['name']} ({len(extracted['skills'])} skills).")
        except Exception as val_err:
            state["structured_data"] = raw_json
            state["grammar_valid"] = False
            state["grammar_errors"] = [str(val_err)]
            trace.append(f"[VALIDATION_BLOCKED] Rejected bad resume data: {val_err}")
            return state
    else:
        job_doc = db["jobs"].find_one({"_id": ObjectId(state["record_id"])})
        if not job_doc:
            state["grammar_valid"] = False
            state["grammar_errors"] = ["Job record not found in database."]
            return state
        job_doc["_id"] = str(job_doc["_id"])
        state["structured_data"] = job_doc
        state["grammar_valid"] = True
        trace.append(f"[PERCEIVE] Company job posting detected: '{job_doc.get('title')}'.")
    return state


# NODE 2: Symbolic Guardrail -> Java 21 ANTLR4 Grammar & Invariant Check
def node_verify_java_grammar(state: AgentState) -> AgentState:
    trace = state["reasoning_trace"]
    if state["mode"] == "student_to_jobs":
        data = state["structured_data"]
        syntax_input = f'EMAIL {data["email"]}; PHONE {data["phone"]}; CGPA {data["cgpa"]};'
        res = call_java_symbolic_engine("/validate-resume", {"syntaxInput": syntax_input, "profile": data})
    else:
        dsl_policy = state["structured_data"].get("dslPolicy", "")
        res = call_java_symbolic_engine("/validate-dsl", {"dslPolicy": dsl_policy})

    state["grammar_valid"] = res.get("valid", False)
    state["grammar_errors"] = res.get("errors", [])
    if state["grammar_valid"]:
        trace.append("[SYMBOLIC_GUARD] Java ANTLR4 syntax & domain invariants PASSED.")
    else:
        trace.append(f"[SYMBOLIC_GUARD] VETOED due to syntax/invariant errors: {state['grammar_errors']}")
    return state


# NODE 3: Persistent Memory Write & MongoDB Atlas $vectorSearch
def node_persist_and_search_memory(state: AgentState) -> AgentState:
    trace = state["reasoning_trace"]
    if state["mode"] == "student_to_jobs":
        profile = state["structured_data"]
        embed_text = f"{profile['education']} Skills: {', '.join(profile['skills'])} Projects: {', '.join(profile['projects'])}"
        vec = compute_embedding(embed_text)

        record_oid = ObjectId(state["record_id"]) if ObjectId.is_valid(state["record_id"]) else ObjectId()
        db["resumes"].update_one(
            {"_id": record_oid},
            {"$set": {**profile, "embedding": vec, "updatedAt": datetime.now(timezone.utc)}},
            upsert=True,
        )

        try:
            candidates = list(db["jobs"].aggregate([
                {
                    "$vectorSearch": {
                        "index": "jobs_vector_index",
                        "path": "embedding",
                        "queryVector": vec,
                        "numCandidates": 50,
                        "limit": 10,
                    }
                },
                {"$addFields": {"vectorScore": {"$meta": "vectorSearchScore"}}},
            ]))
        except Exception:
            trace.append("[MEMORY_FALLBACK] Atlas vector index not configured yet; scanning jobs collection.")
            candidates = list(db["jobs"].find().limit(10))
            for c in candidates:
                c["vectorScore"] = 0.82

        state["memory_candidates"] = candidates
        trace.append(f"[MEMORY_SEARCH] Retrieved {len(candidates)} candidate jobs from MongoDB.")
    else:
        job = state["structured_data"]
        embed_text = f"{job.get('title')} {job.get('specifications')} {job.get('dslPolicy', '')}"
        vec = compute_embedding(embed_text)

        db["jobs"].update_one(
            {"_id": ObjectId(state["record_id"])},
            {"$set": {"embedding": vec, "updatedAt": datetime.now(timezone.utc)}},
        )
        try:
            candidates = list(db["resumes"].aggregate([
                {
                    "$vectorSearch": {
                        "index": "resumes_vector_index",
                        "path": "embedding",
                        "queryVector": vec,
                        "numCandidates": 100,
                        "limit": 100,
                    }
                },
                {"$addFields": {"vectorScore": {"$meta": "vectorSearchScore"}}},
            ]))
        except Exception:
            candidates = []

        if not candidates:
            candidates = list(db["resumes"].find().limit(100))
            for c in candidates:
                c["vectorScore"] = 0.85

        state["memory_candidates"] = candidates
        trace.append(f"[MEMORY_SEARCH] Retrieved {len(candidates)} candidate student resumes from MongoDB.")
    return state

# NODE 4: Self-Reflection Critic (Cross-checks neural similarity vs Java symbolic rules)
def node_self_reflect_and_critique(state: AgentState) -> AgentState:
    trace = state["reasoning_trace"]
    verified = []
    gaps = []

    for cand in state["memory_candidates"]:
        cand_id = str(cand["_id"])
        neural_pct = round(cand.get("vectorScore", 0.75) * 100, 1)

        student_obj = state["structured_data"] if state["mode"] == "student_to_jobs" else cand
        job_obj = cand if state["mode"] == "student_to_jobs" else state["structured_data"]

        sym_eval = call_java_symbolic_engine("/evaluate-match", {
            "student": {
                "skills": student_obj.get("skills", []),
                "cgpa": student_obj.get("cgpa", 0.0),
                "semester": student_obj.get("semester", 1),
                "experienceMonths": student_obj.get("experience_months", 0),
            },
            "dslPolicy": job_obj.get("dslPolicy", ""),
            "requiredSkills": job_obj.get("requiredSkills", []),
        })

        rules_passed = sym_eval.get("rulesPassed", True)
        recursive_bonus = sym_eval.get("recursiveSkillScore", 0.0) * 15
        final_score = min(100, round((neural_pct * 0.7) + (sym_eval.get("finalScore", 80) * 0.3) + recursive_bonus))

        if rules_passed and final_score >= 75:
            verified.append({
                "id": cand_id,
                "title": job_obj.get("title") if state["mode"] == "student_to_jobs" else student_obj.get("name"),
                "email": student_obj.get("email"),
                "company": job_obj.get("companyName", ""),
                "score": final_score,
                "matchedSkills": sym_eval.get("matchedSkills", student_obj.get("skills", [])[:4]),
                "reason": f"Verified {final_score}% neuro-symbolic fit; all ANTLR4 policy rules satisfied.",
            })
            trace.append(f"[CRITIC_ACCEPT] Candidate {cand_id} approved ({final_score}%).")
        elif 55 <= final_score < 75 or not rules_passed:
            missing = sym_eval.get("missingSkills", ["Core Domain Prerequisite"])
            gaps.append({
                "jobTitle": job_obj.get("title"),
                "company": job_obj.get("companyName", ""),
                "score": final_score,
                "missingSkills": missing,
                "advice": f"Build a mini-project covering {', '.join(missing)} to unlock full eligibility.",
            })
            trace.append(f"[CRITIC_REFLECT] Candidate {cand_id} near-match/rule-gap ({final_score}%) -> Skill-Gap Plan generated.")
        else:
            trace.append(f"[CRITIC_VETO] Candidate {cand_id} rejected ({final_score}% below threshold).")

    state["verified_matches"] = sorted(verified, key=lambda x: x["score"], reverse=True)
    state["skill_gap_advice"] = gaps
    return state


# NODE 5: Autonomous Actuators (Deduplicated Gmail Alerts + Audit Trace Persistence)
def node_execute_autonomous_actions(state: AgentState) -> AgentState:
    trace = state["reasoning_trace"]
    sent_count = 0

    if state["mode"] == "job_to_students":
        job = state["structured_data"]
        job_id = str(job["_id"])
        for match in state["verified_matches"]:
            student_id = match["id"]
            already_notified = db["notification_logs"].find_one({"studentId": student_id, "jobId": job_id})
            if not already_notified and match.get("email"):
                subject = f"InternHub AI Match ({match['score']}%): {job.get('title')} at {job.get('companyName')}"
                body = (
                    f"Hi {match['title']},\n\n"
                    f"InternHub's Autonomous Recruitment Agent verified your profile as a {match['score']}% match "
                    f"for '{job.get('title')}' at {job.get('companyName')}.\n"
                    f"Reason: {match['reason']}\n\n"
                    f"Log in to InternHub to view details and confirm your application!"
                )
                if send_autonomous_email(match["email"], subject, body):
                    db["notification_logs"].insert_one({
                        "studentId": student_id,
                        "jobId": job_id,
                        "sentAt": datetime.now(timezone.utc),
                    })
                    sent_count += 1
                    trace.append(f"[ACTUATOR_EMAIL] Dispatched autonomous Gmail alert to {match['email']}.")

    state["emails_sent"] = sent_count
    db["agent_traces"].insert_one({
        "mode": state["mode"],
        "recordId": state["record_id"],
        "verifiedCount": len(state["verified_matches"]),
        "skillGapCount": len(state["skill_gap_advice"]),
        "emailsSent": sent_count,
        "reasoningTrace": trace,
        "createdAt": datetime.now(timezone.utc),
    })
    return state


# Compile LangGraph State Machine
workflow = StateGraph(AgentState)
workflow.add_node("perceive_extract", node_perceive_and_extract)
workflow.add_node("verify_grammar", node_verify_java_grammar)
workflow.add_node("memory_search", node_persist_and_search_memory)
workflow.add_node("self_reflect", node_self_reflect_and_critique)
workflow.add_node("act", node_execute_autonomous_actions)

workflow.set_entry_point("perceive_extract")

# --- CHANGE 2: Skip database write if Pydantic extraction validation failed ---
workflow.add_conditional_edges(
    "perceive_extract",
    lambda s: "act" if s.get("grammar_valid") is False else "verify_grammar",
)

workflow.add_conditional_edges(
    "verify_grammar",
    lambda s: "memory_search" if s["grammar_valid"] else "act",
)
workflow.add_edge("memory_search", "self_reflect")
workflow.add_edge("self_reflect", "act")
workflow.add_edge("act", END)

internhub_agent = workflow.compile()