"""Build a Hebrew PDF summary and a plain-text copy of the cleaned lecture."""

from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF

FONT_DIR = Path(__file__).with_name("fonts")
FONT_REGULAR = FONT_DIR / "NotoSansHebrew-Regular.ttf"
FONT_BOLD = FONT_DIR / "NotoSansHebrew-Bold.ttf"

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")
_BULLET = re.compile(r"^[-*+]\s+(.*)$")
_NUMBERED = re.compile(r"^(\d+)[.)]\s+(.*)$")
_RULE = re.compile(r"^(-{3,}|\*{3,}|_{3,})$")
_BOLD = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")
_ITALIC = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")


def to_plain_text(markdown: str) -> str:
    """Turn cleaned lecture Markdown into readable plain text."""
    lines: list[str] = []
    for raw in markdown.splitlines():
        stripped = raw.strip()
        if not stripped:
            lines.append("")
            continue
        if _RULE.match(stripped):
            lines.append("")
            continue
        heading = _HEADING.match(stripped)
        if heading:
            lines.append(_strip_markup(heading.group(2)))
            lines.append("")
            continue
        bullet = _BULLET.match(stripped)
        if bullet:
            lines.append("• " + _strip_markup(bullet.group(1)))
            continue
        numbered = _NUMBERED.match(stripped)
        if numbered:
            lines.append(f"{numbered.group(1)}. {_strip_markup(numbered.group(2))}")
            continue
        lines.append(_strip_markup(stripped))
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text + "\n"


def summary_pdf(summary: str, course: str = "") -> bytes:
    """Render the lecture summary as a right-to-left PDF."""
    if not FONT_REGULAR.is_file() or not FONT_BOLD.is_file():
        raise FileNotFoundError("חסרים קבצי הגופן ליצירת PDF.")

    title = course.strip() or "הרצאה"
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(18, 18, 18)
    pdf.add_font("Lecture", "", str(FONT_REGULAR))
    pdf.add_font("Lecture", "B", str(FONT_BOLD))
    pdf.set_text_shaping(use_shaping_engine=True, direction="rtl", script="hebr", language="heb")
    pdf.add_page()

    pdf.set_font("Lecture", "B", 18)
    pdf.multi_cell(0, 10, f"סיכום — {title}", align="R", markdown=False)
    pdf.ln(3)

    for kind, text in _blocks(summary):
        if kind == "blank":
            pdf.ln(2)
            continue
        if kind == "rule":
            y = pdf.get_y() + 1
            pdf.set_draw_color(180, 180, 180)
            pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
            pdf.ln(4)
            continue
        if kind == "heading":
            pdf.ln(2)
            pdf.set_font("Lecture", "B", 13)
            pdf.multi_cell(0, 8, text, align="R", markdown=True)
            pdf.ln(1)
            continue
        pdf.set_font("Lecture", "", 11)
        pdf.multi_cell(0, 7, text, align="R", markdown=True)
        pdf.ln(1)

    out = pdf.output()
    return bytes(out)


def download_stem(course: str) -> str:
    stem = re.sub(r"[^\w\-]+", "-", course.strip(), flags=re.UNICODE).strip("-")
    return stem or "lecture"


def raw_transcript_filename(course: str = "") -> str:
    """Filename for the raw lecture transcript download."""
    if course.strip():
        return f"{download_stem(course)}-transcript.txt"
    return "lecture-transcript.txt"


def _strip_markup(text: str) -> str:
    text = _BOLD.sub(lambda m: m.group(1) or m.group(2) or "", text)
    text = _ITALIC.sub(r"\1", text)
    return text.strip()


def _blocks(markdown: str) -> list[tuple[str, str]]:
    blocks: list[tuple[str, str]] = []
    for raw in markdown.splitlines():
        stripped = raw.strip()
        if not stripped:
            blocks.append(("blank", ""))
            continue
        if _RULE.match(stripped):
            blocks.append(("rule", ""))
            continue
        heading = _HEADING.match(stripped)
        if heading:
            blocks.append(("heading", heading.group(2).strip()))
            continue
        bullet = _BULLET.match(stripped)
        if bullet:
            blocks.append(("bullet", "• " + bullet.group(1).strip()))
            continue
        numbered = _NUMBERED.match(stripped)
        if numbered:
            blocks.append(("number", f"{numbered.group(1)}. {numbered.group(2).strip()}"))
            continue
        blocks.append(("para", stripped))
    return blocks
