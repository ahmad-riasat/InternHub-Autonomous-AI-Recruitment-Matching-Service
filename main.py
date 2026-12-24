from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from bson import ObjectId
from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from recruitment_agent import internhub_agent
from schemas import InternshipCreatePayload
from tools import compute_embedding, db, extract_text_from_pdf_bytes
from zone_worker import run_concurrent_stream

app: FastAPI = FastAPI(title="InternHub AI Agent Microservice", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StudentTextPayload(BaseModel):
    student_id: Optional[str] = None
    raw_text: str = Field(..., min_length=1, description="Extracted or pasted resume text")


class StreamSimulationPayload(BaseModel):
    num_workers: int = Field(default=4, ge=1, le=8, description="Number of concurrent worker threads (1-8)")


# @param none
# @requires MongoDB database handle `db` is initialized and reachable.
# @effects returns a dict containing:
#          - "status": "listening"
#          - "collections": sorted list of collection names currently in `db`
#          - "ts": current UTC datetime
#          Does not modify any database state.
@app.get("/health", response_model=Dict[str, Any])
def health() -> Dict[str, Any]:
    collections: List[str] = sorted(db.list_collection_names())
    result: Dict[str, Any] = {
        "status": "listening",
        "collections": collections,
        "ts": datetime.now(timezone.utc),
    }
    assert result["status"] == "listening"
    assert isinstance(result["collections"], list)
    return result


# @param payload request body containing raw resume text and optional student_id
# @requires payload.raw_text is non-empty and contains non-whitespace characters.
# @effects invokes `internhub_agent` in "student_to_jobs" mode using `payload.student_id`
#          if it is a valid MongoDB ObjectId string, or a newly generated ObjectId otherwise.
#          - If agent grammar validation fails (`grammar_valid` is False), raises
#            HTTPException(422) with validation error details.
#          - Otherwise, returns a dict with `status == "MATCHED"`, `student_id`,
#            `resume_id`, `extracted_profile`, `verified_matches`, `skill_gap_advice`,
#            and `reasoning_trace`.
@app.post("/api/v1/student/match-text", response_model=Dict[str, Any])
def match_student_text(payload: StudentTextPayload) -> Dict[str, Any]:
    if not payload.raw_text or not payload.raw_text.strip():
        raise HTTPException(400, detail="raw_text must be non-empty.")

    sid: str = (
        payload.student_id
        if (payload.student_id and ObjectId.is_valid(payload.student_id))
        else str(ObjectId())
    )

    res: Dict[str, Any] = internhub_agent.invoke({
        "mode": "student_to_jobs",
        "student_id": sid,
        "resume_id": "",
        "job_id": "",
        "raw_text": payload.raw_text,
        "structured_data": {},
        "grammar_valid": False,
        "grammar_errors": [],
        "memory_candidates": [],
        "verified_matches": [],
        "skill_gap_advice": [],
        "emails_sent": 0,
        "reasoning_trace": [],
    })

    if not res["grammar_valid"]:
        raise HTTPException(
            422,
            detail={
                "status": "VALIDATION_FAILED",
                "message": " ".join(res["grammar_errors"]),
                "errors": res["grammar_errors"],
            },
        )

    response: Dict[str, Any] = {
        "status": "MATCHED",
        "student_id": res["student_id"],
        "resume_id": res["resume_id"],
        "extracted_profile": res["structured_data"],
        "verified_matches": res["verified_matches"],
        "skill_gap_advice": res["skill_gap_advice"],
        "reasoning_trace": res["reasoning_trace"],
    }
    assert response["status"] == "MATCHED"
    assert isinstance(response["verified_matches"], list)
    assert isinstance(response["reasoning_trace"], list)
    return response


# @param file uploaded PDF resume file
# @param student_id optional MongoDB ObjectId string identifying the student
# @requires `file` is a readable, non-empty upload whose filename ends with ".pdf"
#           (case-insensitive) and contains extractable text.
# @effects reads `file` bytes in memory without writing to disk, extracts text via
#          `extract_text_from_pdf_bytes`, and delegates to `match_student_text`.
#          - Raises HTTPException(400) if the file is not a PDF, is empty, or yields no text.
#          - Otherwise, returns the same MATCHED dict produced by `match_student_text`
#            (or propagates HTTPException(422) if grammar validation fails).
@app.post("/api/v1/student/match-pdf", response_model=Dict[str, Any])
async def match_student_pdf(
    file: UploadFile = File(...),
    student_id: Optional[str] = Form(None),
) -> Dict[str, Any]:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, detail="Only PDF files are supported.")

    file_bytes: bytes = await file.read()
    if not file_bytes:
        raise HTTPException(400, detail="Uploaded PDF file is empty.")

    raw_text: str = extract_text_from_pdf_bytes(file_bytes)
    if not raw_text or not raw_text.strip():
        raise HTTPException(400, detail="Could not extract text from PDF.")

    result: Dict[str, Any] = match_student_text(
        StudentTextPayload(student_id=student_id, raw_text=raw_text)
    )
    assert result["status"] == "MATCHED"
    return result


# @param payload validated internship creation data
# @requires payload.title and payload.description are non-empty;
#           if payload.company_id is provided, it is a valid MongoDB ObjectId string.
# @modifies db["company"] (if company_id is omitted), db["internship"]
# @effects
#          - If payload.company_id is None/empty, inserts a new default company document
#            into `db["company"]` with a fresh ObjectId.
#          - Computes a vector embedding for the internship and inserts the new OPEN
#            internship document into `db["internship"]`.
#          - Synchronously invokes `internhub_agent` in "job_to_students" mode.
#          - Returns a dict with `status == "PUBLISHED_AND_MATCHED"`, `company_id`,
#            `job_id`, `verified_matches`, `emails_sent >= 0`, and `reasoning_trace`.
@app.post("/api/v1/company/internships", response_model=Dict[str, Any])
def create_and_match_internship(payload: InternshipCreatePayload) -> Dict[str, Any]:
    if not payload.title.strip() or not payload.description.strip():
        raise HTTPException(400, detail="title and description must be non-empty.")
    if payload.company_id and not ObjectId.is_valid(payload.company_id):
        raise HTTPException(400, detail="invalid company_id format.")

    now: datetime = datetime.now(timezone.utc)
    cid: ObjectId = ObjectId(payload.company_id) if payload.company_id else ObjectId()

    if not payload.company_id:
        db["company"].insert_one({
            "_id": cid,
            "company_name": payload.company_name or "Partner Tech Corp",
            "industry": "Technology",
            "location": "Pakistan",
            "website": "https://internhub.local",
            "contact_email": f"hr_{cid}@internhub.local",
            "password_hash": "AUTO_DEV",
            "verified": True,
            "created_at": now,
        })

    jid: ObjectId = ObjectId()
    embedding_text: str = (
        f"{payload.title} {payload.description} {' '.join(payload.required_skills)} {payload.dsl_policy}"
    )
    job_doc: Dict[str, Any] = {
        "_id": jid,
        "company_id": cid,
        "title": payload.title,
        "description": payload.description,
        "duration": payload.duration,
        "internship_mode": payload.internship_mode,
        "required_skills": payload.required_skills,
        "min_cgpa": payload.min_cgpa,
        "target_semester": payload.target_semester,
        "min_experience_months": payload.min_experience_months,
        "stipend": payload.stipend,
        "status": "OPEN",
        "dsl_policy": payload.dsl_policy,
        "embedding": compute_embedding(embedding_text),
        "updated_at": now,
    }
    insert_result = db["internship"].insert_one(job_doc)
    assert insert_result.inserted_id == jid

    res: Dict[str, Any] = internhub_agent.invoke({
        "mode": "job_to_students",
        "student_id": "",
        "resume_id": "",
        "job_id": str(jid),
        "raw_text": f"{payload.title}\n{payload.description}",
        "structured_data": job_doc,
        "grammar_valid": False,
        "grammar_errors": [],
        "memory_candidates": [],
        "verified_matches": [],
        "skill_gap_advice": [],
        "emails_sent": 0,
        "reasoning_trace": [],
    })

    response: Dict[str, Any] = {
        "status": "PUBLISHED_AND_MATCHED",
        "company_id": str(cid),
        "job_id": str(jid),
        "verified_matches": res["verified_matches"],
        "emails_sent": int(res["emails_sent"]),
        "reasoning_trace": res["reasoning_trace"],
    }
    assert response["status"] == "PUBLISHED_AND_MATCHED"
    assert response["emails_sent"] >= 0
    return response


# @param job_id string identifier of an existing internship document
# @param bg FastAPI BackgroundTasks queue
# @requires `job_id` is a valid 24-character hex MongoDB ObjectId string referencing
#           an existing document in `db["internship"]`.
# @modifies `bg` (enqueues asynchronous matching task)
# @effects
#          - Raises HTTPException(400) if `job_id` is not a valid ObjectId.
#          - Raises HTTPException(404) if no internship with `_id == ObjectId(job_id)` exists.
#          - Enqueues `internhub_agent.invoke` in "job_to_students" mode onto `bg`.
#          - Returns `{"status": "DISPATCHED", "job_id": job_id}` immediately without waiting
#            for the background task to complete.
@app.post("/api/v1/company/match-internship/{job_id}", response_model=Dict[str, str])
def trigger_existing_internship(job_id: str, bg: BackgroundTasks) -> Dict[str, str]:
    if not ObjectId.is_valid(job_id):
        raise HTTPException(400, detail="Invalid job_id.")
    job: Optional[Dict[str, Any]] = db["internship"].find_one({"_id": ObjectId(job_id)})
    if not job:
        raise HTTPException(404, detail="Internship not found.")

    bg.add_task(
        internhub_agent.invoke,
        {
            "mode": "job_to_students",
            "student_id": "",
            "resume_id": "",
            "job_id": job_id,
            "raw_text": f"{job.get('title', '')}\n{job.get('description', '')}",
            "structured_data": job,
            "grammar_valid": False,
            "grammar_errors": [],
            "memory_candidates": [],
            "verified_matches": [],
            "skill_gap_advice": [],
            "emails_sent": 0,
            "reasoning_trace": [],
        },
    )

    response: Dict[str, str] = {"status": "DISPATCHED", "job_id": job_id}
    assert response["status"] == "DISPATCHED" and response["job_id"] == job_id
    return response


# @param payload configuration specifying the desired number of worker threads
# @requires `payload.num_workers` is an integer.
# @effects clamps the worker count into the closed interval [1, 8], constructs a fixed
#          6-event sample stream (including 2 intentional duplicates) with a sample DSL
#          policy, executes `run_concurrent_stream`, and returns the resulting summary dict.
@app.post("/api/v1/stream/simulate", response_model=Dict[str, Any])
def simulate_concurrent_stream(
    payload: StreamSimulationPayload = StreamSimulationPayload(),
) -> Dict[str, Any]:
    worker_count: int = max(1, min(payload.num_workers, 8))
    assert 1 <= worker_count <= 8

    sample_job: Dict[str, Any] = {
        "job_id": "job_101",
        "title": "AI & Backend Intern",
        "dsl_policy": 'IF CGPA >= 3.2 AND SKILLS CONTAINS ("Python", "FastAPI") THEN BOOST 10 ELSE LOG "Low priority"',
    }
    sample_events: List[Dict[str, Any]] = [
        {"student": {"student_id": "stu_1", "name": "Ayesha", "cgpa": 3.8, "semester": 7, "skills": ["Python", "FastAPI", "Docker"]}, "job": sample_job, "base_score": 78},
        {"student": {"student_id": "stu_1", "name": "Ayesha", "cgpa": 3.8, "semester": 7, "skills": ["Python", "FastAPI", "Docker"]}, "job": sample_job, "base_score": 78},
        {"student": {"student_id": "stu_2", "name": "Bilal", "cgpa": 2.9, "semester": 5, "skills": ["HTML", "CSS"]}, "job": sample_job, "base_score": 60},
        {"student": {"student_id": "stu_3", "name": "Hamza", "cgpa": 3.5, "semester": 6, "skills": ["Python", "FastAPI"]}, "job": sample_job, "base_score": 74},
        {"student": {"student_id": "stu_3", "name": "Hamza", "cgpa": 3.5, "semester": 6, "skills": ["Python", "FastAPI"]}, "job": sample_job, "base_score": 74},
        {"student": {"student_id": "stu_4", "name": "Sara", "cgpa": 3.6, "semester": 8, "skills": ["Python", "FastAPI", "MongoDB"]}, "job": sample_job, "base_score": 82},
    ]

    result: Dict[str, Any] = run_concurrent_stream(sample_events, num_workers=worker_count)
    assert isinstance(result, dict)
    return result


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)