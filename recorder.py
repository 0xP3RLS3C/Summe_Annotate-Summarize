"""Summe avatar stage backed by tinyasr in the browser."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

ASSET_DIR = Path(__file__).with_name("static") / "tinyasr"
REQUIRED_ASSETS = ("worker.js",)
WORKER_SOURCE = json.dumps((ASSET_DIR / "worker.js").read_text(encoding="utf-8"))

_RECORDER = st.components.v2.component(
    "lecture_tinyasr_recorder",
    html="""
<div class="wrap" dir="rtl">
  <button id="avatar" class="avatar" type="button" aria-label="Summe">
    <svg viewBox="0 0 120 120" aria-hidden="true">
      <circle cx="60" cy="60" r="60" fill="#241f1c"/>
      <circle cx="60" cy="60" r="54.5" fill="#f4eadc"/>
      <circle cx="60" cy="60" r="54.5" fill="none" stroke="#c45c4a" stroke-width="1.6"/>
      <g class="figure" transform="translate(0 6)">
      <g class="antennae" fill="none" stroke="#2c2825" stroke-width="2.2" stroke-linecap="round">
        <path d="M49.5 36c-2.4-11.2-8.6-17.4-15.2-19.2"/>
        <path d="M70.5 36c2.4-11.2 8.6-17.4 15.2-19.2"/>
      </g>
      <circle class="antenna-tip" cx="33.4" cy="16.2" r="3.5" fill="#c45c4a"/>
      <circle class="antenna-tip" cx="86.6" cy="16.2" r="3.5" fill="#c45c4a"/>
      <path d="M37.5 52 L28.5 23.5 L53 43.5 Z" fill="#f7e6d4" stroke="#2c2825" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M39.2 48.2 L33.8 30.2 L49.4 42.6 Z" fill="#e7a090"/>
      <path d="M82.5 52 L91.5 23.5 L67 43.5 Z" fill="#f7e6d4" stroke="#2c2825" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M80.8 48.2 L86.2 30.2 L70.6 42.6 Z" fill="#e7a090"/>
      <ellipse cx="60" cy="69" rx="30.5" ry="27.5" fill="#f7e6d4" stroke="#2c2825" stroke-width="2.2"/>
      <ellipse class="eye" cx="48.2" cy="65" rx="8.4" ry="10.6" fill="#2c2825"/>
      <ellipse class="eye" cx="71.8" cy="65" rx="8.4" ry="10.6" fill="#2c2825"/>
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
  </button>
  <div class="name">Summe</div>
  <div id="hint" class="hint">לחצו כדי להתחיל</div>
  <div id="actions" class="actions" hidden>
    <button type="button" data-action="record">הקליטו</button>
    <button type="button" data-action="upload">העלו הקלטה</button>
    <button type="button" data-action="paste">הדביקו תמלול</button>
  </div>
  <input id="file" type="file" accept="audio/*,video/*" hidden />
  <div id="timer" class="timer" hidden></div>
  <div id="pipeline" class="pipeline" hidden>
    <div class="pipeline-track" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0">
      <div id="pipelineFill" class="pipeline-fill"></div>
    </div>
    <ol id="pipelineSteps" class="pipeline-steps"></ol>
    <div id="pipelineLabel" class="pipeline-label" aria-live="polite"></div>
  </div>
  <div id="status" class="status"></div>
  <button id="saveRaw" class="save-raw" type="button" hidden>הורדת תמלול</button>
</div>
""",
    css="""
.wrap {
  --summe-paper: #f6f1e8;
  --summe-ink: #2c2825;
  --summe-cream: #fffaf4;
  --summe-terracotta: #c45c4a;
  --summe-line: rgba(44, 40, 37, 0.14);
  font-family: "FrankRuehl", "Guttman Frank", "David", "Narkisim", "Gisha", "Segoe UI", "Arial Hebrew", serif;
  color: var(--summe-ink);
  display: flex; flex-direction: column; align-items: center;
  text-align: center; padding: 40px 8px 4px;
  min-height: 68vh; justify-content: center;
}
.wrap.compact { min-height: 0; justify-content: flex-start; padding-top: 32px; }
.wrap.hidden { display: none !important; min-height: 0; padding: 0; }
.avatar {
  width: 148px; height: 148px; padding: 0; border: 0; border-radius: 50%;
  background: transparent; cursor: pointer; overflow: hidden;
  box-shadow: 0 12px 32px rgba(36, 31, 28, 0.18);
}
.avatar svg { width: 100%; height: 100%; display: block; }
.avatar:disabled { cursor: default; opacity: .72; }
.avatar.listening {
  box-shadow: 0 0 0 10px rgba(196, 92, 74, 0.16);
  animation: pulse 1.6s ease-in-out infinite;
}
.avatar.listening .antennae {
  transform-origin: 60px 40px;
  animation: listen-ears 1.6s ease-in-out infinite;
}
.avatar.listening .eye {
  transform-box: fill-box;
  transform-origin: center;
  animation: listen-eyes 1.6s ease-in-out infinite;
}
@keyframes pulse {
  0%, 100% { box-shadow: 0 0 0 8px rgba(196, 92, 74, 0.12); }
  50% { box-shadow: 0 0 0 16px rgba(196, 92, 74, 0.22); }
}
@keyframes listen-ears {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-1.4px); }
}
@keyframes listen-eyes {
  0%, 100% { transform: scale(1); }
  50% { transform: scale(1.06); }
}
.name { margin-top: 16px; font-size: 1.55rem; letter-spacing: .04em; font-weight: 700; }
.hint { margin-top: 6px; opacity: .62; font-size: 1.02rem; min-height: 1.4em; }
.actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; margin-top: 18px; }
.actions[hidden] { display: none !important; }
.actions button {
  font: inherit; color: var(--summe-ink); background: var(--summe-cream);
  border: 1px solid var(--summe-line);
  border-radius: 999px; padding: 8px 16px; cursor: pointer;
}
.actions button:hover { border-color: var(--summe-terracotta); }
.actions button:disabled { opacity: .5; cursor: default; }
.timer {
  margin-top: 18px; max-width: 28rem; opacity: .58; font-size: .98rem;
  line-height: 1.5; min-height: 1.4em;
}
.timer[hidden] { display: none !important; }
.status { margin-top: 8px; opacity: .5; font-size: .86rem; min-height: 1.2em; }
.pipeline {
  width: min(28rem, 92vw); margin-top: 18px; text-align: right;
}
.pipeline[hidden] { display: none !important; }
.pipeline-track {
  height: 10px; border-radius: 999px; overflow: hidden;
  background: var(--summe-cream); border: 1px solid var(--summe-line);
}
.pipeline-fill {
  height: 100%; width: 0; background: var(--summe-terracotta);
  border-radius: 999px; transition: width .25s ease;
}
.pipeline-steps {
  display: flex; justify-content: space-between; gap: 6px;
  list-style: none; margin: 10px 0 0; padding: 0;
  font-size: .82rem; color: var(--summe-ink);
}
.pipeline-steps li { opacity: .42; flex: 1; text-align: center; }
.pipeline-steps li.done { opacity: .72; }
.pipeline-steps li.current { opacity: 1; font-weight: 700; color: var(--summe-terracotta); }
.pipeline-label {
  margin-top: 8px; font-size: .98rem; color: var(--summe-ink); text-align: center;
}
.save-raw {
  margin-top: 14px; font: inherit; color: var(--summe-ink); background: var(--summe-cream);
  border: 1px solid var(--summe-line); border-radius: 999px; padding: 8px 16px; cursor: pointer;
}
.save-raw[hidden] { display: none !important; }
.save-raw:hover { border-color: var(--summe-terracotta); }
""",
    js=(
        "const WORKER_SOURCE = "
        + WORKER_SOURCE
        + r"""
const STORAGE_PREFIX = "summe.rawTranscript"

function tinyasrRuntime() {
  if (!window.__summeTinyasr) {
    window.__summeTinyasr = {
      ready: false,
      recording: null,
      chunks: [],
      frozen: [],
      open: [],
      tail: [],
      worker: null,
      fileWait: null,
      stopWait: null,
      busy: false,
      menuOpen: false,
      modelBuf: null,
      booting: false,
      mounted: false,
      pendingFinished: "",
      pendingAction: "",
      pendingError: "",
      lastSavedReport: "",
      justFinished: false,
      jobClosed: false,
      source: "",
      pipeline: null,
      pipelineActive: false,
      pipelinePoll: null,
      startedAt: 0,
      jobRunning: false,
      timerId: null,
      setStateValue: null,
      setTriggerValue: null,
      ui: null,
    }
  }
  return window.__summeTinyasr
}

function emitState(key, value) {
  const runtime = tinyasrRuntime()
  if (runtime.mounted && runtime.setStateValue) runtime.setStateValue(key, value)
}

function emitTrigger(key, value) {
  const runtime = tinyasrRuntime()
  if (runtime.mounted && runtime.setTriggerValue) {
    runtime.setTriggerValue(key, value)
    return true
  }
  if (key === "finished") runtime.pendingFinished = value
  if (key === "action") runtime.pendingAction = value
  return false
}

function wordsToText(words) {
  let out = ""
  for (const w of words || []) {
    if (!w || w.text == null) continue
    if (w.text === "\n" || w.text === "\n\n") { out += w.text; continue }
    if (out && !w.join && !out.endsWith("\n")) out += " "
    out += w.text
  }
  return out.trim()
}

function formatElapsed(startedAt) {
  const total = Math.max(0, Math.floor((Date.now() - Number(startedAt || 0)) / 1000))
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const seconds = total % 60
  const pad = (n) => String(n).padStart(2, "0")
  const clock = hours ? hours + ":" + pad(minutes) + ":" + pad(seconds) : minutes + ":" + pad(seconds)
  return "רצה כבר " + clock
}

function ensureTimerLoop() {
  const runtime = tinyasrRuntime()
  if (runtime.timerId) return
  runtime.timerId = setInterval(() => {
    const ui = tinyasrRuntime().ui
    if (ui && ui.renderTimer) ui.renderTimer()
  }, 250)
}

function storageKey(projectId) {
  const id = String(projectId || "").trim()
  return id ? STORAGE_PREFIX + "." + id : STORAGE_PREFIX
}

function persistTranscript(text, course, projectId) {
  const clean = (text || "").trim()
  if (!clean) return null
  const payload = {
    text: clean,
    course: (course || "").trim(),
    savedAt: Date.now(),
  }
  try {
    localStorage.setItem(storageKey(projectId), JSON.stringify(payload))
  } catch (err) {}
  return payload
}

function loadPersisted(projectId) {
  try {
    const raw = localStorage.getItem(storageKey(projectId))
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (parsed && typeof parsed.text === "string" && parsed.text.trim()) {
      return {
        text: parsed.text.trim(),
        course: String(parsed.course || "").trim(),
      }
    }
  } catch (err) {}
  return null
}

function downloadPersisted(projectId) {
  const persisted = loadPersisted(projectId)
  if (!persisted) return
  const blob = new Blob([persisted.text], { type: "text/plain;charset=utf-8" })
  const url = URL.createObjectURL(blob)
  const link = document.createElement("a")
  link.href = url
  link.download = "lecture-transcript.txt"
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

async function gunzip(buf) {
  const b = new Uint8Array(buf, 0, Math.min(2, buf.byteLength))
  if (b[0] !== 0x1f || b[1] !== 0x8b) return buf
  return new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer()
}

async function get(url) {
  const r = await fetch(url)
  if (!r.ok) throw new Error(url + ": " + r.status)
  return r.arrayBuffer()
}

function isRealAsset(buf, name) {
  const b = new Uint8Array(buf, 0, Math.min(4, buf.byteLength))
  if (name.endsWith(".wasm")) return b.length === 4 && b[0] === 0 && b[1] === 0x61 && b[2] === 0x73 && b[3] === 0x6d
  if (name.endsWith(".gz")) return b.length >= 2 && b[0] === 0x1f && b[1] === 0x8b
  return buf.byteLength > 100
}

async function getAsset(name, remote) {
  try {
    const local = await get("/app/static/tinyasr/" + name)
    if (isRealAsset(local, name)) return local
  } catch (err) {}
  const remoteBuf = await get(remote)
  if (!isRealAsset(remoteBuf, name)) throw new Error("bad asset " + name)
  return remoteBuf
}

export default function (component) {
  const { data, parentElement, setStateValue, setTriggerValue } = component
  const root = parentElement.querySelector(".wrap")
  if (!root) return

  const state = tinyasrRuntime()
  state.mounted = true
  state.terms = (data && data.terms) || ""
  state.phase = (data && data.phase) || "idle"
  state.course = (data && data.course) || ""
  state.sessionTranscript = (data && data.transcript) || ""
  state.stage = (data && data.stage) || ""
  state.source = (data && data.source) || state.source || ""
  state.projectId = (data && data.projectId) || state.projectId || ""
  state.hidden = !!(data && data.hidden)
  state.jobRunning = !!(data && data.jobRunning)
  const incomingStarted = Number((data && data.startedAt) || 0)
  state.setStateValue = setStateValue
  state.setTriggerValue = setTriggerValue
  root.classList.toggle("hidden", state.hidden)

  const avatar = root.querySelector("#avatar")
  const hintEl = root.querySelector("#hint")
  const actionsEl = root.querySelector("#actions")
  const fileInput = root.querySelector("#file")
  const timerEl = root.querySelector("#timer")
  const statusEl = root.querySelector("#status")
  const pipelineEl = root.querySelector("#pipeline")
  const pipelineFill = root.querySelector("#pipelineFill")
  const pipelineTrack = root.querySelector(".pipeline-track")
  const pipelineSteps = root.querySelector("#pipelineSteps")
  const pipelineLabel = root.querySelector("#pipelineLabel")
  const saveRawBtn = root.querySelector("#saveRaw")
  const actionBtns = Array.from(root.querySelectorAll("[data-action]"))

  const PATH_STAGES = {
    upload: [
      { id: "upload", label: "העלאה" },
      { id: "decode", label: "פענוח" },
      { id: "transcribe", label: "תמלול" },
      { id: "clean", label: "ניקוי" },
      { id: "summarize", label: "סיכום" },
    ],
    record: [
      { id: "transcribe", label: "תמלול" },
      { id: "clean", label: "ניקוי" },
      { id: "summarize", label: "סיכום" },
    ],
    paste: [
      { id: "clean", label: "ניקוי" },
      { id: "summarize", label: "סיכום" },
    ],
  }
  const stagesFor = (path) => PATH_STAGES[path] || PATH_STAGES.upload
  const hidePipeline = () => {
    state.pipelineActive = false
    if (pipelineEl) pipelineEl.hidden = true
  }
  const showError = (text) => {
    hidePipeline()
    statusEl.textContent = text || ""
  }
  const renderPipeline = () => {
    if (!pipelineEl || !state.pipelineActive || !state.pipeline) {
      hidePipeline()
      return
    }
    const path = state.pipeline.path || "upload"
    const stages = stagesFor(path)
    const stageId = state.pipeline.stage
    const index = Math.max(0, stages.findIndex((item) => item.id === stageId))
    const inner = state.pipeline.inner
    const span = 1 / stages.length
    const filled = inner == null ? 0.42 : Math.max(0, Math.min(1, inner))
    const pct = Math.round(100 * Math.min(1, index * span + span * filled))
    pipelineEl.hidden = false
    pipelineFill.style.width = pct + "%"
    if (pipelineTrack) pipelineTrack.setAttribute("aria-valuenow", String(pct))
    pipelineSteps.innerHTML = stages.map((item, i) => {
      const cls = i < index ? "done" : i === index ? "current" : ""
      return "<li class=\"" + cls + "\">" + item.label + "</li>"
    }).join("")
    pipelineLabel.textContent = state.pipeline.label || ""
    statusEl.textContent = ""
  }
  const showPipeline = (path, stage, inner, label) => {
    state.source = path || state.source || "upload"
    state.pipeline = { path: state.source, stage, inner, label }
    state.pipelineActive = true
    renderPipeline()
  }
  const syncPipelineFromPhase = () => {
    if (state.phase === "processing" && (state.stage === "clean" || state.stage === "summarize")) {
      const path = state.source || "upload"
      const label = state.stage === "summarize" ? "מסכמת…" : "מנקה את התמלול…"
      showPipeline(path, state.stage, null, label)
      return
    }
    if (state.pipelineActive && state.busy) {
      renderPipeline()
      return
    }
    hidePipeline()
  }

  const reportSaved = (text) => {
    const clean = (text || "").trim()
    if (!clean || state.lastSavedReport === clean) return
    state.lastSavedReport = clean
    emitState("saved", clean)
  }
  const rememberTranscript = (text, course) => {
    const saved = persistTranscript(text, course, state.projectId)
    if (!saved) return
    reportSaved(saved.text)
    state.justFinished = true
  }
  const syncLocalDownload = () => {
    const persisted = loadPersisted(state.projectId)
    const handoff = state.phase === "recording" || !!state.justFinished
    const later = { details: 1, processing: 1, summary: 1, paste: 1 }
    saveRawBtn.hidden = !(persisted && persisted.text && handoff && !later[state.phase])
  }

  const setStatus = (text) => { statusEl.textContent = text || "" }
  const jobIsRunning = () => {
    if (state.recording || state.busy) return true
    const phase = state.phase
    if (phase === "details" || phase === "summary" || phase === "paste" || phase === "idle") return false
    if (state.jobRunning) return true
    return phase === "recording" || phase === "transcribing" || phase === "processing"
  }
  const renderTimer = () => {
    if (!timerEl) return
    const started = Number(state.startedAt || 0)
    if (!started || !jobIsRunning()) {
      timerEl.hidden = true
      timerEl.textContent = ""
      return
    }
    timerEl.hidden = false
    timerEl.textContent = formatElapsed(started)
  }
  const startJobClock = (startedAt) => {
    const incoming = Number(startedAt || 0)
    state.jobClosed = false
    if (incoming > 0) state.startedAt = incoming
    else if (!state.startedAt) state.startedAt = Date.now()
    ensureTimerLoop()
    renderTimer()
  }
  const stopJobClock = () => {
    state.startedAt = 0
    state.jobRunning = false
    state.jobClosed = true
    renderTimer()
  }
  const syncPipelinePoll = () => {
    const shouldPoll = state.phase === "processing" || (state.jobRunning && (state.phase === "menu" || state.phase === "idle"))
    if (shouldPoll) {
      if (!state.pipelinePoll) {
        state.pipelinePoll = setInterval(() => {
          emitTrigger("pipeline_tick", Date.now())
        }, 1000)
      }
      return
    }
    if (state.pipelinePoll) {
      clearInterval(state.pipelinePoll)
      state.pipelinePoll = null
    }
  }
  const syncJobClock = () => {
    const settled = { details: 1, summary: 1, paste: 1, idle: 1 }
    if (settled[state.phase] && !state.recording && !state.busy) {
      stopJobClock()
      return
    }
    if (!jobIsRunning()) {
      if (!state.recording && !state.busy) stopJobClock()
      else renderTimer()
      return
    }
    if (incomingStarted > 0) state.startedAt = incomingStarted
    else if (!state.startedAt) state.startedAt = Date.now()
    ensureTimerLoop()
    renderTimer()
  }

  const compactPhases = { paste: 1, details: 1, processing: 1, summary: 1, transcribing: 1 }
  const applyChrome = () => {
    const phase = state.phase
    const recording = !!state.recording
    const listening = recording || phase === "recording"
    root.classList.toggle("compact", !!compactPhases[phase])
    avatar.classList.toggle("listening", listening)
    avatar.disabled = !state.recording && (phase === "processing" || phase === "transcribing")
    const showMenu = (phase === "menu" || state.menuOpen) && !listening && !state.busy && phase !== "processing" && phase !== "transcribing"
    actionsEl.hidden = !showMenu
    actionBtns.forEach((btn) => {
      const action = btn.getAttribute("data-action")
      btn.disabled = state.busy || (action !== "paste" && !state.ready)
    })
    if (phase === "processing") {
      hintEl.textContent = state.stage === "summarize" ? "מסכמת" : "מנקה את התמלול"
    } else if (listening) {
      hintEl.textContent = "מקשיבה. לחצו כדי לעצור"
    } else if (state.busy || phase === "transcribing") {
      hintEl.textContent = "מתמללת. אפשר לחזור לתפריט"
    } else if (phase === "summary") {
      hintEl.textContent = "לחצו כדי להתחיל הרצאה חדשה"
    } else if (phase === "details") {
      hintEl.textContent = "שם הקורס ומושגי מפתח"
    } else if (phase === "paste") {
      hintEl.textContent = "הדביקו את התמלול"
    } else if (showMenu) {
      hintEl.textContent = "בחרו פעולה"
    } else {
      hintEl.textContent = "לחצו כדי להתחיל"
    }
    renderTimer()
  }

  const onEvents = (events) => {
    for (const e of events || []) {
      if (e.type === "commit") {
        state.frozen.push(...(e.words || []))
        state.open = []
        state.tail = []
      } else if (e.type === "replace") {
        state.frozen = [...(e.words || [])]
        state.open = []
        state.tail = []
      } else if (e.type === "partial") {
        state.open = e.open || []
        state.tail = e.tail || []
      }
    }
  }

  async function openMic(onChunk) {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
    })
    const ctx = new AudioContext()
    const proc = `class P extends AudioWorkletProcessor{constructor(){super();this.r=sampleRate/16000;this.t=0;this.p=0;this.q=0;this.o=[]}
process(i){const c=i[0][0];if(!c)return true;const r=this.r,n=c.length,x=new Float32Array(n);
for(let j=0;j<n;j++){const a=j>0?c[j-1]:this.p,b=c[j],d=j+1<n?c[j+1]:c[j];x[j]=r>=2?(a+b+d)/3:b}
let t=this.t;while(t<n-1){const k=Math.floor(t),f=t-k,a=k<0?this.q:x[k];this.o.push(a+(x[k+1]-a)*f);t+=r}
this.t=t-n;this.p=c[n-1];this.q=x[n-1];
if(this.o.length>=640){const o=Float32Array.from(this.o);this.o=[];this.port.postMessage(o,[o.buffer])}return true}}
registerProcessor("p",P)`
    await ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([proc], { type: "text/javascript" })))
    const src = ctx.createMediaStreamSource(stream)
    const node = new AudioWorkletNode(ctx, "p")
    node.port.onmessage = (ev) => onChunk(ev.data)
    src.connect(node)
    if (ctx.state === "suspended") await ctx.resume()
    return { stream, ctx }
  }

  function closeMic(m) {
    m.stream.getTracks().forEach((t) => t.stop())
    m.ctx.close()
  }

  async function finishRecording() {
    const current = state.recording
    state.recording = null
    state.busy = true
    state.menuOpen = false
    if (current) closeMic(current)
    applyChrome()
    startJobClock(state.startedAt)
    emitTrigger("action", "transcribing")
    showPipeline("record", "transcribe", 0, "מסיימת תמלול…")
    await new Promise((resolve) => {
      state.stopWait = resolve
      state.worker.postMessage({ type: "stop" })
    })
    const n = state.chunks.reduce((a, c) => a + c.length, 0)
    if (!n) {
      showError("לא נקלט שמע.")
      state.busy = false
      state.startedAt = 0
      state.jobRunning = false
      state.jobClosed = true
      stopJobClock()
      applyChrome()
      emitTrigger("action", "transcribe_error")
      return
    }
    const pcm = new Float32Array(n)
    let k = 0
    for (const c of state.chunks) { pcm.set(c, k); k += c.length }
    const words = await new Promise((resolve, reject) => {
      state.fileWait = { resolve, reject }
      state.worker.postMessage({ type: "file", file: "he.tzf", lang: "he", terms: state.terms, x: pcm }, [pcm.buffer])
    })
    const text = wordsToText(words)
    const ui = state.ui
    if (text) {
      if (ui) ui.hidePipeline()
    } else if (ui) {
      ui.showError("tinyasr לא זיהתה דיבור בהקלטה.")
    }
    state.busy = false
    state.startedAt = 0
    state.jobRunning = false
    state.jobClosed = true
    if (ui) ui.stopJobClock()
    if (ui) ui.applyChrome()
    if (text) {
      rememberTranscript(text, state.course)
      if (ui) ui.syncLocalDownload()
      emitState("transcript", text)
      emitTrigger("finished", text)
    } else {
      emitTrigger("action", "transcribe_error")
    }
  }

  async function startRecording() {
    state.chunks = []
    state.frozen = []
    state.open = []
    state.tail = []
    state.menuOpen = false
    startJobClock()
    applyChrome()
    setStatus("מבקשת גישה למיקרופון…")
    const mic = await openMic((chunk) => {
      state.chunks.push(chunk.slice())
      state.worker.postMessage({ type: "audio", x: chunk }, [chunk.buffer])
    })
    state.worker.postMessage({ type: "start", file: "he.tzf", lang: "he", terms: state.terms })
    state.recording = mic
    setStatus("")
    applyChrome()
    emitTrigger("action", "recording")
  }

  async function transcribeFile(file) {
    state.busy = true
    state.menuOpen = false
    startJobClock()
    applyChrome()
    emitTrigger("action", "transcribing")
    showPipeline("upload", "upload", 1, "הקובץ נבחר")
    const raw = await file.arrayBuffer()
    showPipeline("upload", "decode", null, "מפענחת את הקובץ…")
    const tmp = new AudioContext()
    const dec = await tmp.decodeAudioData(raw)
    tmp.close()
    const off = new OfflineAudioContext(1, Math.ceil(dec.duration * 16000), 16000)
    const src = off.createBufferSource()
    src.buffer = dec
    src.connect(off.destination)
    src.start()
    const pcm = (await off.startRendering()).getChannelData(0).slice()
    showPipeline("upload", "transcribe", 0, "מתמללת… 0%")
    const words = await new Promise((resolve, reject) => {
      state.fileWait = { resolve, reject }
      state.worker.postMessage({ type: "file", file: "he.tzf", lang: "he", terms: state.terms, x: pcm }, [pcm.buffer])
    })
    const text = wordsToText(words)
    const ui = state.ui
    if (text) {
      if (ui) ui.hidePipeline()
    } else if (ui) {
      ui.showError("tinyasr לא זיהתה דיבור בקובץ.")
    }
    state.busy = false
    state.startedAt = 0
    state.jobRunning = false
    state.jobClosed = true
    if (ui) ui.stopJobClock()
    if (ui) ui.applyChrome()
    if (text) {
      rememberTranscript(text, state.course)
      if (ui) ui.syncLocalDownload()
      emitState("transcript", text)
      emitTrigger("finished", text)
    } else {
      emitTrigger("action", "transcribe_error")
    }
  }

  avatar.onclick = () => {
    if (state.recording) {
      finishRecording().catch((err) => {
        state.busy = false
        state.startedAt = 0
        state.jobRunning = false
        stopJobClock()
        showError("שגיאה: " + err.message)
        applyChrome()
      })
      return
    }
    if (state.busy || state.phase === "processing" || state.phase === "transcribing") return
    if (state.phase === "summary") {
      state.menuOpen = true
      emitTrigger("action", "next")
      applyChrome()
      return
    }
    if (state.phase === "paste" || state.phase === "details") {
      state.menuOpen = true
      emitTrigger("action", "menu")
      applyChrome()
      return
    }
    if (state.phase === "menu" || state.menuOpen) {
      state.menuOpen = false
      emitTrigger("action", "idle")
      applyChrome()
      return
    }
    state.menuOpen = true
    emitTrigger("action", "menu")
    applyChrome()
  }

  actionBtns.forEach((btn) => {
    btn.onclick = () => {
      if (state.busy || state.recording) return
      const action = btn.getAttribute("data-action")
      if (action !== "paste" && !state.ready) return
      if (action === "record") {
        startRecording().catch((err) => {
          showError("מיקרופון: " + err.message)
          state.recording = null
          state.startedAt = 0
          state.jobRunning = false
          stopJobClock()
          applyChrome()
        })
      } else if (action === "upload") {
        fileInput.click()
      } else if (action === "paste") {
        state.menuOpen = false
        emitTrigger("action", "paste")
        applyChrome()
      }
    }
  })

  fileInput.onchange = () => {
    const file = fileInput.files && fileInput.files[0]
    fileInput.value = ""
    if (file) transcribeFile(file).catch((err) => {
      state.busy = false
      state.startedAt = 0
      state.jobRunning = false
      stopJobClock()
      showError("קובץ: " + err.message)
      applyChrome()
    })
  }

  saveRawBtn.onclick = () => { downloadPersisted(state.projectId) }

  const bindWorker = (worker) => {
    worker.onmessage = (ev) => {
      const m = ev.data
      const ui = state.ui
      if (m.type === "ready") {
        worker.postMessage({ type: "model", file: "he.tzf", buf: state.modelBuf }, [state.modelBuf])
      } else if (m.type === "loaded") {
        state.ready = true
        if (ui && !state.busy) ui.setStatus("")
        if (ui) ui.applyChrome()
      } else if (m.type === "events") {
        if (ui) ui.onEvents(m.ev)
      } else if (m.type === "progress") {
        if (!state.busy) return
        const pct = Math.round(100 * m.done)
        const path = state.source === "record" ? "record" : "upload"
        if (ui) ui.showPipeline(path, "transcribe", m.done, "מתמללת… " + pct + "%")
      } else if (m.type === "stopped") {
        if (state.stopWait) { state.stopWait(); state.stopWait = null }
      } else if (m.type === "filedone") {
        if (state.fileWait) { state.fileWait.resolve(m.words || []); state.fileWait = null }
      } else if (m.type === "error") {
        state.pendingError = "tinyasr: " + m.text
        if (ui) ui.showError(state.pendingError)
        if (state.fileWait) { state.fileWait.reject(new Error(m.text)); state.fileWait = null }
        state.busy = false
        state.startedAt = 0
        state.jobRunning = false
        state.jobClosed = true
        if (ui) ui.stopJobClock()
        if (ui) ui.applyChrome()
        emitTrigger("action", "transcribe_error")
      }
    }
  }

  state.ui = { setStatus, applyChrome, onEvents, showPipeline, hidePipeline, showError, syncLocalDownload, renderTimer, startJobClock, stopJobClock }

  if (!state.worker) {
    const worker = new Worker(URL.createObjectURL(new Blob([WORKER_SOURCE], { type: "text/javascript" })))
    state.worker = worker
    bindWorker(worker)
    if (!state.booting) {
      state.booting = true
      ;(async () => {
        try {
          setStatus("טוענת את מודל העברית של tinyasr…")
          const [wasm, vad, para, model] = await Promise.all([
            getAsset("tinyasr.wasm", "https://dkaraush.github.io/tinyasr/web/tinyasr.wasm"),
            getAsset("silero_vad.onnx.gz", "https://huggingface.co/TelegramMessenger/TinyASR/resolve/main/models/silero_vad.onnx.gz").then(gunzip),
            getAsset("tinypar.tpar.gz", "https://huggingface.co/TelegramMessenger/TinyASR/resolve/main/models/tinypar.tpar.gz").then(gunzip),
            getAsset("he.tzf.gz", "https://dkaraush.github.io/tinyasr/models/he.tzf.gz").then(gunzip),
          ])
          state.modelBuf = model
          worker.postMessage({ type: "init", wasm, vad, para }, [wasm, vad, para])
        } catch (err) {
          state.booting = false
          showError("טעינת tinyasr נכשלה: " + err.message)
        }
      })()
    }
  } else {
    bindWorker(state.worker)
    if (state.ready && !state.busy) setStatus("")
  }

  if (state.phase === "menu") state.menuOpen = true
  if (state.phase === "idle" || state.phase === "paste" || state.phase === "details" || state.phase === "processing" || state.phase === "summary" || state.phase === "transcribing") {
    if (!state.recording && !state.busy) state.menuOpen = false
  }
  if (state.recording) state.menuOpen = false
  if (state.sessionTranscript) {
    const incoming = state.sessionTranscript.trim()
    const persisted = loadPersisted(state.projectId)
    const localNewer = !!(state.justFinished && persisted && persisted.text && persisted.text !== incoming)
    if (!localNewer) {
      persistTranscript(incoming, state.course, state.projectId)
      reportSaved(incoming)
    } else {
      reportSaved(persisted.text)
    }
    if (
      (state.phase === "details" || state.phase === "processing" || state.phase === "summary")
      && (!persisted || persisted.text === incoming || !localNewer)
    ) {
      state.justFinished = false
    }
  } else {
    const persisted = loadPersisted(state.projectId)
    if (persisted) reportSaved(persisted.text)
  }
  applyChrome()
  syncPipelineFromPhase()
  syncLocalDownload()
  syncJobClock()
  syncPipelinePoll()
  if (state.busy && !state.pipelineActive) {
    const path = state.source === "record" ? "record" : "upload"
    showPipeline(path, "transcribe", null, "מתמללת…")
  }
  if (state.pendingError) {
    showError(state.pendingError)
    state.pendingError = ""
  }
  if (state.pendingAction) {
    const action = state.pendingAction
    state.pendingAction = ""
    emitTrigger("action", action)
  } else if (state.busy && !state.jobClosed && state.phase !== "transcribing" && state.phase !== "recording") {
    emitTrigger("action", "transcribing")
  }
  if (state.pendingFinished) {
    const text = state.pendingFinished
    state.pendingFinished = ""
    emitState("transcript", text)
    emitTrigger("finished", text)
  }

  return () => {
    state.mounted = false
    state.ui = null
    state.setStateValue = null
    state.setTriggerValue = null
    if (state.pipelinePoll) {
      clearInterval(state.pipelinePoll)
      state.pipelinePoll = null
    }
  }
}
"""
    ),
)


def assets_ready() -> bool:
    return all((ASSET_DIR / name).is_file() for name in REQUIRED_ASSETS)


def lecture_recorder(
    *,
    terms: str = "",
    phase: str = "idle",
    transcript: str = "",
    course: str = "",
    stage: str = "",
    source: str = "",
    project_id: str = "",
    hidden: bool = False,
    started_at: int = 0,
    job_running: bool = False,
    key: str = "lecture_recorder",
):
    if not assets_ready():
        missing = [name for name in REQUIRED_ASSETS if not (ASSET_DIR / name).is_file()]
        raise FileNotFoundError("חסרים קבצי tinyasr: " + ", ".join(missing))
    return _RECORDER(
        key=key,
        data={
            "terms": terms,
            "phase": phase,
            "transcript": transcript,
            "course": course,
            "stage": stage,
            "source": source,
            "projectId": project_id,
            "hidden": hidden,
            "startedAt": int(started_at or 0),
            "jobRunning": bool(job_running),
        },
        on_transcript_change=lambda: None,
        on_finished_change=lambda: None,
        on_action_change=lambda: None,
        on_saved_change=lambda: None,
        on_pipeline_tick_change=lambda: None,
    )
