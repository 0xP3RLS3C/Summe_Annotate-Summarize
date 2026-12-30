"""Lecture notes: record or paste a transcript, then clean and summarize it."""

import hmac
import os
from pathlib import Path

import streamlit as st

from pipeline import DEFAULT_MODEL, STRONGER_MODEL, run_pipeline, to_markdown
from recorder import lecture_recorder

SAMPLE_PATH = Path(__file__).with_name("sample_transcript.txt")

st.set_page_config(page_title="סיכום הרצאה", layout="wide")
st.markdown(
    """
    <style>
      .block-container { direction: rtl; }
      textarea, [data-testid="stMarkdown"] { text-align: right; }
      [data-baseweb="input"] input { text-align: right; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("סיכום הרצאה מהקלטה חיה")
st.caption(
    "מקליטים את ההרצאה, tinyasr מתמלל במכשיר, ואז המודל מנקה את התמלול ומסכם אותו. "
    "אפשר גם להדביק תמלול ידנית."
)

if "transcript" not in st.session_state:
    st.session_state.transcript = ""
if "result_md" not in st.session_state:
    st.session_state.result_md = ""
    st.session_state.cleaned = ""
    st.session_state.summary = ""
if "handled_live" not in st.session_state:
    st.session_state.handled_live = ""
if "auto_error" not in st.session_state:
    st.session_state.auto_error = ""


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


require_app_password()
server_api_key = read_secret("GEMINI_API_KEY") or read_secret("GOOGLE_API_KEY")


def load_sample() -> None:
    st.session_state.transcript = SAMPLE_PATH.read_text(encoding="utf-8")


def summarize(transcript: str, course: str, terms: str, model: str, api_key: str) -> None:
    result = run_pipeline(
        transcript,
        course=course,
        terms=terms,
        model=model,
        api_key=api_key,
    )
    st.session_state.cleaned = result.cleaned
    st.session_state.summary = result.summary
    st.session_state.result_md = to_markdown(result, course)
    st.session_state.auto_error = ""


with st.sidebar:
    st.header("הגדרות")
    if server_api_key:
        api_key = server_api_key
        st.caption("מפתח Gemini מוגדר בשרת. אין צורך להדביק מפתח.")
    else:
        api_key = st.text_input(
            "מפתח Gemini",
            type="password",
            help="לשימוש מקומי. בפריסה המפתח נשמר בשרת, לא אצל כל משתמש.",
        )
    model = st.selectbox(
        "מודל",
        [DEFAULT_MODEL, STRONGER_MODEL],
        help="gemini-3.5-flash-lite הוא המודל הזמין לחשבונות חדשים. gemini-3.8-flash חזק יותר לסיכום.",
    )
    course = st.text_input("שם הקורס", placeholder="למשל: מבוא ללמידת מכונה")
    terms = st.text_area(
        "מושגי מפתח",
        placeholder="overfitting, cross-validation, supervised learning",
        height=100,
        help="5–10 מונחים עוזרים לתקן שיבושי עברית-אנגלית בתמלול.",
    )
    auto_summarize = st.checkbox("אחרי ההקלטה: נקה וסכם אוטומטית", value=True)

st.subheader("הקלטה חיה")
st.caption("התחילו הקלטה בתחילת השיעור ועצרו בסוף. בזמן ההקלטה אל תשנו את ההגדרות בצד.")
try:
    live = lecture_recorder(terms=terms)
except FileNotFoundError as exc:
    live = None
    st.error(str(exc))

if live is not None and live.finished:
    finished = str(live.finished).strip()
    if finished and finished != st.session_state.handled_live:
        st.session_state.handled_live = finished
        st.session_state.transcript = finished
        st.session_state.cleaned = ""
        st.session_state.summary = ""
        st.session_state.result_md = ""
        if auto_summarize:
            try:
                with st.spinner("מנקה ומסכם את ההרצאה…"):
                    summarize(finished, course, terms, model, api_key)
            except Exception as exc:
                st.session_state.auto_error = str(exc)

if st.session_state.auto_error:
    st.error(st.session_state.auto_error)

st.button("טען תמלול לדוגמה", on_click=load_sample)
transcript = st.text_area(
    "תמלול גולמי",
    key="transcript",
    height=220,
    placeholder="התמלול מההקלטה יופיע כאן. אפשר גם להדביק תמלול ידנית.",
)

run = st.button("נקה ואז סכם", type="primary", disabled=not transcript.strip())

if run:
    try:
        with st.status("מעבד את ההרצאה…", expanded=True) as status:
            st.write("שלב א׳: ניקוי וסידור התמלול.")
            st.write("שלב ב׳: סיכום מהטקסט הנקי בלבד.")
            summarize(transcript, course, terms, model, api_key)
            status.update(label="הסיכום מוכן", state="complete")
    except Exception as exc:
        st.error(str(exc))

if st.session_state.summary:
    summary_col, cleaned_col = st.columns(2)
    with summary_col:
        st.subheader("סיכום")
        st.markdown(st.session_state.summary)
    with cleaned_col:
        st.subheader("תמלול נקי")
        st.markdown(st.session_state.cleaned)
    st.download_button(
        "הורדת Markdown",
        data=st.session_state.result_md.encode("utf-8"),
        file_name="lecture-notes.md",
        mime="text/markdown",
    )
