"""One background clean-then-summarize job for the open lecture."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field

from library import get_lecture, save_lecture
from pipeline import DEFAULT_MODEL, LectureResult, clean_transcript, summarize_cleaned, to_markdown

STAGE_LABELS = {
    "transcribe": "תמלול",
    "clean": "ניקוי",
    "summarize": "סיכום",
}

_lock = threading.Lock()
_job: LectureJob | None = None


@dataclass
class LectureJob:
    job_id: str
    project_id: str
    lecture_id: str
    stage: str
    status: str
    transcript: str = ""
    course: str = ""
    terms: str = ""
    cleaned: str = ""
    summary: str = ""
    result_md: str = ""
    source: str = ""
    error: str = ""
    started_at: int = 0
    api_key: str = field(default="", repr=False)
    model: str = DEFAULT_MODEL


def now_ms() -> int:
    return int(time.time() * 1000)


def stage_label(stage: str) -> str:
    return STAGE_LABELS.get((stage or "").strip(), "עבודה")


def snapshot() -> LectureJob | None:
    with _lock:
        if _job is None:
            return None
        return LectureJob(**{**_job.__dict__})


def is_running() -> bool:
    job = snapshot()
    return bool(job and job.status == "running")


def _store(job: LectureJob) -> None:
    global _job
    _job = job


def _persist(job: LectureJob) -> None:
    if not job.project_id or not job.lecture_id:
        return
    if not (job.transcript or "").strip() and job.status != "running":
        return
    save_lecture(
        job.project_id,
        lecture_id=job.lecture_id,
        course=job.course,
        terms=job.terms,
        transcript=job.transcript,
        cleaned=job.cleaned,
        summary=job.summary,
        result_md=job.result_md,
        source=job.source,
        job_status="" if job.status == "done" else job.status,
        job_stage="" if job.status == "done" else job.stage,
        job_error=job.error if job.status == "error" else "",
    )


def start_pipeline_job(
    *,
    project_id: str,
    lecture_id: str,
    transcript: str,
    course: str = "",
    terms: str = "",
    source: str = "",
    api_key: str = "",
    model: str = DEFAULT_MODEL,
    clean_fn=None,
    summarize_fn=None,
) -> LectureJob:
    text = (transcript or "").strip()
    if not project_id or not lecture_id:
        raise ValueError("חסרים פרטי ההרצאה לעבודה ברקע.")
    if not text:
        raise ValueError("אין תמלול לשמירה.")
    with _lock:
        current = _job
        if current and current.status == "running":
            if current.lecture_id == lecture_id and current.project_id == project_id:
                return LectureJob(**{**current.__dict__})
            raise RuntimeError("יש כבר הרצאה בעבודה. פתחו אותה לפני שמתחילים הרצאה חדשה.")
        job = LectureJob(
            job_id=uuid.uuid4().hex,
            project_id=project_id,
            lecture_id=lecture_id,
            stage="clean",
            status="running",
            transcript=text,
            course=(course or "").strip(),
            terms=(terms or "").strip(),
            source=(source or "").strip(),
            started_at=now_ms(),
            api_key=(api_key or "").strip(),
            model=(model or DEFAULT_MODEL).strip(),
        )
        _store(job)
        _persist(job)
    thread = threading.Thread(
        target=_run_pipeline_job,
        args=(job.job_id, clean_fn or clean_transcript, summarize_fn or summarize_cleaned),
        daemon=True,
        name="summe-pipeline",
    )
    thread.start()
    return snapshot() or job


def _run_pipeline_job(job_id: str, clean_fn, summarize_fn) -> None:
    with _lock:
        job = _job
        if job is None or job.job_id != job_id:
            return
        transcript = job.transcript
        course = job.course
        terms = job.terms
        api_key = job.api_key
        model = job.model
    try:
        cleaned = clean_fn(
            transcript,
            course=course,
            terms=terms,
            model=model,
            api_key=api_key,
        )
        with _lock:
            job = _job
            if job is None or job.job_id != job_id:
                return
            job.cleaned = cleaned
            job.stage = "summarize"
            job.status = "running"
            job.error = ""
            _persist(job)
        summary = summarize_fn(
            cleaned,
            course=course,
            model=model,
            api_key=api_key,
        )
        result_md = to_markdown(LectureResult(cleaned=cleaned, summary=summary), course)
        with _lock:
            job = _job
            if job is None or job.job_id != job_id:
                return
            job.summary = summary
            job.result_md = result_md
            job.stage = "summarize"
            job.status = "done"
            job.error = ""
            job.api_key = ""
            _persist(job)
    except Exception as exc:
        with _lock:
            job = _job
            if job is None or job.job_id != job_id:
                return
            existing = get_lecture(job.project_id, job.lecture_id)
            if existing:
                job.cleaned = job.cleaned or str(existing.get("cleaned") or "")
                job.transcript = job.transcript or str(existing.get("transcript") or "")
            job.status = "error"
            job.error = str(exc)
            job.api_key = ""
            _persist(job)


def clear_finished() -> None:
    global _job
    with _lock:
        if _job and _job.status in {"done", "error"}:
            _job = None


def reset_for_tests() -> None:
    global _job
    with _lock:
        _job = None
