"""Lecture notes: Summe keeps each course in its own project."""

import hmac
import os
import time

import streamlit as st

from jobs import clear_finished, is_running, snapshot, stage_label, start_pipeline_job
from library import (
    KIND_GENERAL,
    KIND_READY,
    create_project,
    delete_lecture,
    delete_project,
    get_lecture,
    get_project,
    lecture_job_label,
    lecture_title,
    list_lectures,
    list_projects,
    project_is_ready,
    rename_lecture,
    rename_project,
    save_lecture,
    set_project_kind,
)
from pdf_export import download_stem, raw_transcript_filename, summary_pdf, to_plain_text
from pipeline import DEFAULT_MODEL, LectureResult, to_markdown, validate_api_key
from recorder import lecture_recorder

SUMME_MARK = """
<svg viewBox="0 0 120 120" aria-hidden="true">
  <circle cx="60" cy="60" r="60" fill="#241f1c"/>
  <circle cx="60" cy="60" r="54.5" fill="#f4eadc"/>
  <circle cx="60" cy="60" r="54.5" fill="none" stroke="#c45c4a" stroke-width="1.6"/>
  <g transform="translate(0 6)">
  <g fill="none" stroke="#2c2825" stroke-width="2.2" stroke-linecap="round">
    <path d="M49.5 36c-2.4-11.2-8.6-17.4-15.2-19.2"/>
    <path d="M70.5 36c2.4-11.2 8.6-17.4 15.2-19.2"/>
  </g>
  <circle cx="33.4" cy="16.2" r="3.5" fill="#c45c4a"/>
  <circle cx="86.6" cy="16.2" r="3.5" fill="#c45c4a"/>
  <path d="M37.5 52 L28.5 23.5 L53 43.5 Z" fill="#f7e6d4" stroke="#2c2825" stroke-width="2.2" stroke-linejoin="round"/>
  <path d="M39.2 48.2 L33.8 30.2 L49.4 42.6 Z" fill="#e7a090"/>
  <path d="M82.5 52 L91.5 23.5 L67 43.5 Z" fill="#f7e6d4" stroke="#2c2825" stroke-width="2.2" stroke-linejoin="round"/>
  <path d="M80.8 48.2 L86.2 30.2 L70.6 42.6 Z" fill="#e7a090"/>
  <ellipse cx="60" cy="69" rx="30.5" ry="27.5" fill="#f7e6d4" stroke="#2c2825" stroke-width="2.2"/>
  <ellipse cx="48.2" cy="65" rx="8.4" ry="10.6" fill="#2c2825"/>
  <ellipse cx="71.8" cy="65" rx="8.4" ry="10.6" fill="#2c2825"/>
  <circle cx="51.2" cy="61.4" r="2.7" fill="#fffaf4"/>
  <circle cx="74.8" cy="61.4" r="2.7" fill="#fffaf4"/>
  <circle cx="46.2" cy="68.6" r="1.25" fill="#fffaf4" opacity=".72"/>
  <circle cx="69.8" cy="68.6" r="1.25" fill="#fffaf4" opacity=".72"/>
  <ellipse cx="39.2" cy="75.4" rx="5.3" ry="3.1" fill="#c45c4a" opacity=".38"/>
  <ellipse cx="80.8" cy="75.4" rx="5.3" ry="3.1" fill="#c45c4a" opacity=".38"/>
  <path d="M60 73.1c-1.5 2.7-1.3 4.6 0 5.3 1.3-.7 1.5-2.6 0-5.3z" fill="#c45c4a"/>
  <path d="M51.2 83.4c2.8 4.4 14.8 4.4 17.6 0" fill="none" stroke="#2c2825" stroke-width="2.1" stroke-linecap="round"/>
  <g fill="none" stroke="#2c2825" stroke-width="1.5" stroke-linecap="round" opacity=".68">
    <path d="M33.6 74.2c-6.2.3-10.8-.5-14-2.1"/>
    <path d="M33.8 78.2c-6.4 1.5-10.6 2.6-13.6 4.3"/>
    <path d="M86.4 74.2c6.2.3 10.8-.5 14-2.1"/>
    <path d="M86.2 78.2c6.4 1.5 10.6 2.6 13.6 4.3"/>
  </g>
  </g>
</svg>
"""

st.set_page_config(
    page_title="Summe",
    layout="centered",
    initial_sidebar_state="collapsed",
)
st.markdown(
    """
    <style>
      :root {
        --summe-paper: #f6f1e8;
        --summe-ink: #2c2825;
        --summe-cream: #fffaf4;
        --summe-terracotta: #c45c4a;
        --summe-line: rgba(44, 40, 37, 0.14);
        --summe-muted: rgba(44, 40, 37, 0.62);
        --summe-font: "FrankRuehl", "Guttman Frank", "David", "Narkisim", "Gisha", "Segoe UI", "Arial Hebrew", serif;
      }
      html, body, .stApp, [data-testid="stAppViewContainer"],
      [data-testid="stMarkdownContainer"], [data-testid="stWidgetLabel"],
      [data-testid="stCaptionContainer"], label, p, li, h1, h2, h3, h4,
      input, textarea, button, .stAlert {
        font-family: var(--summe-font) !important;
      }
      html, body, .stApp, [data-testid="stAppViewContainer"] {
        background: var(--summe-paper) !important;
        color: var(--summe-ink);
      }
      [data-testid="stHeader"], [data-testid="stToolbar"],
      [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
      #MainMenu, footer { display: none !important; }
      .block-container {
        direction: rtl;
        padding-top: 3.2rem;
        padding-bottom: 3rem;
        max-width: 720px;
      }
      textarea, [data-testid="stMarkdown"],
      [data-testid="stMarkdownContainer"] { text-align: right; }
      [data-testid="stMarkdownContainer"] {
        color: var(--summe-ink);
        line-height: 1.65;
        font-size: 1.05rem;
      }
      [data-testid="stMarkdownContainer"] h1,
      [data-testid="stMarkdownContainer"] h2,
      [data-testid="stMarkdownContainer"] h3 {
        font-weight: 700;
        letter-spacing: 0.01em;
      }
      [data-testid="stWidgetLabel"] p,
      [data-testid="stWidgetLabel"] label {
        color: var(--summe-ink) !important;
        font-size: 0.98rem !important;
        opacity: 0.78;
      }
      [data-baseweb="input"],
      [data-baseweb="textarea"],
      [data-baseweb="base-input"],
      [data-testid="stTextInputRootElement"],
      [data-testid="stTextArea"] textarea,
      [data-testid="stTextInput"] input,
      .stTextInput input,
      .stTextArea textarea {
        background: var(--summe-cream) !important;
        color: var(--summe-ink) !important;
        border-color: var(--summe-line) !important;
        box-shadow: none !important;
      }
      [data-baseweb="input"],
      [data-testid="stTextInputRootElement"] {
        border: 1px solid var(--summe-line) !important;
        border-radius: 18px !important;
        background: var(--summe-cream) !important;
      }
      [data-baseweb="textarea"],
      [data-testid="stTextArea"] > div,
      [data-testid="stTextArea"] textarea {
        border-radius: 18px !important;
      }
      [data-baseweb="textarea"] {
        border: 1px solid var(--summe-line) !important;
        background: var(--summe-cream) !important;
      }
      [data-baseweb="input"] input,
      [data-baseweb="textarea"] textarea,
      [data-testid="stTextInput"] input,
      [data-testid="stTextArea"] textarea {
        text-align: right !important;
        background: transparent !important;
        color: var(--summe-ink) !important;
        caret-color: var(--summe-terracotta);
        font-size: 1.02rem !important;
        resize: none;
      }
      [data-baseweb="input"] input::placeholder,
      [data-baseweb="textarea"] textarea::placeholder {
        color: var(--summe-muted) !important;
        opacity: 1;
      }
      [data-baseweb="input"]:focus-within,
      [data-baseweb="textarea"]:focus-within,
      [data-testid="stTextInputRootElement"]:focus-within {
        border-color: var(--summe-terracotta) !important;
        box-shadow: 0 0 0 3px rgba(196, 92, 74, 0.16) !important;
      }
      div[data-testid="stDownloadButton"] button,
      div[data-testid="stButton"] button,
      [data-testid="stBaseButton-secondary"],
      [data-testid="stBaseButton-primary"] {
        font-family: var(--summe-font) !important;
        border-radius: 999px !important;
        min-height: 2.5rem;
        padding: 0.45rem 1.05rem !important;
        border: 1px solid var(--summe-line) !important;
        background: var(--summe-cream) !important;
        color: var(--summe-ink) !important;
        box-shadow: none !important;
      }
      div[data-testid="stButton"] button[kind="primary"],
      [data-testid="stBaseButton-primary"] {
        background: var(--summe-terracotta) !important;
        color: #fffaf4 !important;
        border-color: var(--summe-terracotta) !important;
      }
      div[data-testid="stDownloadButton"] button:hover,
      div[data-testid="stButton"] button:hover {
        border-color: var(--summe-terracotta) !important;
      }
      div[data-testid="stButton"] button:disabled,
      div[data-testid="stDownloadButton"] button:disabled {
        opacity: 0.5;
      }
      [data-testid="stAlert"] {
        background: var(--summe-cream) !important;
        color: var(--summe-ink) !important;
        border: 1px solid var(--summe-line) !important;
        border-radius: 18px !important;
      }
      [data-testid="stHorizontalBlock"] {
        gap: 0.55rem;
      }
      [data-testid="InputInstructions"],
      [data-testid="stWidgetInstructions"] {
        display: none !important;
      }
      .summe-home {
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
        padding: 8px 8px 8px;
      }
      .summe-home .mark {
        width: 148px;
        height: 148px;
        border-radius: 50%;
        overflow: hidden;
        box-shadow: 0 12px 32px rgba(36, 31, 28, 0.18);
      }
      .summe-home .mark svg { width: 100%; height: 100%; display: block; }
      .summe-home .name {
        margin-top: 16px;
        font-size: 1.55rem;
        letter-spacing: .04em;
        font-weight: 700;
      }
      .summe-home .hint {
        margin-top: 6px;
        opacity: .62;
        font-size: 1.02rem;
      }
      .project-kicker {
        text-align: right;
        opacity: .62;
        margin: 0.4rem 0 0.8rem;
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def read_secret(name: str) -> str:
    try:
        if name in st.secrets:
            return str(st.secrets[name]).strip()
    except Exception:
        pass
    return os.environ.get(name, "").strip()


def require_app_password() -> None:
    expected = read_secret("APP_PASSWORD")
    if not expected:
        return
    if st.session_state.get("app_unlocked"):
        return
    entered = st.text_input("סיסמת האפליקציה", type="password")
    if entered and hmac.compare_digest(entered.encode("utf-8"), expected.encode("utf-8")):
        st.session_state.app_unlocked = True
        st.rerun()
    if entered:
        st.error("הסיסמה שגויה.")
    st.stop()


def init_state() -> None:
    defaults = {
        "view": "home",
        "project_id": "",
        "lecture_id": "",
        "phase": "idle",
        "transcript": "",
        "course": "",
        "terms": "",
        "cleaned": "",
        "summary": "",
        "result_md": "",
        "handled_live": "",
        "handled_recorder_action": "",
        "auto_error": "",
        "local_api_key": "",
        "local_api_key_ok": False,
        "local_api_key_checked": "",
        "local_api_key_error": "",
        "show_cleaned": False,
        "restore_hidden": False,
        "lecture_source": "",
        "pipeline_step": "",
        "pipeline_armed": False,
        "new_project_name": "",
        "renaming_project": False,
        "rename_project_error": "",
        "renaming_lecture_id": "",
        "rename_lecture_error": "",
        "confirming_delete_project": False,
        "delete_project_error": "",
        "confirming_delete_lecture_id": "",
        "delete_lecture_error": "",
        "bg_active": False,
        "bg_kind": "",
        "bg_project_id": "",
        "bg_lecture_id": "",
        "bg_stage": "",
        "bg_source": "",
        "bg_error": "",
        "bg_started_at": 0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_lecture() -> None:
    st.session_state.phase = "menu"
    st.session_state.lecture_id = ""
    st.session_state.transcript = ""
    st.session_state.cleaned = ""
    st.session_state.summary = ""
    st.session_state.result_md = ""
    st.session_state.handled_live = ""
    st.session_state.handled_recorder_action = ""
    st.session_state.auto_error = ""
    st.session_state.show_cleaned = False
    st.session_state.restore_hidden = False
    st.session_state.lecture_source = ""
    st.session_state.pipeline_step = ""
    st.session_state.pipeline_armed = False


def browser_job_running() -> bool:
    return bool(st.session_state.bg_active and st.session_state.bg_kind == "transcribe")


def pipeline_job_running() -> bool:
    return is_running()


def lecture_job_busy() -> bool:
    return browser_job_running() or pipeline_job_running()


def now_ms() -> int:
    return int(time.time() * 1000)


def current_lecture_job_running() -> bool:
    lecture_id = str(st.session_state.lecture_id or st.session_state.bg_lecture_id or "")
    job = snapshot()
    if job and job.status == "running" and (not lecture_id or job.lecture_id == lecture_id):
        if str(st.session_state.project_id or st.session_state.bg_project_id or "") in {"", job.project_id}:
            return True
    if browser_job_running():
        bg_lecture = str(st.session_state.bg_lecture_id or "")
        if not lecture_id or not bg_lecture or lecture_id == bg_lecture:
            return True
    return False


def lecture_timer_active(phase: str) -> bool:
    phase = (phase or "").strip()
    if phase in {"details", "summary", "paste", "idle"}:
        return False
    if current_lecture_job_running():
        return True
    if phase in {"recording", "processing"}:
        return True
    if phase == "transcribing" and not (st.session_state.transcript or "").strip():
        return True
    return False


def current_job_started_at() -> int:
    if not lecture_timer_active(str(st.session_state.phase or "")):
        return 0
    lecture_id = str(st.session_state.lecture_id or st.session_state.bg_lecture_id or "")
    job = snapshot()
    if job and job.status == "running" and job.started_at and (not lecture_id or job.lecture_id == lecture_id):
        return int(job.started_at)
    return int(st.session_state.bg_started_at or 0)


def mark_background_job(
    *,
    kind: str,
    stage: str,
    project_id: str = "",
    lecture_id: str = "",
    source: str = "",
    started_at: int = 0,
    reset_timer: bool = False,
) -> None:
    st.session_state.bg_active = True
    st.session_state.bg_kind = kind
    st.session_state.bg_stage = stage
    st.session_state.bg_project_id = project_id or str(st.session_state.project_id or "")
    st.session_state.bg_lecture_id = lecture_id or str(st.session_state.lecture_id or "")
    st.session_state.bg_source = source or str(st.session_state.lecture_source or "")
    st.session_state.bg_error = ""
    if started_at:
        st.session_state.bg_started_at = int(started_at)
    elif reset_timer or not int(st.session_state.bg_started_at or 0):
        st.session_state.bg_started_at = now_ms()


def clear_background_job() -> None:
    st.session_state.bg_active = False
    st.session_state.bg_kind = ""
    st.session_state.bg_project_id = ""
    st.session_state.bg_lecture_id = ""
    st.session_state.bg_stage = ""
    st.session_state.bg_source = ""
    st.session_state.bg_error = ""
    st.session_state.bg_started_at = 0


def persist_lecture_record(
    project_id: str,
    *,
    lecture_id: str = "",
    course: str = "",
    terms: str = "",
    transcript: str = "",
    cleaned: str = "",
    summary: str = "",
    result_md: str = "",
    source: str = "",
    job_status: str = "",
    job_stage: str = "",
    job_error: str = "",
    clear_job: bool = False,
) -> dict | None:
    project_id = (project_id or "").strip()
    if not project_id or not get_project(project_id):
        return None
    existing = get_lecture(project_id, lecture_id) if lecture_id else None
    text = (transcript or "").strip() or (str(existing.get("transcript") or "").strip() if existing else "")
    cleaned_text = (cleaned or "").strip() or (str(existing.get("cleaned") or "").strip() if existing else "")
    summary_text = (summary or "").strip() or (str(existing.get("summary") or "").strip() if existing else "")
    markdown = (result_md or "").strip() or (str(existing.get("result_md") or "").strip() if existing else "")
    status = (job_status or "").strip()
    stage = (job_stage or "").strip()
    error = (job_error or "").strip()
    if clear_job:
        status = ""
        stage = ""
        error = ""
    elif existing and not status and not error:
        if summary_text:
            status = ""
            stage = ""
            error = ""
        else:
            status = str(existing.get("job_status") or "").strip()
            stage = stage or str(existing.get("job_stage") or "").strip()
            error = str(existing.get("job_error") or "").strip()
    if not text and status not in {"running", "error"}:
        return None
    return save_lecture(
        project_id,
        lecture_id=lecture_id,
        course=course or (str(existing.get("course") or "") if existing else ""),
        terms=terms or (str(existing.get("terms") or "") if existing else ""),
        transcript=text,
        cleaned=cleaned_text,
        summary=summary_text,
        result_md=markdown,
        source=source or (str(existing.get("source") or "") if existing else ""),
        job_status=status,
        job_stage=stage,
        job_error=error,
    )


def persist_current_lecture() -> None:
    project_id = str(st.session_state.project_id or st.session_state.bg_project_id or "").strip()
    if not project_id or not get_project(project_id):
        return
    lecture_id = str(st.session_state.lecture_id or st.session_state.bg_lecture_id or "").strip()
    job = snapshot()
    job_status = ""
    job_stage = ""
    job_error = ""
    cleaned = st.session_state.cleaned
    summary = st.session_state.summary
    result_md = st.session_state.result_md
    transcript = st.session_state.transcript
    if job and job.project_id == project_id and (not lecture_id or job.lecture_id == lecture_id):
        lecture_id = job.lecture_id
        transcript = transcript or job.transcript
        cleaned = job.cleaned or cleaned
        summary = job.summary or summary
        result_md = job.result_md or result_md
        if job.status == "running":
            job_status = "running"
            job_stage = job.stage
        elif job.status == "error":
            job_status = "error"
            job_stage = job.stage
            job_error = job.error
    elif browser_job_running() and (not lecture_id or lecture_id == st.session_state.bg_lecture_id):
        job_status = "running"
        job_stage = "transcribe"
    elif st.session_state.bg_error and (not lecture_id or lecture_id == st.session_state.bg_lecture_id):
        job_status = "error"
        job_stage = st.session_state.bg_stage
        job_error = st.session_state.bg_error
    saved = persist_lecture_record(
        project_id,
        lecture_id=lecture_id,
        course=st.session_state.course,
        terms=st.session_state.terms,
        transcript=transcript,
        cleaned=cleaned,
        summary=summary,
        result_md=result_md,
        source=st.session_state.lecture_source or st.session_state.bg_source,
        job_status=job_status,
        job_stage=job_stage,
        job_error=job_error,
    )
    if saved:
        st.session_state.lecture_id = saved["id"]
        if st.session_state.bg_active:
            st.session_state.bg_lecture_id = saved["id"]


def apply_pipeline_snapshot() -> None:
    job = snapshot()
    if not job:
        return
    viewing = (
        str(st.session_state.project_id or "") == job.project_id
        and str(st.session_state.lecture_id or "") in {"", job.lecture_id}
        and st.session_state.view == "project"
    )
    if job.status == "running":
        mark_background_job(
            kind="pipeline",
            stage=job.stage,
            project_id=job.project_id,
            lecture_id=job.lecture_id,
            source=job.source,
            started_at=int(job.started_at or 0),
        )
        if viewing and st.session_state.lecture_id == job.lecture_id:
            st.session_state.pipeline_step = job.stage
            st.session_state.cleaned = job.cleaned or st.session_state.cleaned
            if st.session_state.phase not in {"processing", "menu", "idle"}:
                st.session_state.phase = "processing"
        return
    persist_lecture_record(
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
    if viewing and (not st.session_state.lecture_id or st.session_state.lecture_id == job.lecture_id):
        st.session_state.lecture_id = job.lecture_id
        st.session_state.transcript = job.transcript
        st.session_state.course = job.course
        st.session_state.terms = job.terms
        st.session_state.cleaned = job.cleaned
        st.session_state.lecture_source = job.source or st.session_state.lecture_source
        if job.status == "done":
            finish_summary(job.cleaned, job.summary, job.course)
            st.session_state.phase = "summary"
            clear_background_job()
            clear_finished()
        elif job.status == "error":
            st.session_state.auto_error = job.error
            st.session_state.bg_error = job.error
            st.session_state.phase = "details"
            st.session_state.pipeline_step = ""
            st.session_state.pipeline_armed = False
            st.session_state.bg_active = True
            st.session_state.bg_kind = "pipeline"
            st.session_state.bg_stage = job.stage
            st.session_state.bg_project_id = job.project_id
            st.session_state.bg_lecture_id = job.lecture_id
            clear_finished()
        return
    if job.status == "done":
        st.session_state.bg_active = False
        st.session_state.bg_kind = ""
        st.session_state.bg_stage = ""
        st.session_state.bg_error = ""
        st.session_state.bg_project_id = job.project_id
        st.session_state.bg_lecture_id = job.lecture_id
        clear_finished()
    elif job.status == "error":
        st.session_state.bg_active = True
        st.session_state.bg_kind = "pipeline"
        st.session_state.bg_error = job.error
        st.session_state.bg_stage = job.stage
        st.session_state.bg_project_id = job.project_id
        st.session_state.bg_lecture_id = job.lecture_id
        clear_finished()


def restore_background_lecture() -> None:
    lecture_id = str(st.session_state.bg_lecture_id or "").strip()
    project_id = str(st.session_state.bg_project_id or "").strip()
    if not project_id:
        return
    lecture = get_lecture(project_id, lecture_id) if lecture_id else None
    job = snapshot()
    if lecture:
        open_saved_lecture(lecture)
        return
    if job and job.project_id == project_id:
        st.session_state.lecture_id = job.lecture_id
        st.session_state.transcript = job.transcript
        st.session_state.course = job.course
        st.session_state.terms = job.terms
        st.session_state.cleaned = job.cleaned
        st.session_state.summary = job.summary
        st.session_state.result_md = job.result_md
        st.session_state.lecture_source = job.source
        st.session_state.pipeline_step = job.stage
        st.session_state.phase = "processing" if job.status == "running" else "details"
        if job.status == "error":
            st.session_state.auto_error = job.error
        return
    if browser_job_running():
        st.session_state.phase = "transcribing" if st.session_state.bg_stage == "transcribe" else "recording"
        st.session_state.lecture_source = st.session_state.bg_source
        st.session_state.lecture_id = lecture_id
        st.session_state.restore_hidden = True


def reset_rename() -> None:
    st.session_state.renaming_project = False
    st.session_state.rename_project_error = ""
    st.session_state.renaming_lecture_id = ""
    st.session_state.rename_lecture_error = ""
    st.session_state.confirming_delete_project = False
    st.session_state.delete_project_error = ""
    st.session_state.confirming_delete_lecture_id = ""
    st.session_state.delete_lecture_error = ""


def lecture_job_running(project_id: str, lecture_id: str) -> bool:
    job = snapshot()
    if (
        job
        and job.status == "running"
        and job.project_id == project_id
        and job.lecture_id == lecture_id
    ):
        return True
    if (
        lecture_job_busy()
        and str(st.session_state.bg_project_id or "") == project_id
        and str(st.session_state.bg_lecture_id or "") == lecture_id
    ):
        return True
    lecture = get_lecture(project_id, lecture_id)
    return bool(lecture and str(lecture.get("job_status") or "").strip() == "running")


def close_deleted_lecture(project_id: str, lecture_id: str) -> None:
    if str(st.session_state.lecture_id or "") == lecture_id:
        reset_lecture()
        st.session_state.phase = "idle"
        st.session_state.course = ""
        st.session_state.terms = ""
    if str(st.session_state.bg_lecture_id or "") == lecture_id and str(st.session_state.bg_project_id or "") == project_id:
        clear_background_job()
    job = snapshot()
    if job and job.project_id == project_id and job.lecture_id == lecture_id and job.status != "running":
        clear_finished()


def project_job_running(project_id: str) -> bool:
    job = snapshot()
    if job and job.status == "running" and job.project_id == project_id:
        return True
    return bool(lecture_job_busy() and str(st.session_state.bg_project_id or "") == project_id)


def open_project(project_id: str) -> None:
    persist_current_lecture()
    st.session_state.view = "project"
    st.session_state.project_id = project_id
    reset_rename()
    if st.session_state.bg_project_id == project_id and (lecture_job_busy() or st.session_state.bg_error):
        reset_lecture()
        restore_background_lecture()
        return
    reset_lecture()
    st.session_state.phase = "idle"
    st.session_state.course = ""
    st.session_state.terms = ""


def close_project() -> None:
    persist_current_lecture()
    st.session_state.view = "home"
    st.session_state.project_id = ""
    reset_rename()
    if lecture_job_busy() or st.session_state.bg_error:
        st.session_state.phase = "idle"
        return
    reset_lecture()
    st.session_state.phase = "idle"
    st.session_state.course = ""
    st.session_state.terms = ""
    if not st.session_state.bg_lecture_id:
        clear_background_job()


def open_saved_lecture(lecture: dict) -> None:
    persist_current_lecture()
    st.session_state.lecture_id = str(lecture.get("id") or "")
    st.session_state.transcript = str(lecture.get("transcript") or "")
    st.session_state.course = str(lecture.get("course") or "")
    st.session_state.terms = str(lecture.get("terms") or "")
    st.session_state.cleaned = str(lecture.get("cleaned") or "")
    st.session_state.summary = str(lecture.get("summary") or "")
    st.session_state.result_md = str(lecture.get("result_md") or "")
    st.session_state.lecture_source = str(lecture.get("source") or "paste")
    st.session_state.handled_live = st.session_state.transcript
    st.session_state.auto_error = str(lecture.get("job_error") or "")
    if (
        not st.session_state.auto_error
        and st.session_state.bg_error
        and str(lecture.get("id") or "") == str(st.session_state.bg_lecture_id or "")
    ):
        st.session_state.auto_error = str(st.session_state.bg_error)
    st.session_state.show_cleaned = False
    st.session_state.restore_hidden = True
    st.session_state.pipeline_step = str(lecture.get("job_stage") or "")
    st.session_state.pipeline_armed = False
    job = snapshot()
    lecture_id = str(lecture.get("id") or "")
    live_transcribe = browser_job_running() and lecture_id == str(st.session_state.bg_lecture_id or "")
    if job and job.lecture_id == st.session_state.lecture_id and job.status == "running":
        st.session_state.phase = "processing"
        st.session_state.pipeline_step = job.stage
        st.session_state.cleaned = job.cleaned or st.session_state.cleaned
        st.session_state.auto_error = ""
    elif live_transcribe:
        st.session_state.phase = "transcribing"
    elif st.session_state.summary:
        st.session_state.phase = "summary"
    elif str(lecture.get("job_status") or "") == "error" or st.session_state.auto_error:
        st.session_state.phase = "details"
        if not st.session_state.auto_error:
            st.session_state.auto_error = str(lecture.get("job_error") or st.session_state.bg_error or "")
    elif st.session_state.transcript:
        st.session_state.phase = "details"
    elif str(lecture.get("job_status") or "") == "running" and str(lecture.get("job_stage") or "") == "transcribe":
        st.session_state.phase = "transcribing"
    else:
        st.session_state.phase = "idle"


def guard_new_lecture() -> bool:
    if not lecture_job_busy():
        return True
    st.session_state.auto_error = "יש כבר הרצאה בעבודה. אפשר להריץ הרצאה אחת ברקע. פתחו אותה לפני שמתחילים הרצאה חדשה."
    return False


def offer_raw_transcript_download(transcript: str, course: str = "", *, key: str) -> None:
    text = (transcript or "").strip()
    if not text:
        return
    st.download_button(
        "הורדת תמלול",
        data=text.encode("utf-8"),
        file_name=raw_transcript_filename(course),
        mime="text/plain",
        key=key,
    )


def finish_summary(cleaned: str, summary: str, course: str) -> None:
    result = LectureResult(cleaned=cleaned, summary=summary)
    st.session_state.cleaned = cleaned
    st.session_state.summary = summary
    st.session_state.result_md = to_markdown(result, course)
    st.session_state.auto_error = ""
    st.session_state.pipeline_step = ""
    st.session_state.pipeline_armed = False
    persist_current_lecture()


def render_summe_logo(hint: str) -> None:
    st.markdown(
        f"""
        <div class="summe-home">
          <div class="mark">{SUMME_MARK}</div>
          <div class="name">Summe</div>
          <div class="hint">{hint}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def background_status_text() -> str:
    job = snapshot()
    if job and job.status == "running":
        project = get_project(job.project_id) or {}
        name = str(project.get("name") or "פרויקט")
        return f"הרצאה עדיין בעבודה בפרויקט {name}: {stage_label(job.stage)}."
    if browser_job_running():
        project = get_project(st.session_state.bg_project_id) or {}
        name = str(project.get("name") or "פרויקט")
        return f"הרצאה עדיין בעבודה בפרויקט {name}: {stage_label(st.session_state.bg_stage or 'transcribe')}."
    if st.session_state.bg_error:
        return f"העבודה ברקע נכשלה: {st.session_state.bg_error}"
    if st.session_state.bg_lecture_id and st.session_state.bg_project_id:
        lecture = get_lecture(st.session_state.bg_project_id, st.session_state.bg_lecture_id)
        if lecture and lecture.get("summary"):
            return "ההרצאה ברקע הסתיימה. אפשר לפתוח אותה."
        if lecture and lecture.get("transcript"):
            return "התמלול ברקע הסתיים. אפשר לפתוח את ההרצאה."
    return ""


def render_background_banner(*, reopen: bool = True) -> None:
    text = background_status_text()
    if not text:
        return
    if st.session_state.bg_error:
        extra = " אפשר לפתוח את ההרצאה ולראות את השגיאה."
    elif lecture_job_busy():
        extra = " אפשר לחזור לתפריט בזמן שהעבודה ממשיכה. רצה הרצאה אחת ברקע."
    else:
        extra = ""
    st.info(text + extra)
    if not reopen:
        return
    project_id = str(st.session_state.bg_project_id or "")
    lecture_id = str(st.session_state.bg_lecture_id or "")
    if not project_id:
        job = snapshot()
        if job:
            project_id = job.project_id
            lecture_id = job.lecture_id
    if project_id and st.button("פתחו את ההרצאה בעבודה", key="reopen_background_lecture"):
        if st.session_state.view != "project" or st.session_state.project_id != project_id:
            st.session_state.view = "project"
            st.session_state.project_id = project_id
        lecture = get_lecture(project_id, lecture_id) if lecture_id else None
        if lecture:
            open_saved_lecture(lecture)
        else:
            restore_background_lecture()
        st.rerun()


@st.fragment(run_every=1.0)
def watch_pipeline_job() -> None:
    job = snapshot()
    if job and job.status == "running":
        st.caption(f"עדיין בעבודה: {stage_label(job.stage)}")
        return
    if job and job.status in {"done", "error"}:
        st.rerun(scope="app")


def transcription_already_finished(live) -> bool:
    finished = str(getattr(live, "finished", None) or "").strip()
    handled = str(st.session_state.handled_live or "").strip()
    transcript = str(st.session_state.transcript or "").strip()
    if finished:
        return True
    if handled and transcript and handled == transcript and not browser_job_running():
        return True
    return False


def handle_recorder_events(live, *, project_id: str, phase: str) -> str:
    if live is None:
        return phase
    action = str(live.action or "").strip()
    last_action = str(st.session_state.get("handled_recorder_action") or "")
    fresh_action = bool(action) and action != last_action
    if fresh_action:
        st.session_state.handled_recorder_action = action
    if action == "transcribing" and fresh_action and not transcription_already_finished(live):
        source = st.session_state.lecture_source or st.session_state.bg_source or "upload"
        st.session_state.lecture_source = source
        st.session_state.restore_hidden = True
        mark_background_job(kind="transcribe", stage="transcribe", project_id=project_id, source=source)
        persist_current_lecture()
        if st.session_state.view == "project" and phase not in {"menu", "idle"}:
            st.session_state.phase = "transcribing"
            phase = "transcribing"
    if action == "transcribe_error" and fresh_action:
        message = "התמלול נכשל."
        st.session_state.auto_error = message
        st.session_state.bg_error = message
        persist_lecture_record(
            project_id,
            lecture_id=str(st.session_state.lecture_id or st.session_state.bg_lecture_id or ""),
            course=st.session_state.course,
            terms=st.session_state.terms,
            transcript=st.session_state.transcript,
            source=st.session_state.lecture_source or st.session_state.bg_source,
            job_status="error",
            job_stage="transcribe",
            job_error=message,
        )
        clear_background_job()
        st.session_state.bg_error = message
        st.session_state.phase = "menu" if st.session_state.view == "project" else "idle"
        st.rerun()
    if fresh_action and action == "menu" and phase in {"idle", "summary", "paste", "details", "processing", "transcribing"}:
        persist_current_lecture()
        if st.session_state.view == "project":
            st.session_state.phase = "menu"
            st.rerun()
    if fresh_action and action == "idle" and phase == "menu":
        st.session_state.phase = "idle"
        st.rerun()
    if fresh_action and action == "paste" and phase in {"idle", "menu"}:
        if not guard_new_lecture():
            st.rerun()
        persist_current_lecture()
        st.session_state.lecture_id = ""
        st.session_state.phase = "paste"
        st.session_state.lecture_source = "paste"
        st.session_state.restore_hidden = True
        st.session_state.transcript = ""
        st.session_state.cleaned = ""
        st.session_state.summary = ""
        st.session_state.result_md = ""
        st.rerun()
    if fresh_action and action == "recording":
        if lecture_job_busy() and st.session_state.bg_kind != "transcribe":
            guard_new_lecture()
        else:
            persist_current_lecture()
            if not browser_job_running():
                st.session_state.lecture_id = ""
            st.session_state.phase = "recording"
            st.session_state.lecture_source = "record"
            st.session_state.auto_error = ""
            st.session_state.restore_hidden = True
            mark_background_job(
                kind="transcribe",
                stage="transcribe",
                project_id=project_id,
                source="record",
            )
            phase = "recording"
    if fresh_action and action == "next":
        if not guard_new_lecture():
            st.rerun()
        persist_current_lecture()
        reset_lecture()
        st.rerun()

    finished = str(live.finished or "").strip()
    handled = str(st.session_state.handled_live or "").strip()
    if finished and finished != handled:
        st.session_state.handled_live = finished
        st.session_state.transcript = finished
        st.session_state.cleaned = ""
        st.session_state.summary = ""
        st.session_state.result_md = ""
        if st.session_state.lecture_source != "record" and st.session_state.bg_source != "record":
            st.session_state.lecture_source = st.session_state.lecture_source or "upload"
        st.session_state.restore_hidden = True
        saved = persist_lecture_record(
            project_id,
            lecture_id=str(st.session_state.lecture_id or st.session_state.bg_lecture_id or ""),
            course=st.session_state.course,
            terms=st.session_state.terms,
            transcript=finished,
            source=st.session_state.lecture_source or st.session_state.bg_source or "upload",
            clear_job=True,
        )
        if saved:
            st.session_state.lecture_id = saved["id"]
            st.session_state.bg_lecture_id = saved["id"]
            st.session_state.bg_project_id = project_id
        clear_background_job()
        st.session_state.bg_project_id = project_id
        st.session_state.bg_lecture_id = str(st.session_state.lecture_id or "")
        if st.session_state.view == "project":
            st.session_state.phase = "details"
            st.rerun()
        st.session_state.phase = "idle"
    return st.session_state.phase


def render_home() -> None:
    render_summe_logo("מתמלל ומסכם ההרצאות שלכם!")
    render_background_banner()
    projects = list_projects()
    if projects:
        st.markdown('<div class="project-kicker">פתחו פרויקט כדי לראות את ההרצאות שלו.</div>', unsafe_allow_html=True)
        for project in projects:
            if st.button(project["name"], key=f"open_project_{project['id']}", use_container_width=True):
                open_project(project["id"])
                st.rerun()
    else:
        st.markdown('<div class="project-kicker">עדיין אין פרויקטים. צרו פרויקט כדי לשמור הרצאות.</div>', unsafe_allow_html=True)

    name = st.text_input(
        "שם הפרויקט",
        value=st.session_state.new_project_name,
        placeholder="צור פרויקט חדש",
        label_visibility="collapsed",
    )
    st.session_state.new_project_name = name
    if st.button("צרו פרויקט", type="primary", disabled=not name.strip()):
        try:
            project = create_project(name)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.session_state.new_project_name = ""
            open_project(project["id"])
            st.rerun()


def render_project_header(project: dict) -> None:
    if st.button("חזרה לפרויקטים"):
        close_project()
        st.rerun()
    st.markdown(f"### {project['name']}")
    if st.session_state.phase not in {"idle", "menu"}:
        return
    project_id = str(project.get("id") or "")
    if st.session_state.confirming_delete_project:
        st.markdown("למחוק את הפרויקט ואת כל ההרצאות שלו?")
        if st.session_state.delete_project_error:
            st.error(st.session_state.delete_project_error)
        delete_col, cancel_col = st.columns(2)
        with delete_col:
            if st.button("מחקו פרויקט", type="primary"):
                if project_job_running(project_id):
                    st.session_state.delete_project_error = "אי אפשר למחוק פרויקט בזמן שהרצאה בעבודה."
                    st.rerun()
                try:
                    delete_project(project_id)
                except ValueError as exc:
                    st.session_state.delete_project_error = str(exc)
                    st.rerun()
                else:
                    if str(st.session_state.bg_project_id or "") == project_id:
                        clear_background_job()
                    reset_lecture()
                    st.session_state.view = "home"
                    st.session_state.project_id = ""
                    st.session_state.phase = "idle"
                    st.session_state.course = ""
                    st.session_state.terms = ""
                    reset_rename()
                    st.rerun()
        with cancel_col:
            if st.button("ביטול"):
                reset_rename()
                st.rerun()
        return
    if st.session_state.renaming_project:
        draft = st.text_input(
            "שם חדש לפרויקט",
            key="rename_project_input",
            placeholder="שם הפרויקט",
            label_visibility="collapsed",
        )
        if st.session_state.rename_project_error:
            st.error(st.session_state.rename_project_error)
        save_col, cancel_col = st.columns(2)
        with save_col:
            if st.button("שמרו שם", type="primary", disabled=not str(draft or "").strip()):
                try:
                    rename_project(project_id, draft)
                except ValueError as exc:
                    st.session_state.rename_project_error = str(exc)
                    st.rerun()
                else:
                    reset_rename()
                    st.rerun()
        with cancel_col:
            if st.button("ביטול"):
                reset_rename()
                st.rerun()
        return
    rename_col, delete_col = st.columns(2)
    with rename_col:
        if st.button("שנו שם"):
            st.session_state.renaming_project = True
            st.session_state.rename_project_input = str(project.get("name") or "")
            st.session_state.rename_project_error = ""
            st.session_state.renaming_lecture_id = ""
            st.session_state.confirming_delete_lecture_id = ""
            st.session_state.delete_lecture_error = ""
            st.rerun()
    with delete_col:
        if st.button("מחקו פרויקט"):
            st.session_state.confirming_delete_project = True
            st.session_state.delete_project_error = ""
            st.session_state.renaming_lecture_id = ""
            st.session_state.confirming_delete_lecture_id = ""
            st.session_state.delete_lecture_error = ""
            st.rerun()
    if project_is_ready(project):
        if st.button("החזירו לפרויקט כללי"):
            set_project_kind(project_id, KIND_GENERAL)
            st.rerun()
    elif st.button("סמנו כמוכן"):
        set_project_kind(project_id, KIND_READY)
        st.rerun()


def render_lecture_list(project_id: str) -> None:
    lectures = list_lectures(project_id)
    if not lectures:
        st.markdown('<div class="project-kicker">אין עדיין הרצאות בפרויקט הזה.</div>', unsafe_allow_html=True)
        return
    st.markdown('<div class="project-kicker">הרצאות בפרויקט</div>', unsafe_allow_html=True)
    renaming_id = str(st.session_state.renaming_lecture_id or "")
    deleting_id = str(st.session_state.confirming_delete_lecture_id or "")
    for lecture in lectures:
        lecture_id = str(lecture.get("id") or "")
        title = lecture_title(lecture)
        job_label = lecture_job_label(lecture)
        if job_label:
            title = f"{title} · {job_label}"
        if st.session_state.lecture_id == lecture_id:
            title = f"{title} · פתוחה"
        if deleting_id == lecture_id:
            st.markdown("למחוק את ההרצאה?")
            if st.session_state.delete_lecture_error:
                st.error(st.session_state.delete_lecture_error)
            delete_col, cancel_col = st.columns(2)
            with delete_col:
                if st.button("מחקו הרצאה", type="primary", key=f"confirm_delete_lecture_{lecture_id}"):
                    if lecture_job_running(project_id, lecture_id):
                        st.session_state.delete_lecture_error = "אי אפשר למחוק הרצאה בזמן שהיא בעבודה."
                        st.rerun()
                    try:
                        delete_lecture(project_id, lecture_id)
                    except ValueError as exc:
                        st.session_state.delete_lecture_error = str(exc)
                        st.rerun()
                    else:
                        close_deleted_lecture(project_id, lecture_id)
                        reset_rename()
                        st.rerun()
            with cancel_col:
                if st.button("ביטול", key=f"cancel_delete_lecture_{lecture_id}"):
                    reset_rename()
                    st.rerun()
            continue
        if renaming_id == lecture_id:
            draft = st.text_input(
                "שם חדש להרצאה",
                value=lecture_title(lecture),
                key=f"rename_lecture_input_{lecture_id}",
                placeholder="שם ההרצאה",
                label_visibility="collapsed",
            )
            if st.session_state.rename_lecture_error:
                st.error(st.session_state.rename_lecture_error)
            save_col, cancel_col = st.columns(2)
            with save_col:
                if st.button("שמרו שם", type="primary", key=f"save_lecture_name_{lecture_id}", disabled=not str(draft or "").strip()):
                    try:
                        rename_lecture(project_id, lecture_id, draft)
                    except ValueError as exc:
                        st.session_state.rename_lecture_error = str(exc)
                        st.rerun()
                    else:
                        reset_rename()
                        st.rerun()
            with cancel_col:
                if st.button("ביטול", key=f"cancel_lecture_name_{lecture_id}"):
                    reset_rename()
                    st.rerun()
            continue
        open_col, rename_col, delete_col = st.columns([3, 1, 1])
        with open_col:
            if st.button(title, key=f"open_lecture_{lecture_id}", use_container_width=True):
                loaded = get_lecture(project_id, lecture_id)
                if loaded:
                    open_saved_lecture(loaded)
                    st.rerun()
        with rename_col:
            if st.button("שנו שם", key=f"rename_lecture_{lecture_id}", use_container_width=True):
                st.session_state.renaming_lecture_id = lecture_id
                st.session_state.rename_lecture_error = ""
                st.session_state.renaming_project = False
                st.session_state.confirming_delete_project = False
                st.session_state.confirming_delete_lecture_id = ""
                st.session_state.delete_lecture_error = ""
                st.rerun()
        with delete_col:
            if st.button("מחקו הרצאה", key=f"delete_lecture_{lecture_id}", use_container_width=True):
                st.session_state.confirming_delete_lecture_id = lecture_id
                st.session_state.delete_lecture_error = ""
                st.session_state.renaming_lecture_id = ""
                st.session_state.rename_lecture_error = ""
                st.session_state.renaming_project = False
                st.session_state.confirming_delete_project = False
                st.rerun()


def local_gemini_key(server_api_key: str) -> str:
    if server_api_key:
        return server_api_key
    if st.session_state.local_api_key_ok and st.session_state.local_api_key:
        return st.session_state.local_api_key
    local_key = st.text_input(
        "מפתח Gemini מקומי",
        type="password",
        value=st.session_state.local_api_key,
        help="לשימוש מקומי בלבד. בפריסה המפתח נשמר בשרת.",
        label_visibility="collapsed",
        placeholder="מפתח Gemini מקומי",
    )
    entered = (local_key or "").strip()
    if entered and entered != st.session_state.local_api_key_checked:
        try:
            validate_api_key(entered)
        except Exception as exc:
            st.session_state.local_api_key = entered
            st.session_state.local_api_key_ok = False
            st.session_state.local_api_key_checked = entered
            st.session_state.local_api_key_error = str(exc)
        else:
            st.session_state.local_api_key = entered
            st.session_state.local_api_key_ok = True
            st.session_state.local_api_key_checked = entered
            st.session_state.local_api_key_error = ""
            st.rerun()
    elif entered:
        st.session_state.local_api_key = entered
    if st.session_state.local_api_key_error:
        st.error(st.session_state.local_api_key_error)
    return st.session_state.local_api_key if st.session_state.local_api_key_ok else ""


def render_saved_lecture_notes(*, download_prefix: str) -> None:
    if st.session_state.summary:
        st.markdown(st.session_state.summary)
        if st.button("תמלול נקי"):
            st.session_state.show_cleaned = not st.session_state.show_cleaned
            st.rerun()
        if st.session_state.show_cleaned:
            st.markdown(st.session_state.cleaned)
        offer_raw_transcript_download(
            st.session_state.transcript,
            st.session_state.course,
            key=f"raw_transcript_{download_prefix}",
        )
        stem = download_stem(st.session_state.course)
        clean_text = to_plain_text(st.session_state.cleaned)
        pdf_col, text_col, md_col = st.columns(3)
        with pdf_col:
            try:
                pdf_bytes = summary_pdf(st.session_state.summary, st.session_state.course)
                st.download_button(
                    "הורדת סיכום PDF",
                    data=pdf_bytes,
                    file_name=f"{stem}-summary.pdf",
                    mime="application/pdf",
                )
            except Exception as exc:
                st.error(f"יצירת ה-PDF נכשלה: {exc}")
        with text_col:
            st.download_button(
                "הורדת תמלול נקי",
                data=clean_text.encode("utf-8"),
                file_name=f"{stem}-clean.txt",
                mime="text/plain",
            )
        with md_col:
            st.download_button(
                "הורדת Markdown",
                data=st.session_state.result_md.encode("utf-8"),
                file_name=f"{stem}-notes.md",
                mime="text/markdown",
            )
        return
    transcript = str(st.session_state.transcript or "").strip()
    if transcript:
        st.markdown(transcript)
        offer_raw_transcript_download(
            transcript,
            st.session_state.course,
            key=f"raw_transcript_{download_prefix}",
        )
        return
    if current_lecture_job_running() or lecture_timer_active(str(st.session_state.phase or "")):
        st.markdown("ההרצאה עדיין בעבודה.")
        return
    st.markdown("אין עדיין סיכום שמור להרצאה הזו.")


def mount_hidden_background_recorder() -> None:
    if not browser_job_running():
        return
    try:
        live = lecture_recorder(
            terms=st.session_state.terms,
            phase="transcribing",
            transcript=st.session_state.transcript,
            course=st.session_state.course,
            source=st.session_state.bg_source or st.session_state.lecture_source,
            project_id=st.session_state.bg_project_id,
            hidden=True,
            started_at=current_job_started_at(),
            job_running=True,
        )
    except FileNotFoundError as exc:
        live = None
        st.error(str(exc))
    handle_recorder_events(
        live,
        project_id=str(st.session_state.bg_project_id or ""),
        phase="transcribing",
    )


def render_ready_project(project: dict) -> None:
    mount_hidden_background_recorder()
    if pipeline_job_running() or snapshot():
        watch_pipeline_job()
    if st.session_state.auto_error:
        st.error(st.session_state.auto_error)
    phase = str(st.session_state.phase or "")
    lecture_open = bool(st.session_state.lecture_id) and phase not in {"idle", "menu"}
    if lecture_open:
        render_saved_lecture_notes(download_prefix="ready")
        if st.button("חזרה לרשימה"):
            persist_current_lecture()
            reset_lecture()
            st.session_state.phase = "idle"
            st.session_state.course = ""
            st.session_state.terms = ""
            st.rerun()
    render_lecture_list(str(project.get("id") or st.session_state.project_id))


def resolved_api_key(server_api_key: str) -> str:
    if server_api_key:
        return server_api_key
    if st.session_state.local_api_key_ok and st.session_state.local_api_key:
        return st.session_state.local_api_key
    return ""


def ensure_pipeline_job(api_key: str) -> None:
    persist_current_lecture()
    lecture_id = str(st.session_state.lecture_id or "").strip()
    project_id = str(st.session_state.project_id or st.session_state.bg_project_id or "").strip()
    transcript = str(st.session_state.transcript or "").strip()
    if not lecture_id or not project_id or not transcript:
        st.session_state.auto_error = "אין תמלול לשמירה."
        st.session_state.phase = "details"
        return
    try:
        job = start_pipeline_job(
            project_id=project_id,
            lecture_id=lecture_id,
            transcript=transcript,
            course=st.session_state.course,
            terms=st.session_state.terms,
            source=st.session_state.lecture_source,
            api_key=api_key,
            model=DEFAULT_MODEL,
        )
    except Exception as exc:
        st.session_state.auto_error = str(exc)
        return
    mark_background_job(
        kind="pipeline",
        stage=job.stage,
        project_id=project_id,
        lecture_id=lecture_id,
        source=st.session_state.lecture_source,
        started_at=int(job.started_at or 0),
        reset_timer=True,
    )
    st.session_state.pipeline_step = job.stage
    st.session_state.pipeline_armed = True


require_app_password()
init_state()
apply_pipeline_snapshot()
server_api_key = read_secret("GEMINI_API_KEY") or read_secret("GOOGLE_API_KEY")

if st.session_state.view != "project" or not get_project(st.session_state.project_id):
    st.session_state.view = "home"
    st.session_state.project_id = ""
    render_home()
    mount_hidden_background_recorder()
    if pipeline_job_running() or snapshot():
        watch_pipeline_job()
    st.stop()

project = get_project(st.session_state.project_id)
render_project_header(project)
render_background_banner(reopen=st.session_state.phase in {"idle", "menu"})

if project_is_ready(project):
    render_ready_project(project)
    st.stop()

if (
    st.session_state.phase in {"recording", "transcribing"}
    and (st.session_state.transcript or "").strip()
    and not browser_job_running()
    and not pipeline_job_running()
):
    st.session_state.phase = "details"

phase = st.session_state.phase
try:
    live = lecture_recorder(
        terms=st.session_state.terms,
        phase=phase,
        transcript=st.session_state.transcript,
        course=st.session_state.course,
        stage=st.session_state.pipeline_step if phase == "processing" else "",
        source=st.session_state.lecture_source or st.session_state.bg_source,
        project_id=st.session_state.project_id,
        started_at=current_job_started_at() if lecture_timer_active(phase) else 0,
        job_running=lecture_timer_active(phase),
    )
except FileNotFoundError as exc:
    live = None
    st.error(str(exc))

phase = handle_recorder_events(live, project_id=st.session_state.project_id, phase=phase)

saved_transcript = ""
if live is not None:
    saved_transcript = str(getattr(live, "saved", None) or "").strip()

phase = st.session_state.phase
api_key = resolved_api_key(server_api_key)

if phase in {"menu", "paste", "details"} and not server_api_key:
    api_key = local_gemini_key(server_api_key) or api_key
elif not server_api_key and st.session_state.local_api_key_ok:
    api_key = st.session_state.local_api_key

if st.session_state.auto_error:
    st.error(st.session_state.auto_error)

if phase in {"idle", "menu"}:
    render_lecture_list(st.session_state.project_id)

show_restore = (
    bool(saved_transcript)
    and not (st.session_state.transcript or "").strip()
    and phase in {"idle", "menu"}
    and not st.session_state.restore_hidden
    and not lecture_job_busy()
)
if show_restore:
    st.markdown("נשמר תמלול מהפעם הקודמת במחשב הזה.")
    restore_dl, restore_go = st.columns(2)
    with restore_dl:
        offer_raw_transcript_download(
            saved_transcript,
            st.session_state.course,
            key="raw_transcript_restore",
        )
    with restore_go:
        if st.button("המשיכו עם התמלול", type="primary"):
            if not guard_new_lecture():
                st.rerun()
            st.session_state.transcript = saved_transcript
            st.session_state.lecture_id = ""
            st.session_state.phase = "details"
            st.session_state.lecture_source = "paste"
            st.session_state.restore_hidden = True
            st.session_state.cleaned = ""
            st.session_state.summary = ""
            st.session_state.result_md = ""
            persist_current_lecture()
            st.rerun()

if phase == "paste":
    pasted = st.text_area(
        "תמלול",
        value=st.session_state.transcript,
        height=160,
        placeholder="הדביקו כאן את תמלול ההרצאה.",
        label_visibility="collapsed",
    )
    continue_col, back_col = st.columns(2)
    with continue_col:
        if st.button("המשיכו", type="primary", disabled=not pasted.strip()):
            st.session_state.transcript = pasted.strip()
            st.session_state.phase = "details"
            st.session_state.lecture_source = "paste"
            st.session_state.restore_hidden = True
            persist_current_lecture()
            st.rerun()
    with back_col:
        if st.button("חזרה לתפריט"):
            st.session_state.transcript = pasted
            st.session_state.phase = "menu"
            st.rerun()

if phase == "details":
    offer_raw_transcript_download(
        st.session_state.transcript,
        st.session_state.course,
        key="raw_transcript_details",
    )
    course = st.text_input(
        "שם הקורס",
        value=st.session_state.course,
        placeholder="למשל: אמלט",
    )
    terms = st.text_area(
        "מושגי מפתח",
        value=st.session_state.terms,
        placeholder="מונחים שעוזרים לתקן את התמלול",
        height=90,
    )
    continue_col, back_col = st.columns(2)
    with continue_col:
        if st.button("המשיכו", type="primary"):
            if lecture_job_busy() and str(st.session_state.bg_lecture_id or "") not in {"", str(st.session_state.lecture_id or "")}:
                guard_new_lecture()
                st.rerun()
            st.session_state.course = course.strip()
            st.session_state.terms = terms.strip()
            persist_current_lecture()
            st.session_state.phase = "processing"
            st.session_state.pipeline_step = "clean"
            st.session_state.pipeline_armed = False
            st.session_state.cleaned = ""
            st.session_state.summary = ""
            st.session_state.auto_error = ""
            st.session_state.bg_started_at = now_ms()
            st.rerun()
    with back_col:
        if st.button("חזרה לתפריט"):
            st.session_state.course = course.strip()
            st.session_state.terms = terms.strip()
            persist_current_lecture()
            st.session_state.phase = "menu"
            st.rerun()

if phase in {"transcribing", "recording"}:
    st.markdown("התמלול ממשיך גם אם חוזרים לתפריט או לפרויקטים.")
    if st.button("חזרה לתפריט"):
        persist_current_lecture()
        st.session_state.phase = "menu"
        st.rerun()

if phase == "processing":
    offer_raw_transcript_download(
        st.session_state.transcript,
        st.session_state.course,
        key="raw_transcript_processing",
    )
    st.markdown("הניקוי והסיכום ממשיכים גם אם חוזרים לתפריט או לפרויקטים.")
    if st.button("חזרה לתפריט"):
        persist_current_lecture()
        st.session_state.phase = "menu"
        st.rerun()
    if not pipeline_job_running():
        job = snapshot()
        if not job or job.lecture_id != str(st.session_state.lecture_id or ""):
            ensure_pipeline_job(api_key)
            apply_pipeline_snapshot()
    watch_pipeline_job()

if pipeline_job_running() and phase != "processing":
    watch_pipeline_job()

if phase == "summary" and st.session_state.summary:
    render_saved_lecture_notes(download_prefix="summary")
    render_lecture_list(st.session_state.project_id)
