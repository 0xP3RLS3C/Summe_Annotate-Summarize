# Lecture-notes architecture

This is the living architecture model of the lecture-notes system. It describes the working tree on disk as of 30 Dec 2026. A visual copy lives in the Cursor canvas **Lecture-notes architecture**.

`origin/master` still has the earlier sidebar page. The files in this workspace now run the Summe flow in `app.py` and `recorder.py`.

## Purpose

A student records a Hebrew lecture, uploads audio or video, or pastes a transcript. tinyasr transcribes in the browser. Gemini cleans the transcript, then writes a summary from the cleaned text only. The page offers a PDF summary, a plain-text cleaned lecture, and Markdown notes.

Later backlog items (Notion, Google Docs, Telegram, mobile, NotebookLM) are not built.

## Runtime boundaries

| Boundary | What runs there |
| --- | --- |
| Browser | Summe UI (`lecture_tinyasr_recorder`), microphone, file decode, 16 kHz PCM, `static/tinyasr/worker.js` |
| Streamlit server | `app.py` phases and session state, `pipeline.py`, `pdf_export.py`, optional secrets |
| Gemini | Two `google.genai` calls: cleanup, then summary |
| Public CDNs | Fallback tinyasr wasm and models if the host does not serve real static files |

Audio stays in the browser. Gemini receives text only.

```mermaid
flowchart LR
  subgraph browser [Browser]
    Summe[lecture_tinyasr_recorder]
    Mic[getUserMedia]
    File[decodeAudioData]
    Worker[worker.js WASM]
  end

  subgraph server [Streamlit server]
    App[app.py]
    Pipe[pipeline.py]
    Pdf[pdf_export.py]
  end

  subgraph gemini [Gemini]
    Clean[CLEAN_INSTRUCTION]
    Sum[SUMMARY_INSTRUCTION]
  end

  Mic --> Summe
  File --> Summe
  Summe --> Worker
  Worker -->|transcript text| App
  App -->|paste transcript| App
  App --> Pipe
  Pipe --> Clean
  Clean --> Sum
  Sum --> App
  App --> Pdf
```

## Components

| Name | File | Role |
| --- | --- | --- |
| `require_app_password`, `read_secret` | `app.py` | Optional `APP_PASSWORD`. Secrets, then environment. |
| Phase machine | `app.py` | `idle`, `menu`, `recording`, `paste`, `details`, `processing`, `summary` |
| `lecture_recorder` | `recorder.py` | Requires `static/tinyasr/worker.js`. Passes `terms` and `phase` into the component. |
| `lecture_tinyasr_recorder` | `recorder.py` | Summe avatar, record / upload / paste, live caption, tinyasr boot. |
| tinyasr worker | `static/tinyasr/worker.js` | Single-thread WASM. Messages: `init`, `model`, `start`, `audio`, `stop`, `file`. Beam size 1. |
| `run_pipeline`, `LectureResult` | `pipeline.py` | Cleanup call, then summary call. |
| `to_markdown` | `pipeline.py` | `# סיכום` then `# תמלול נקי`. Empty course becomes `הרצאה`. |
| `summary_pdf`, `to_plain_text`, `download_stem` | `pdf_export.py` | RTL PDF with Noto Sans Hebrew; plain text; download filename stem. |

`models/he.tzf` and `vendor/tinyasr-cli` sit on disk and are unused by this Streamlit path.

## Main lecture pipeline

1. Optional password gate.
2. Browser loads tinyasr: `tinyasr.wasm`, `silero_vad.onnx.gz`, `tinypar.tpar.gz`, `he.tzf.gz`. Local URL `/app/static/tinyasr/` first, then public fallbacks.
3. Idle Summe. Tap opens three actions: הקליטו, העלו הקלטה, הדביקו תמלול.
4. Live mic: AudioWorklet resamples to 16 kHz, 640-sample chunks. Worker streams partial words. After stop, the full PCM is transcribed again as a file pass.
5. Upload: `decodeAudioData`, then `OfflineAudioContext` to 16 kHz mono, then the same file pass.
6. Paste skips tinyasr. The student types into the Streamlit text area.
7. After a transcript exists, phase `details` asks for course name and key terms.
8. Phase `processing` calls `run_pipeline` with `DEFAULT_MODEL` (`gemini-3.5-flash-lite`).
9. Cleanup uses course, terms, and raw transcript (`CLEAN_INSTRUCTION`).
10. Summary uses course and cleaned text only (`SUMMARY_INSTRUCTION`). Both calls set `store=False` and `thinking_level` medium.
11. Phase `summary` shows the summary, optional cleaned text, and three downloads from `pdf_export.py` / `to_markdown`.

```mermaid
sequenceDiagram
  participant Student
  participant Browser
  participant Streamlit
  participant Gemini

  Student->>Browser: Record, upload, or paste
  Browser->>Browser: tinyasr on 16 kHz PCM
  Browser->>Streamlit: finished transcript
  Student->>Streamlit: Course and key terms
  Streamlit->>Gemini: Cleanup raw transcript
  Gemini-->>Streamlit: Cleaned text
  Streamlit->>Gemini: Summarize cleaned text
  Gemini-->>Streamlit: Summary Markdown
  Streamlit->>Student: PDF, clean txt, Markdown
```

## Session state

`app.py` keeps `phase`, `transcript`, `course`, `terms`, `cleaned`, `summary`, `result_md`, `handled_live`, `auto_error`, `local_api_key`, and `show_cleaned`.

The recorder component writes `transcript` and triggers `finished`. It also triggers `action`: `menu`, `idle`, `paste`, `recording`, `next`.

Key terms reach tinyasr through `lecture_recorder(terms=...)`. The details form is shown after transcription, so the first lecture usually transcribes with empty terms. `reset_lecture` keeps `course` and `terms` for the next lecture.

## Keys and hosting

- Server key: `GEMINI_API_KEY`, else `GOOGLE_API_KEY`, from `st.secrets` or the environment.
- If no server key is set, phases `menu`, `paste`, and `details` show a local Gemini key field.
- `APP_PASSWORD` gates the whole page when set.
- `.streamlit/config.toml` sets `enableStaticServing = true`.
- Microphone needs localhost or HTTPS.

## Dependencies

From `requirements.txt`: `streamlit`, `google-genai`, `fpdf2`, `uharfbuzz`.

## README mismatches

These compare the current `README.md` with the working-tree code.

1. README says the speech model loads from public tinyasr files and large files need not be stored on the host. `getAsset` in `recorder.py` tries `/app/static/tinyasr/` first and uses public URLs only as fallback. Local copies are present, including `he.tzf.gz` at about 36 MB.
2. README names `GEMINI_API_KEY` only. The code also accepts `GOOGLE_API_KEY`.
3. README deploy asks for Python 3.12. `.devcontainer/devcontainer.json` uses the Python 3.11 image.
4. README describes `APP_PASSWORD` under Deploy. `require_app_password` runs whenever that secret is set, including a local run.
5. The page always uses `DEFAULT_MODEL`. `STRONGER_MODEL` (`gemini-3.8-flash`) remains in `pipeline.py` and is unused by the UI.

`design.md` still lists the Summe page as unimplemented design, and still describes a sidebar for course and terms. The working-tree UI already follows the Summe flow. `backlog.md` still says Summe is not implemented, still lists both Gemini models in the UI, and still mentions a sample-transcript load button. `sample_transcript.txt` remains on disk with no load button on the current page.
