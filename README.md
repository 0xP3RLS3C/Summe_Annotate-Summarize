Lecture-notes architecture
Hebrew RTL Streamlit app. Summe is the lecture control. tinyasr transcribes in the browser. Gemini cleans, then summarizes. The working tree on disk is the Summe flow; origin/master still has the earlier sidebar page.
3
Runtime boundaries
7
UI phases in app.py
2
Gemini passes per lecture
16 kHz
PCM sent to tinyasr
What stays where
Audio never goes to Gemini. The browser turns mic or file audio into 16 kHz mono PCM and runs `static/tinyasr/worker.js`. Streamlit keeps the transcript, course, and terms in session state, then `pipeline.py` sends text to Gemini. PDF, plain text, and Markdown are built on the server after the summary returns.
Runtime boundaries
Browser
lecture_tinyasr_recorder
Summe avatar, record / upload / paste actions, live caption. Defined in recorder.py.
AudioWorklet + decodeAudioData
Mic chunks resampled to 16 kHz. Uploaded audio or video decoded, then OfflineAudioContext to 16 kHz mono.
worker.js
Single-thread WASM worker. Beam size 1. Live session, then a full-file pass after stop.
Streamlit server
app.py
Password gate, phase machine, local Gemini key field, downloads.
pipeline.py
run_pipeline: cleanup call, then summary call. Always DEFAULT_MODEL from the UI.
pdf_export.py
RTL PDF with Noto Sans Hebrew, plus to_plain_text and download_stem.
Gemini and CDNs
google.genai Client
interactions.create, store=False, thinking_level medium. Key from secrets, env, or local field.
Host static files
First fetch /app/static/tinyasr/ for wasm, VAD, paragraph model, he.tzf.gz.
Public fallbacks
dkaraush.github.io tinyasr and Hugging Face TelegramMessenger/TinyASR if host files are missing.
Main lecture pipeline
Flow
Phases
Assets
Live mic
getUserMedia
Audio / video file
decode + resample
Paste transcript
phase paste
tinyasr worker
worker.js WASM
session transcript
app.py state
Course + terms
phase details
Gemini cleanup
CLEAN_INSTRUCTION
Gemini summary
SUMMARY_INSTRUCTION
PDF / txt / md
pdf_export.py
Fill: browser capture and tinyasr
Server session, details, export
Gemini cleanup then summary
Source: app.py, recorder.py, pipeline.py, pdf_export.py, static/tinyasr/worker.js · working tree 30 Dec 2026
Components

| Name                                        | File                     | Responsibility                                                            |
| ------------------------------------------- | ------------------------ | ------------------------------------------------------------------------- |
| require_app_password / read_secret          | app.py                   | Optional APP_PASSWORD. Reads st.secrets, then environment.                |
| lecture_recorder                            | recorder.py              | Loads worker.js, mounts lecture_tinyasr_recorder, passes terms and phase. |
| run_pipeline / LectureResult                | pipeline.py              | Two Gemini calls. Returns cleaned and summary.                            |
| to_markdown                                 | pipeline.py              | Notes file: summary, then cleaned transcript.                             |
| summary_pdf / to_plain_text / download_stem | pdf_export.py            | Downloads after phase summary.                                            |
| tinyasr worker                              | static/tinyasr/worker.js | init, model, start, audio, stop, file.                                    |

Data that crosses a boundary
Browser to Streamlit
The component writes `transcript` and triggers `finished` with the Hebrew text. It also triggers `action` values `menu`, `idle`, `paste`, `recording`, and `next`. Streamlit never receives the PCM buffer.
Streamlit to Gemini
Cleanup input is course, key terms, and the raw transcript. Summary input is course plus cleaned text only. Tests in `test_pipeline.py` lock that split.
Secrets and keys
`APP_PASSWORD` gates the page when set. Comparison uses `hmac.compare_digest`.
Server key: `GEMINI_API_KEY`, else `GOOGLE_API_KEY`. If neither is set, phases menu, paste, and details show a local password field stored in `session_state.local_api_key`.
`.streamlit/config.toml` enables static serving so the browser can load `/app/static/tinyasr/`.
README and code

| Topic            | README                                                                  | Working-tree code                                                                                                                |
| ---------------- | ----------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Speech files     | Loaded from public tinyasr files; large files need not sit on the host. | getAsset tries /app/static/tinyasr/ first, then public URLs. Local copies exist, including 36 MB he.tzf.gz.                      |
| API key names    | GEMINI_API_KEY only.                                                    | Also accepts GOOGLE_API_KEY in app.py and pipeline.py.                                                                           |
| Python version   | Deploy with Python 3.12.                                                | .devcontainer/devcontainer.json uses the Python 3.11 image.                                                                      |
| Password locally | APP_PASSWORD described under Deploy.                                    | require_app_password runs on every launch when the secret is set, including localhost.                                           |
| Model choice     | Does not mention a model picker.                                        | UI always calls run_pipeline with DEFAULT_MODEL gemini-3.5-flash-lite. STRONGER_MODEL remains in pipeline.py unused by the page. |

Not built
Backlog later items: Notion or Google Docs, Telegram, mobile, NotebookLM after the summary. `design.md` still describes the Summe page as a design; the working-tree `app.py` and `recorder.py` already implement that flow. Sample file `sample_transcript.txt` is still on disk; the current page has no load-sample button.
