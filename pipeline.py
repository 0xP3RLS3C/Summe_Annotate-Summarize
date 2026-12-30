"""Two-step lecture editor: clean a raw transcript, then summarize it."""

from __future__ import annotations

import os
from dataclasses import dataclass

from google import genai

DEFAULT_MODEL = "gemini-3.5-flash-lite"
STRONGER_MODEL = "gemini-3.8-flash"

CLEAN_INSTRUCTION = """אתה עורך אקדמי מומחה. לפניך תמלול גולמי של הרצאה אקדמית בעברית שהופק אוטומטית ועלול להכיל שגיאות כתיב, מילות מילוי, חזרות ושיחות רקע. המשימות שלך:

1. תקן שגיאות תמלול לפי ההקשר המקצועי של השיעור (שים לב למונחים באנגלית/לועזית).
2. סנן לחלוטין רעשי רקע, שיחות צד של סטודנטים, בדיחות לא קשורות והפסקות טכניות (למשל: 'שומעים אותי?', 'חכו דקה אני מסדר את המצגת').
3. שמור על כל הידע המקצועי, הדוגמאות וההסברים של המרצה.
4. ארגן את הטקסט לפסקאות ברורות עם כותרות משנה לפי נושאים.

החזר רק את הטקסט הנקי, בלי הקדמה ובלי הסבר על מה שערכת."""

SUMMARY_INSTRUCTION = """בהתבסס על הטקסט הנקי של ההרצאה, הפק סיכום אקדמי מקיף במבנה הבא:

- כותרת ההרצאה ונושא מרכזי (2–3 משפטים).
- נקודות מפתח / מושגי יסוד (כולל הגדרות).
- פירוט הנושאים (כותרות ונקודות, שמירה על עקביות לוגית).
- דוגמאות ותרגילים שהוזכרו בכיתה.
- מטלות / הודעות חשובות לסיום (אם היו).

כתוב בעברית, ב-Markdown. אל תוסיף ידע שלא הופיע בטקסט הנקי. אם סעיף לא הופיע בהרצאה, כתוב שלא צוין."""


@dataclass(frozen=True)
class LectureResult:
    cleaned: str
    summary: str


def resolve_api_key(explicit: str | None = None) -> str:
    key = (explicit or "").strip() or os.environ.get("GEMINI_API_KEY", "").strip()
    key = key or os.environ.get("GOOGLE_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "חסר מפתח API. הזינו מפתח מקומי אחרי לחיצה על Summe, או הגדירו את המשתנה GEMINI_API_KEY."
        )
    return key


def validate_api_key(api_key: str) -> None:
    """Confirm a Gemini key can actually reach the API."""
    key = (api_key or "").strip()
    if not key:
        raise RuntimeError("חסר מפתח Gemini.")
    client = genai.Client(api_key=key)
    try:
        pager = client.models.list(config={"page_size": 1})
        next(iter(pager), None)
    except Exception as exc:
        raise RuntimeError("מפתח Gemini נדחה. בדקו את המפתח ונסו שוב.") from exc


def build_clean_input(transcript: str, course: str, terms: str) -> str:
    course_line = course.strip() or "לא צוין"
    terms_line = terms.strip() or "לא סופקו"
    return (
        f"שם הקורס: {course_line}\n"
        f"מושגי מפתח לתיקון שיבושים פונטיים (עברית/אנגלית): {terms_line}\n\n"
        "תמלול גולמי:\n"
        f"{transcript.strip()}"
    )


def build_summary_input(cleaned: str, course: str) -> str:
    course_line = course.strip() or "לא צוין"
    return f"שם הקורס: {course_line}\n\nטקסט נקי של ההרצאה:\n{cleaned.strip()}"


def _generate(client: genai.Client, model: str, instruction: str, content: str) -> str:
    interaction = client.interactions.create(
        model=model,
        input=content,
        system_instruction=instruction,
        store=False,
        generation_config={"thinking_level": "medium"},
    )
    text = (interaction.output_text or "").strip()
    if not text:
        raise RuntimeError("המודל החזיר תשובה ריקה.")
    return text


def clean_transcript(
    transcript: str,
    course: str = "",
    terms: str = "",
    model: str = DEFAULT_MODEL,
    api_key: str | None = None,
) -> str:
    if not transcript.strip():
        raise ValueError("הדביקו תמלול לפני שמריצים את הצינור.")
    client = genai.Client(api_key=resolve_api_key(api_key))
    model_id = (model or DEFAULT_MODEL).strip()
    return _generate(
        client,
        model_id,
        CLEAN_INSTRUCTION,
        build_clean_input(transcript, course, terms),
    )


def summarize_cleaned(
    cleaned: str,
    course: str = "",
    model: str = DEFAULT_MODEL,
    api_key: str | None = None,
) -> str:
    if not cleaned.strip():
        raise ValueError("אין תמלול נקי לסיכום.")
    client = genai.Client(api_key=resolve_api_key(api_key))
    model_id = (model or DEFAULT_MODEL).strip()
    return _generate(
        client,
        model_id,
        SUMMARY_INSTRUCTION,
        build_summary_input(cleaned, course),
    )


def run_pipeline(
    transcript: str,
    course: str = "",
    terms: str = "",
    model: str = DEFAULT_MODEL,
    api_key: str | None = None,
) -> LectureResult:
    cleaned = clean_transcript(
        transcript,
        course=course,
        terms=terms,
        model=model,
        api_key=api_key,
    )
    summary = summarize_cleaned(
        cleaned,
        course=course,
        model=model,
        api_key=api_key,
    )
    return LectureResult(cleaned=cleaned, summary=summary)


def to_markdown(result: LectureResult, course: str = "") -> str:
    title = course.strip() or "הרצאה"
    return (
        f"# סיכום — {title}\n\n"
        f"{result.summary.strip()}\n\n"
        "---\n\n"
        f"# תמלול נקי — {title}\n\n"
        f"{result.cleaned.strip()}\n"
    )
