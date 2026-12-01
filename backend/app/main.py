from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.assessment import ai_assessments, local_assessments
from app.config import AI_SDK_AVAILABLE, OPENAI_API_KEY, STATIC_DIR
from app.database import add_job, get_job, initialize_database, list_jobs, save_feedback
from app.retrieval import retrieve_for_requirements, split_evidence


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="FitCheck API",
    description="Evidence-grounded job matching for students",
    version="0.1.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class JobCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    company: str = Field(default="", max_length=120)
    description: str = Field(min_length=20, max_length=6000)
    requirements: list[str] = Field(min_length=2, max_length=16)


class AnalyzeRequest(BaseModel):
    job_id: int = Field(gt=0)
    profile_text: str = Field(min_length=30, max_length=12000)


class FeedbackRequest(BaseModel):
    rating: str = Field(pattern="^(helpful|not_helpful)$")
    note: str = Field(default="", max_length=500)


@app.get("/", include_in_schema=False)
async def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "fitcheck"}


@app.get("/api/meta")
async def meta():
    return {
        "ai_enabled": bool(OPENAI_API_KEY and AI_SDK_AVAILABLE),
        "privacy": "FitCheck does not save the profile text or assessment. Job listings and optional feedback are stored locally in SQLite.",
    }


@app.get("/api/jobs")
async def jobs():
    return list_jobs()


@app.post("/api/jobs", status_code=201)
async def create_job(payload: JobCreate):
    requirements = [item.strip() for item in payload.requirements if item.strip()]
    if len(requirements) < 2:
        raise HTTPException(status_code=422, detail="Add at least two non-empty requirements.")
    return add_job(
        title=payload.title.strip(),
        company=payload.company.strip(),
        description=payload.description.strip(),
        requirements=requirements,
    )


@app.post("/api/analyze")
async def analyze(payload: AnalyzeRequest):
    job = get_job(payload.job_id)
    if not job:
        raise HTTPException(status_code=404, detail="That role could not be found.")

    requirements = [
        {"id": f"R{index + 1}", "text": text}
        for index, text in enumerate(job["requirements"])
    ]
    evidence = split_evidence(payload.profile_text)
    retrieved, retrieval_mode = await retrieve_for_requirements(requirements, evidence)
    mode = "local_rules"
    provider_warning = None
    assessments = None
    if OPENAI_API_KEY and AI_SDK_AVAILABLE:
        try:
            assessments = await ai_assessments(requirements, retrieved)
            mode = "openai_structured"
        except Exception:
            provider_warning = "The AI provider could not respond, so FitCheck used its local rule-based assessment."
    if assessments is None:
        assessments = local_assessments(requirements, retrieved)

    for item in assessments:
        item["requirement"] = next(
            req["text"] for req in requirements if req["id"] == item["requirement_id"]
        )
        item["evidence"] = [
            passage
            for passage in evidence
            if passage["id"] in item["evidence_ids"]
        ]

    counts = {key: sum(item["status"] == key for item in assessments) for key in ("proven", "possible", "unverified")}
    score = round(100 * (counts["proven"] + counts["possible"] * 0.5) / max(len(assessments), 1))
    if counts["unverified"] == 0 and counts["possible"] == 0:
        summary = "Every listed requirement has supporting evidence in the profile. Review the cited passages before relying on the result."
    elif counts["unverified"]:
        summary = f"FitCheck found direct evidence for {counts['proven']} of {len(assessments)} requirements. Use the action steps to strengthen or add evidence for the rest."
    else:
        summary = "FitCheck found related evidence across the listed requirements, with a few details that need clarification."

    return {
        "job": {"id": job["id"], "title": job["title"], "company": job["company"]},
        "score": score,
        "counts": counts,
        "summary": summary,
        "mode": mode,
        "retrieval_mode": retrieval_mode,
        "provider_warning": provider_warning,
        "assessments": assessments,
        "privacy_note": "The profile text and result were processed for this request only and were not saved by FitCheck.",
    }


@app.post("/api/feedback", status_code=204)
async def feedback(payload: FeedbackRequest):
    save_feedback(payload.rating, payload.note.strip())
    return None

