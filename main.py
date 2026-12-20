from datetime import datetime, timezone
from typing import Optional
from bson import ObjectId
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from recruitment_agent import internhub_agent
from schemas import InternshipCreatePayload
from tools import compute_embedding, db, extract_text_from_pdf_bytes
from zone_worker import run_concurrent_stream

app = FastAPI(title="InternHub AI Agent Microservice", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


class StudentTextPayload(BaseModel):
    student_id: Optional[str] = None
    raw_text: str


@app.get("/health")
def health():
    return {"status": "listening", "collections": sorted(db.list_collection_names()), "ts": datetime.now(timezone.utc)}


@app.post("/api/v1/student/match-text")
def match_student_text(payload: StudentTextPayload):
    sid = payload.student_id if (payload.student_id and ObjectId.is_valid(payload.student_id)) else str(ObjectId())
    res = internhub_agent.invoke({
        "mode": "student_to_jobs", "student_id": sid, "resume_id": "", "job_id": "",
        "raw_text": payload.raw_text, "structured_data": {}, "grammar_valid": False,
        "grammar_errors": [], "memory_candidates": [], "verified_matches": [],
        "skill_gap_advice": [], "emails_sent": 0, "reasoning_trace": [],
    })
    if not res["grammar_valid"]:
        raise HTTPException(422, detail={"status": "VALIDATION_FAILED", "message": " ".join(res["grammar_errors"]), "errors": res["grammar_errors"]})
    return {
        "status": "MATCHED", "student_id": res["student_id"], "resume_id": res["resume_id"],
        "extracted_profile": res["structured_data"], "verified_matches": res["verified_matches"],
        "skill_gap_advice": res["skill_gap_advice"], "reasoning_trace": res["reasoning_trace"],
    }


@app.post("/api/v1/student/match-pdf")
async def match_student_pdf(file: UploadFile = File(...), student_id: Optional[str] = Form(None)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, detail="Only PDF files are supported.")
    raw_text = extract_text_from_pdf_bytes(await file.read())
    if not raw_text:
        raise HTTPException(400, detail="Could not extract text from PDF.")
    return match_student_text(StudentTextPayload(student_id=student_id, raw_text=raw_text))


@app.post("/api/v1/company/internships")
def create_and_match_internship(payload: InternshipCreatePayload):
    now = datetime.now(timezone.utc)
    cid = ObjectId(payload.company_id) if payload.company_id else ObjectId()
    if not payload.company_id:
        db["company"].insert_one({
            "_id": cid, "company_name": payload.company_name or "Partner Tech Corp",
            "industry": "Technology", "location": "Pakistan", "website": "https://internhub.local",
            "contact_email": f"hr_{cid}@internhub.local", "password_hash": "AUTO_DEV", "verified": True, "created_at": now,
        })

    jid = ObjectId()
    job_doc = {
        "_id": jid, "company_id": cid, "title": payload.title, "description": payload.description,
        "duration": payload.duration, "internship_mode": payload.internship_mode,
        "required_skills": payload.required_skills, "min_cgpa": payload.min_cgpa,
        "target_semester": payload.target_semester, "min_experience_months": payload.min_experience_months,
        "stipend": payload.stipend, "status": "OPEN", "dsl_policy": payload.dsl_policy,
        "embedding": compute_embedding(f"{payload.title} {payload.description} {' '.join(payload.required_skills)} {payload.dsl_policy}"),
        "updated_at": now,
    }
    db["internship"].insert_one(job_doc)

    res = internhub_agent.invoke({
        "mode": "job_to_students", "student_id": "", "resume_id": "", "job_id": str(jid),
        "raw_text": f"{payload.title}\n{payload.description}", "structured_data": job_doc,
        "grammar_valid": False, "grammar_errors": [], "memory_candidates": [],
        "verified_matches": [], "skill_gap_advice": [], "emails_sent": 0, "reasoning_trace": [],
    })
    return {
        "status": "PUBLISHED_AND_MATCHED", "company_id": str(cid), "job_id": str(jid),
        "verified_matches": res["verified_matches"], "emails_sent": res["emails_sent"],
        "reasoning_trace": res["reasoning_trace"],
    }


@app.post("/api/v1/company/match-internship/{job_id}")
def trigger_existing_internship(job_id: str, bg: BackgroundTasks):
    if not ObjectId.is_valid(job_id): raise HTTPException(400, detail="Invalid job_id.")
    job = db["internship"].find_one({"_id": ObjectId(job_id)})
    if not job: raise HTTPException(404, detail="Internship not found.")
    bg.add_task(internhub_agent.invoke, {
        "mode": "job_to_students", "student_id": "", "resume_id": "", "job_id": job_id,
        "raw_text": f"{job.get('title', '')}\n{job.get('description', '')}", "structured_data": job,
        "grammar_valid": False, "grammar_errors": [], "memory_candidates": [],
        "verified_matches": [], "skill_gap_advice": [], "emails_sent": 0, "reasoning_trace": [],
    })
    return {"status": "DISPATCHED", "job_id": job_id}
class StreamSimulationPayload(BaseModel):
    num_workers: int = 4


@app.post("/api/v1/stream/simulate")
def simulate_concurrent_stream(payload: StreamSimulationPayload = StreamSimulationPayload()):
    """
    Demo endpoint: feeds a simulated live stream (including intentional duplicates)
    into N parallel ZoneAgentWorker threads executing AST DSL rules.
    """
    sample_job = {
        "job_id": "job_101",
        "title": "AI & Backend Intern",
        "dsl_policy": 'IF CGPA >= 3.2 AND SKILLS CONTAINS ("Python", "FastAPI") THEN BOOST 10 ELSE LOG "Low priority"',
    }
    sample_events = [
        {"student": {"student_id": "stu_1", "name": "Ayesha", "cgpa": 3.8, "semester": 7, "skills": ["Python", "FastAPI", "Docker"]}, "job": sample_job, "base_score": 78},
        {"student": {"student_id": "stu_1", "name": "Ayesha", "cgpa": 3.8, "semester": 7, "skills": ["Python", "FastAPI", "Docker"]}, "job": sample_job, "base_score": 78},  # intentional duplicate
        {"student": {"student_id": "stu_2", "name": "Bilal", "cgpa": 2.9, "semester": 5, "skills": ["HTML", "CSS"]}, "job": sample_job, "base_score": 60},
        {"student": {"student_id": "stu_3", "name": "Hamza", "cgpa": 3.5, "semester": 6, "skills": ["Python", "FastAPI"]}, "job": sample_job, "base_score": 74},
        {"student": {"student_id": "stu_3", "name": "Hamza", "cgpa": 3.5, "semester": 6, "skills": ["Python", "FastAPI"]}, "job": sample_job, "base_score": 74},  # intentional duplicate
        {"student": {"student_id": "stu_4", "name": "Sara", "cgpa": 3.6, "semester": 8, "skills": ["Python", "FastAPI", "MongoDB"]}, "job": sample_job, "base_score": 82},
    ]
    return run_concurrent_stream(sample_events, num_workers=max(1, min(payload.num_workers, 8)))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)