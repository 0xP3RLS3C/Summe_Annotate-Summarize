# Lecture notes — project backlog

This file is the source of truth for goals, to-dos, future integrations, and other project notes. Drop items in chat; they get filed here.

## How to use this chat

- Drop anything: a goal, a to-do, a future integration, a constraint, a question.
- Items are captured first, then prioritized. Building starts only when you ask to implement.
- Status values: `inbox`, `now`, `next`, `later`, `done`, `parked`.

## Product today

Local Streamlit page: the first screen lists projects. Open a project, rename it or delete it if needed, then tap Summe to record a lecture, upload audio, or paste a transcript. Lectures in the project list can be renamed. tinyasr transcribes in the browser. The raw transcript is saved in the browser as soon as it finishes, can be downloaded before Gemini, and is restored if the page reopens on the same browser. After the transcript exists, add course name and key terms, then clean and summarize. Lectures stay in that project on disk. Download a PDF summary, a clean text copy of the lecture, Markdown, or the raw transcript.

Core bet: after an editor pass that keeps the lecturer’s content, a student would trust the structured summary.

Still later: Notion, Google Docs, mobile app, NotebookLM after summary.

## Goals

- [now] Prove the core bet with real lecture transcripts.
- [inbox] Deploy to other people without asking each user for a Gemini API key.
- [done] First real Markdown output saved: `C:\Users\perli\OneDrive\Desktop\לימודים\אמלט\lecture-notes.md` (Latin America / populism lecture).
- [done] Live recording, audio/video upload, and in-browser tinyasr transcription.
- [done] Download the summary as a PDF, and download a clean text version of the lecture text.
- [done] Design: clean, minimal, modern main page. Every lecture action goes through the Summe avatar button. Implemented.
- [done] Design: one shared template for the whole Summe page, including text boxes. A spicier font is allowed. Implemented.
- [done] Design: make the Summe avatar more prolific and more unique. It does not have to be human. Implemented.
- [done] Replace the Summe wax-seal mark with a cute mixed alien-human-animal figure. The figure is the logo and remains the main button. Implemented.
- [done] On paste / תמלול, add a clear way back to the menu of הקליטו, העלו הקלטה, and הדביקו תמלול. Implemented.
- [done] Architecture model of the lecture-notes system. Lives in `architecture.md` and the Cursor canvas Lecture-notes architecture.
- [done] Breakpoint review. Findings: `breakpoints.md` and canvas Lecture-notes breakpoints. Tasks filed below.
- [done] Visible status bar for upload → decode → transcribe → clean → summarize. Recording stop and paste use the same bar.
- [done] Mini Notion inside the app for recorded lectures: project home, disk storage under `library/`, and lectures grouped by project.
- [done] Rescue the raw transcript as soon as recording or upload finishes. Saved in the browser, downloadable before Gemini, and restored if the page reopens on the same browser.
- [inbox] User replaced the sample text with a real lecture transcript. Saved `sample_transcript.txt` still holds the original machine-learning demo (last write 12:45).
- [done] Hide the live transcript while a lecture is running. The job keeps working in the background, and a quiet timer shows how long it has been running, such as `רצה כבר 1:05`. The timer stops when recording, transcription, cleanup, or summary finishes or fails.
- [done] Let the app keep working in the background. The user can return to the project home while transcription, cleanup, and summary continue. The running lecture stays marked with its stage, and the transcript or summary is saved to the project library.
- [done] Rename a project. The user asked in Hebrew to add an option to change project names. Inside an open project, שנו שם saves the new name in `library/<project-id>/project.json`. An empty name is rejected. The project id and lectures stay the same. The project list shows the new name.

## Now

- [now] Review the first real output for study-trust: leftover transcription errors, missing course name, and whether the summary is accurate enough to learn from.

## Next

- [later] Fix the running project. On http://localhost:8501 the page shows `BidiComponent Error: setCaption is not defined` from the Summe recorder component, and a banner says a lecture is already running in the project. Filed as future work; not started.
- [done] After transcription ends, the timer does not stop. The user reported: בסוף תמלול, הטיימר לא נגמר, למרות שהתמלול החל. The timer now stops when transcription ends and the lecture moves to course details, and it still runs during transcription and during cleanup/summary.

## Breakpoint tasks

Broken down from `breakpoints.md`. Not scheduled until you pick what to do first. Not implemented.

### Critical

- [inbox] BP-1 Host the app on a URL that opens on university WiFi. `summ-me.streamlit.app` is blocked. Do not try to bypass the campus rule.
- [inbox] BP-2 Commit and deploy the current Summe/PDF tree. Live `master` is still the old sidebar app.
- [inbox] BP-3 Stop fully decoding a ~90 min / ~980 MB lecture video in the browser. Prefer audio-only or chunked decode.
- [done] BP-4 Persist lectures outside Streamlit session state. Projects and their lectures are saved under `library/`.
- [done] BP-4a As soon as the transcript finishes, save it locally and offer a raw-transcript download before cleanup. Covers the student who closes the laptop after class.

### High

- [inbox] BP-5 Serve tinyasr wasm and models from the host, or confirm campus can reach the CDN fallbacks.
- [inbox] BP-6 Make Gemini cleanup/summary survive a missing key, quota error, timeout, or failed second call. Keep the transcript if summary fails.
- [inbox] BP-7 Confirm live host secrets: set `APP_PASSWORD` whenever a server Gemini key is set.
- [inbox] BP-8 Keep recording on HTTPS and show a clear mic-permission failure.
- [inbox] BP-9 Choose a host that does not sleep for 12 hours and can hold a class session.
- [inbox] BP-10 Speed transcription: skip or shorten the second full pass after live stop; consider more than one WASM thread.
- [inbox] BP-11 Track PDF fonts and `fpdf2`, and ship them with the next deploy.

### Medium

- [inbox] BP-12 Keep the recorder alive across Streamlit reruns so a remount does not kill the mic or model.
- [inbox] BP-13 Collect course name and key terms before transcription, or re-run tinyasr after terms are entered.
- [inbox] BP-14 Handle unsupported video codecs and older Safari/iOS with a clear error.
- [inbox] BP-15 Pin Python and Streamlit versions for deploy. Align README 3.12 with the 3.11 devcontainer.
- [inbox] BP-16 Decide whether app unlock and a local Gemini key should survive refresh.

### Low

- [inbox] BP-17 Update README for Summe, PDF, local tinyasr files, and `GOOGLE_API_KEY`. Remove or restore the unused sample and model picker.
- [inbox] BP-18 Keep one local Streamlit process on port 8501.

## Later / future integrations

Mentioned in the original product blueprint; not scheduled yet:

- [later] Export to Notion or Google Docs.
- [later] Meet students where they already share notes (for example Telegram).
- [later] Mobile app integration.
- [later] Integrate NotebookLM for later use after the summary is done.
- [later] Storage that can move with any future host. Today projects and lectures live on local disk under `library/`, and the raw-transcript rescue lives in the browser. A host with ephemeral disk, no disk, or many students would lose or mix that library. Plan: keep one storage contract (`library.py` already lists, saves, and loads projects and lectures), keep browser rescue as the last copy, and plug in disk, object storage, or a hosted database per host. Add a student boundary before sharing the app. Not implemented.

## Inbox

- [done] Rename lectures inside a project. The user reported they cannot change lecture names. Each lecture in the project list now has שנו שם. The new name is saved on the lecture and shown in the list. An empty name is rejected.
- [done] Delete projects. The user asked for the option to delete a project. Inside an open project, מחקו פרויקט asks for confirmation, then removes the project and its lectures. Delete is blocked while a lecture in that project is still running.
- [now] Delete lectures inside a project. The user asked to build delete for a single lecture, including after the lecture was summarized. Today a lecture can be renamed from the project list, and a whole project can be deleted, but a single lecture cannot be removed.
- [inbox] Add a lecture presentation as helper material for Gemini. The user asked in Hebrew for an option to attach a presentation so Gemini can thicken and maximize the summary. Today Gemini cleans and summarizes from the transcript, course name, and key terms only, and the summary instruction says not to add knowledge that was not in the cleaned text. Not implemented.
- [inbox] Have this agent run QA tests as an automation. Hourly. Cover unit tests and browser flows. Report only when something is wrong. Waiting on which repo branch to test, and where failure reports should go. Current local work is not fully committed, so a cloud run would not see it yet.

Quality issues seen in the first real output (not yet confirmed as work):

- [inbox] Cleaned text still has garbled words: `מילתאי`, `המתועسات`, `כמ מעצמה`, `הקקרות`, `המוחלות`, `לזaro`.
- [inbox] Summary repeats a typo (`מכררות`) and a mixed-script name (`לזaro קרדנס`).
- [inbox] Download title is `הרצאה` because the course name was empty; lecture title appears only inside the summary.
- [inbox] Cleaned text mentions נאו-פופוליזם; the summary does not.
- [inbox] Evaluate an open-weights Hebrew model (DictaLM 3.0) as a replacement for Gemini on cleanup and summary.
- [inbox] Reconsider hosting. University WiFi blocks `summ-me.streamlit.app`, and the user does not expect to get around that campus rule. Streamlit Community Cloud cannot use a custom domain. Cloudflare Workers is under consideration: `workers.dev` opens on campus, but Streamlit there needs the paid Workers plan, and the Python Worker path may not run the current Gemini client or recorder unchanged.
- [inbox] University WiFi blocks `summ-me.streamlit.app`. Cisco Umbrella treats that host as a security threat, so the browser shows a certificate error. Other Streamlit names, Hugging Face Spaces, Render, Railway, and PythonAnywhere currently open on the same network. A new hostname can still be flagged later.
- [inbox] Transcription feels slow. Likely causes: in-browser single-thread tinyasr; first-load 36 MB Hebrew model; full decode of long files; live recording does a second full-file pass after stop; then Gemini cleanup/summary. Course video on disk is ~90 min / ~980 MB.
- [done] Pricing overview for deploy options: user key, hosted Gemini, free tier, hosted DictaLM GPU, local open model.

## Decisions

- First version tested transcript cleanup and summary quality. Live recording and tinyasr were added after that.
- User wants the sample text to be a real lecture, not the machine-learning demo.
- User wants to deploy to people; the current Gemini API-key prompt is a blocker.
- User is on university WiFi and does not expect to bypass the block on `summ-me.streamlit.app`. Other hosting options should be considered before another deploy.
- Go-to-market thinking lives in a separate chat; this backlog tracks product work unless you add GTM items here.
- App design lives in a separate chat; living design notes are in `design.md`. This backlog tracks product work unless you add design items here.
- Main page design: clean, minimal, modern. Every lecture action goes through the Summe avatar button. Implemented.
- Next visual notes implemented: one shared style for every control including text boxes; a spicier local Hebrew font. Summe is a cute mixed alien-human-animal figure. Paste / תמלול can return to the menu. A third note was started and not finished.

## Notes

- Architecture model requested. Text and mermaid live in `architecture.md`. Visual model: Cursor canvas Lecture-notes architecture.
- Breakpoint review requested. Findings live in `breakpoints.md`. Visual copy: Cursor canvas Lecture-notes breakpoints. Tasks BP-1 through BP-18 are filed under Breakpoint tasks.
- App: `app.py`, pipeline: `pipeline.py`, tests: `test_pipeline.py`.
- Default model: `gemini-3.5-flash-lite`. Model choice is hidden from the main page.
- First real course folder: `C:\Users\perli\OneDrive\Desktop\לימודים\אמלט`.
- Sample file: `sample_transcript.txt`. The Summe main page does not load it.
- Design notes: `design.md`.
- Pricing snapshot 30 Dec 2026: Flash-Lite $0.30 / $2.50 per 1M tokens; 3.8 Flash intro $0.75 / $3.75 until 31 Dec 2026, then $1.50 / $7.50.
