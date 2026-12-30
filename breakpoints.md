# Lecture-notes breakpoints

Reliability review of the working tree and the live host, 30 Dec 2026 (Asia/Jerusalem). This is a review, not a fix list. Product code was not changed.

Visual copy: Cursor canvas **Lecture-notes breakpoints**.

## Scope

Read: `app.py`, `pipeline.py`, `recorder.py`, `pdf_export.py`, `static/tinyasr/worker.js`, `README.md`, `architecture.md`, `backlog.md`, `design.md`, `requirements.txt`, `.streamlit/config.toml`, `.streamlit/secrets.toml.example`, `.gitignore`, `.devcontainer/devcontainer.json`.

`.streamlit/secrets.toml` is absent locally. Secret values were not read.

Live host checked: `https://summ-me.streamlit.app`. GitHub repo: `0xP3RLS3C/lecture-notes` (public, default branch `master`).

## Ranked breakpoints

| # | Severity | Breakpoint | Where it lives | What breaks | Who is hit |
| --- | --- | --- | --- | --- | --- |
| 1 | Critical | Campus WiFi blocks the live host | `summ-me.streamlit.app` · Cisco Umbrella | TLS fails (`SEC_E_UNTRUSTED_ROOT`). DNS on this machine resolves the host to `146.112.61.110`. | Students on university WiFi |
| 2 | Critical | Live deploy is `origin/master`, not this tree | GitHub `master` · local Summe/PDF work uncommitted | Hosted page is the old sidebar recorder. Summe, PDF, and fonts are not live. | Anyone opening the shared URL |
| 3 | Critical | Large lecture files can exhaust the browser | `recorder.py` `transcribeFile` · `decodeAudioData` · `OfflineAudioContext` | A ~90 min / ~980 MB course video is fully buffered, decoded, then copied to 16 kHz PCM. | Students uploading real course video |
| 4 | Critical | Lecture state lives only in the Streamlit session | `app.py` `session_state` · no lecture storage | Refresh, sleep, reboot, or a dropped websocket loses transcript, summary, and downloads. | Every student after a real lecture |
| 5 | High | Hosted tinyasr depends on public CDNs | `.gitignore` wasm/gz · `recorder.py` `getAsset` | Repo has `worker.js` only. Missing `/app/static` files return the Streamlit HTML shell, then the browser fetches GitHub Pages and Hugging Face. | Hosted users; campus users if those CDNs are also filtered |
| 6 | High | Gemini key, quota, and two blocking calls | `pipeline.py` `run_pipeline` · `app.py` processing · `gemini-3.5-flash-lite` | Missing key, quota, timeout, empty output, or a failed second call stops cleanup/summary. `thinking_level` is medium on both calls. Output cap is 65,536 tokens. | Students after transcription; the key owner on cost |
| 7 | High | Public host password and key gate | `app.py` `require_app_password` · README `APP_PASSWORD` | Cloud fetch of the live page showed the old UI with no password prompt. If the server key is set and `APP_PASSWORD` is empty, the public link can spend the key. Unlock is session-only. | Key owner; shared users |
| 8 | High | Mic needs a secure context and permission | `recorder.py` `openMic` · `getUserMedia` · AudioWorklet | HTTP LAN hosts, denied permission, or a suspended AudioContext stop live recording. Upload and paste still work. | Students recording in class |
| 9 | High | Community Cloud sleep, RAM, and US hosting | Streamlit Community Cloud · sleep after 12h idle · ~690 MB–2.7 GB RAM | First visitor must wake the app. Memory pressure shows Oh no. Hosting region is the United States. | Shared users before class; concurrent sessions |
| 10 | High | Single-thread tinyasr plus a second full pass | `static/tinyasr/worker.js` `BEAM=1` · `recorder.py` `finishRecording` | First load pulls ~36 MB `he.tzf.gz`. Live stop re-transcribes the whole PCM. A 90 min lecture can miss the window after class. | Students waiting for notes |
| 11 | High | PDF fonts and export are not on master | `pdf_export.py` · `fonts/NotoSansHebrew-*.ttf` untracked · master `requirements.txt` omits `fpdf2` | Current tree raises if fonts are missing. A deploy of master has no PDF path. A deploy of this tree without fonts fails PDF. | Students downloading a summary PDF |
| 12 | Medium | Recorder cleanup can kill an in-progress lecture | `recorder.py` component `return()` terminates the worker and closes the mic | If Streamlit remounts `lecture_tinyasr_recorder`, recording and the loaded model are torn down. | Students mid-recording |
| 13 | Medium | First transcription usually has empty key terms | `app.py` details after transcript · `lecture_recorder(terms=...)` | tinyasr runs before the course/terms form, so the first pass cannot use those terms. | Hebrew lectures with English course terms |
| 14 | Medium | Browser codec and API support | `decodeAudioData` · `DecompressionStream` · AudioWorklet | Some video containers fail decode. Older Safari/iOS may lack gzip streams or worklets. | Phone users; unusual lecture files |
| 15 | Medium | Unpinned Python deps and version mismatch | `requirements.txt` `streamlit>=1.69` · README Python 3.12 · `.devcontainer` Python 3.11 | Community Cloud can install a newer Streamlit. `components.v2` is required. Dev Container is 3.11. | Next deploy |
| 16 | Medium | Password and local Gemini key die with the session | `app.py` `app_unlocked` · `local_api_key` | Refresh asks for the app password again. Local runs without `secrets.toml` need the key re-entered. | Local user; gated shared users |
| 17 | Low | README, sample file, and unused model picker | `README.md` · `sample_transcript.txt` · `pipeline.py` `STRONGER_MODEL` | Docs still describe public-only model load and omit Summe/PDF. Sample ML transcript is unused. `gemini-3.8-flash` is unused by the current page. | Whoever deploys from README |
| 18 | Low | Two Streamlit processes bound toward port 8501 | Local `python -m streamlit run app.py` from `.venv` and from Python312 | Local health is ok, but two servers on one port can serve the wrong tree or fail a restart. | Local operator |

## What is live versus what this folder runs

- **Live:** `summ-me.streamlit.app` serves `origin/master`: sidebar settings, sample transcript button, Markdown download only. Created by 0xp3rls3c.
- **Disk:** branch `cursor/architecture-model-3c87` with uncommitted Summe flow, `pdf_export.py`, and `fonts/`. Local Streamlit on port 8501 reports health ok.
- **CDN fallbacks:** HEAD 200 with `Access-Control-Allow-Origin: *` for `tinyasr.wasm`, `he.tzf.gz`, `silero_vad.onnx.gz`, and `tinypar.tpar.gz`. Local `/app/static/tinyasr/` serves the real wasm and Hebrew model. Hosted `/app/static/tinyasr/tinyasr.wasm` returned the Streamlit HTML shell, which matches gitignored binaries.

## Lecture path

1. Open the app — campus TLS block; 12-hour sleep; stale master UI.
2. Load speech model — HTML shell from missing static files; CDN filter; 36 MB first load.
3. Record — mic permission; HTTP; remount cleanup.
4. Upload — 980 MB video; codec; tab memory.
5. Transcribe — single-thread `BEAM=1`; second full pass after live stop.
6. Clean and summarize — key, quota, thinking tokens, 65k output cap, lost session.
7. Download — untracked fonts; master has no PDF.

Audio stays in the browser. Gemini sees text only.

## Uncertainty

- **Host secrets.** Whether `GEMINI_API_KEY` or `APP_PASSWORD` are set on Community Cloud was not readable. The live HTML fetch showed no password field.
- **CDN reachability on campus.** Only `summ-me.streamlit.app` was proven blocked from this machine. GitHub Pages and Hugging Face were reachable from the review environment, not retested on university WiFi.
- **Component remounts.** `recorder.py` tears down the worker on cleanup. Whether Streamlit 1.69 remounts the v2 component on a normal rerun was not exercised in the browser during this review.
- **Laptop memory ceiling.** The 980 MB / 90 min course file is from the backlog. This review did not decode that file.
