# Lecture notes — project backlog

This file is the source of truth for goals, to-dos, future integrations, and other project notes. Drop items in chat; they get filed here.

## How to use this chat

- Drop anything: a goal, a to-do, a future integration, a constraint, a question.
- Items are captured first, then prioritized. Building starts only when you ask to implement.
- Status values: `inbox`, `now`, `next`, `later`, `done`, `parked`.

## Product today

Local Streamlit page: tap Summe to record a lecture, upload audio, or paste a transcript. tinyasr transcribes in the browser. After the transcript exists, add course name and key terms, then clean and summarize. Download a PDF summary, a clean text copy of the lecture, or Markdown.

Core bet: after an editor pass that keeps the lecturer’s content, a student would trust the structured summary.

Still later: Notion, Google Docs, mobile app, NotebookLM after summary. Requested next: in-app lecture library with dashboard, storage, and courses.

## Goals

- [now] Prove the core bet with real lecture transcripts.
- [inbox] Deploy to other people without asking each user for a Gemini API key.
- [done] First real Markdown output saved: `C:\Users\perli\OneDrive\Desktop\לימודים\אמלט\lecture-notes.md` (Latin America / populism lecture).
- [done] Live recording, audio/video upload, and in-browser tinyasr transcription.
- [done] Download the summary as a PDF, and download a clean text version of the lecture text.
- [done] Design: clean, minimal, modern main page. Every lecture action goes through the Summe avatar button. Implemented.
- [done] Architecture model of the lecture-notes system. Lives in `architecture.md` and the Cursor canvas Lecture-notes architecture.
- [inbox] User replaced the sample text with a real lecture transcript. Saved `sample_transcript.txt` still holds the original machine-learning demo (last write 12:45).

## Now

- [now] Review the first real output for study-trust: leftover transcription errors, missing course name, and whether the summary is accurate enough to learn from.

## Next

- [next] Add a status bar for the file upload pipeline. Today upload status sits as a quiet line under Summe (`מפענחת את הקובץ…`, then transcription percent). Requested: a visible status bar across upload → decode → transcribe → clean → summarize.
- [next] Mini Notion inside the app for recorded lectures: dashboard, storage, and courses. Keep lectures after they are recorded, browse them, and group them by course. Not implemented.

## Later / future integrations

Mentioned in the original product blueprint; not scheduled yet:

- [later] Export to Notion or Google Docs.
- [later] Meet students where they already share notes (for example Telegram).
- [later] Mobile app integration.
- [later] Integrate NotebookLM for later use after the summary is done.

## Inbox

- [inbox] Breakpoint review requested. Ranked findings: `breakpoints.md`. Visual copy: Cursor canvas Lecture-notes breakpoints.

Quality issues seen in the first real output (not yet confirmed as work):

- [inbox] Cleaned text still has garbled words: `מילתאי`, `המתועسات`, `כמ מעצמה`, `הקקרות`, `המוחלות`, `לזaro`.
- [inbox] Summary repeats a typo (`מכררות`) and a mixed-script name (`לזaro קרדנס`).
- [inbox] Download title is `הרצאה` because the course name was empty; lecture title appears only inside the summary.
- [inbox] Cleaned text mentions נאו-פופוליזם; the summary does not.
- [inbox] Evaluate an open-weights Hebrew model (DictaLM 3.0) as a replacement for Gemini on cleanup and summary.
- [inbox] Reconsider hosting. University WiFi blocks `summ-me.streamlit.app`, and the user does not expect to get around that campus rule. Streamlit Community Cloud cannot use a custom domain.
- [inbox] University WiFi blocks `summ-me.streamlit.app`. Cisco Umbrella treats that host as a security threat, so the browser shows a certificate error. Other Streamlit names, Hugging Face Spaces, Render, Railway, and PythonAnywhere currently open on the same network. A new hostname can still be flagged later.
- [inbox] Transcription feels slow. Likely causes: in-browser single-thread tinyasr; first-load 36 MB Hebrew model; full decode of long files; live recording does a second full-file pass after stop; then Gemini cleanup/summary. Course video on disk is ~90 min / ~980 MB.
- [inbox] Design: one shared template for the whole Summe page, including text boxes. A spicier font is allowed. Not implemented.
- [inbox] Design: make the Summe avatar more prolific and more unique. It does not have to be human. Not implemented.
- [done] Pricing overview for deploy options: user key, hosted Gemini, free tier, hosted DictaLM GPU, local open model.

## Decisions

- First version tested transcript cleanup and summary quality. Live recording and tinyasr were added after that.
- User wants the sample text to be a real lecture, not the machine-learning demo.
- User wants to deploy to people; the current Gemini API-key prompt is a blocker.
- User is on university WiFi and does not expect to bypass the block on `summ-me.streamlit.app`. Other hosting options should be considered before another deploy.
- Go-to-market thinking lives in a separate chat; this backlog tracks product work unless you add GTM items here.
- App design lives in a separate chat; living design notes are in `design.md`. This backlog tracks product work unless you add design items here.
- Main page design: clean, minimal, modern. Every lecture action goes through the Summe avatar button. Implemented.
- Next visual notes, not implemented: one shared style for every control including text boxes; a spicier font is allowed; Summe should be more unique and need not be human. A third note was started and not finished.

## Notes

- Architecture model requested. Text and mermaid live in `architecture.md`. Visual model: Cursor canvas Lecture-notes architecture.
- Breakpoint review requested. Findings live in `breakpoints.md`. Visual copy: Cursor canvas Lecture-notes breakpoints.
- App: `app.py`, pipeline: `pipeline.py`, tests: `test_pipeline.py`.
- Default model: `gemini-3.5-flash-lite`. Model choice is hidden from the main page.
- First real course folder: `C:\Users\perli\OneDrive\Desktop\לימודים\אמלט`.
- Sample file: `sample_transcript.txt`. The Summe main page does not load it.
- Design notes: `design.md`.
- Pricing snapshot 30 Dec 2026: Flash-Lite $0.30 / $2.50 per 1M tokens; 3.8 Flash intro $0.75 / $3.75 until 31 Dec 2026, then $1.50 / $7.50.
