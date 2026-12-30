# Lecture notes — project backlog

This file is the source of truth for goals, to-dos, future integrations, and other project notes. Drop items in chat; they get filed here.

## How to use this chat

- Drop anything: a goal, a to-do, a future integration, a constraint, a question.
- Items are captured first, then prioritized. Building starts only when you ask to implement.
- Status values: `inbox`, `now`, `next`, `later`, `done`, `parked`.

## Product today

Local Streamlit page: record a lecture or upload audio, transcribe with tinyasr in the browser, or paste a transcript. Optionally add course name and key terms, then clean and summarize. Download Markdown.

Core bet: after an editor pass that keeps the lecturer’s content, a student would trust the structured summary.

Still later: PDF, Notion, Google Docs, mobile app.

## Goals

- [now] Prove the core bet with real lecture transcripts.
- [inbox] Deploy to other people without asking each user for a Gemini API key.
- [done] First real Markdown output saved: `C:\Users\perli\OneDrive\Desktop\לימודים\אמלט\lecture-notes.md` (Latin America / populism lecture).
- [done] Live recording, audio/video upload, and in-browser tinyasr transcription.
- [inbox] User replaced the sample text with a real lecture transcript. Saved `sample_transcript.txt` still holds the original machine-learning demo (last write 12:45).

## Now

- [now] Review the first real output for study-trust: leftover transcription errors, missing course name, and whether the summary is accurate enough to learn from.

## Next

_(empty — drop the next work here)_

## Later / future integrations

Mentioned in the original product blueprint; not scheduled yet:

- [later] Export to PDF, Notion, or Google Docs.
- [later] Meet students where they already share notes (for example Telegram).
- [later] Mobile app integration.

## Inbox

Quality issues seen in the first real output (not yet confirmed as work):

- [inbox] Cleaned text still has garbled words: `מילתאי`, `המתועسات`, `כמ מעצמה`, `הקקרות`, `המוחלות`, `לזaro`.
- [inbox] Summary repeats a typo (`מכררות`) and a mixed-script name (`לזaro קרדנס`).
- [inbox] Download title is `הרצאה` because the course name was empty; lecture title appears only inside the summary.
- [inbox] Cleaned text mentions נאו-פופוליזם; the summary does not.
- [inbox] Evaluate an open-weights Hebrew model (DictaLM 3.0) as a replacement for Gemini on cleanup and summary.
- [inbox] Decide hosting: local model on each laptop vs one server you run. This machine has ~16 GB RAM and Intel Iris Xe, no NVIDIA GPU.
- [done] Pricing overview for deploy options: user key, hosted Gemini, free tier, hosted DictaLM GPU, local open model.

## Decisions

- First version tested transcript cleanup and summary quality. Live recording and tinyasr were added after that.
- User wants the sample text to be a real lecture, not the machine-learning demo.
- User wants to deploy to people; the current Gemini API-key prompt is a blocker.
- Go-to-market thinking lives in a separate chat; this backlog tracks product work unless you add GTM items here.

## Notes

- App: `app.py`, pipeline: `pipeline.py`, tests: `test_pipeline.py`.
- Models in the UI: `gemini-3.5-flash-lite` (default), `gemini-3.8-flash`.
- First real course folder: `C:\Users\perli\OneDrive\Desktop\לימודים\אמלט`.
- Sample file: `sample_transcript.txt`. Load button in the app reads that file.
- Pricing snapshot 30 Dec 2026: Flash-Lite $0.30 / $2.50 per 1M tokens; 3.8 Flash intro $0.75 / $3.75 until 31 Dec 2026, then $1.50 / $7.50.
