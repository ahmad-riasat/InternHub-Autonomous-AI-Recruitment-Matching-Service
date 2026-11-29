import os
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from bson import ObjectId
from datetime import datetime, timezone
from pypdf import PdfReader
import io

from tools import db, compute_embedding
from recruitment_agent import internhub_agent as recruitment_graph

app = FastAPI(title="InternHub AI Matcher Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class StudentTextRequest(BaseModel):
    resumeId: Optional[str] = None
    rawText: str


class JobCreateRequest(BaseModel):
    title: str
    companyName: str
    specifications: str
    requiredSkills: List[str] = []
    dslPolicy: str = ""


@app.get("/")
def serve_ui():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))


@app.post("/ai/match-student")
def match_student_text(req: StudentTextRequest):
    initial_state = {
        "mode": "student_to_jobs",
        "record_id": req.resumeId or str(ObjectId()),
        "raw_text": req.rawText,
        "structured_data": {},
        "grammar_valid": False,
        "grammar_errors": [],
        "memory_candidates": [],
        "verified_matches": [],
        "skill_gap_advice": [],
        "emails_sent": 0,
        "reasoning_trace": [],
    }
    result = recruitment_graph.invoke(initial_state)
    if not result["grammar_valid"]:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Resume failed formal validation.",
                "errors": result["grammar_errors"],
                "reasoningTrace": result["reasoning_trace"],
            },
        )
    return {
        "extractedProfile": result["structured_data"],
        "verifiedMatches": result["verified_matches"],
        "skillGapAdvice": result["skill_gap_advice"],
        "reasoningTrace": result["reasoning_trace"],
    }


@app.post("/ai/match-student-pdf")
async def match_student_pdf(
    file: UploadFile = File(...),
    resumeId: Optional[str] = Form(None),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    content = await file.read()
    reader = PdfReader(io.BytesIO(content))
    raw_text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if not raw_text:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF.")

    return match_student_text(StudentTextRequest(resumeId=resumeId, rawText=raw_text))


@app.post("/ai/jobs")
def create_and_match_job(req: JobCreateRequest):
    embed_text = f"{req.title} {req.specifications} {' '.join(req.requiredSkills)} {req.dslPolicy}"
    vec = compute_embedding(embed_text)

    job_doc = {
        "title": req.title,
        "companyName": req.companyName,
        "specifications": req.specifications,
        "requiredSkills": req.requiredSkills,
        "dslPolicy": req.dslPolicy,
        "embedding": vec,
        "createdAt": datetime.now(timezone.utc),
    }
    res = db["jobs"].insert_one(job_doc)
    job_id = str(res.inserted_id)

    initial_state = {
        "mode": "job_to_students",
        "record_id": job_id,
        "raw_text": f"{req.title}\n{req.specifications}",
        "structured_data": {**job_doc, "_id": res.inserted_id},
        "grammar_valid": False,
        "grammar_errors": [],
        "memory_candidates": [],
        "verified_matches": [],
        "skill_gap_advice": [],
        "emails_sent": 0,
        "reasoning_trace": [],
    }
    result = recruitment_graph.invoke(initial_state)

    return {
        "jobId": job_id,
        "verifiedMatches": result["verified_matches"],
        "emailsSent": result["emails_sent"],
        "reasoningTrace": result["reasoning_trace"],
    }


@app.post("/ai/match-job/{job_id}")
def match_existing_job(job_id: str, background_tasks: BackgroundTasks):
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job_id format.")
    job = db["jobs"].find_one({"_id": ObjectId(job_id)})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")

    def run_agent():
        recruitment_graph.invoke({
            "mode": "job_to_students",
            "record_id": job_id,
            "raw_text": f"{job.get('title', '')}\n{job.get('specifications', '')}",
            "structured_data": job,
            "grammar_valid": False,
            "grammar_errors": [],
            "memory_candidates": [],
            "verified_matches": [],
            "skill_gap_advice": [],
            "emails_sent": 0,
            "reasoning_trace": [],
        })

    background_tasks.add_task(run_agent)
    return {"status": "Autonomous AI Agent dispatched to scan candidate pool", "jobId": job_id}
    @app.get("/")
    def serve_ui():
        return FileResponse(
            os.path.join(os.path.dirname(__file__), "index.html"),
            headers={"Cache-Control": "no-store"},
        )