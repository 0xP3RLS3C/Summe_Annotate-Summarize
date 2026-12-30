"""Live Hebrew lecture recorder backed by tinyasr in the browser."""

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
  <div class="row">
    <button id="rec" type="button" disabled>התחלת הקלטה</button>
    <label class="file">העלאת הקלטה
      <input id="file" type="file" accept="audio/*,video/*" disabled />
    </label>
  </div>
  <div id="status">טוען את tinyasr…</div>
  <div id="live" aria-live="polite"></div>
</div>
""",
    css="""
.wrap { font-family: var(--st-font, sans-serif); color: var(--st-text-color); }
.row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
button, .file {
  font: inherit; color: var(--st-text-color);
  background: var(--st-secondary-background-color);
  border: 1px solid color-mix(in srgb, var(--st-text-color) 18%, transparent);
  border-radius: 8px; padding: 8px 12px; cursor: pointer;
}
button.on { background: #b42318; border-color: #b42318; color: #fff; }
button:disabled, .file:has(input:disabled) { opacity: .55; cursor: default; }
.file input { display: none; }
#status { margin: 8px 0; opacity: .8; font-size: 0.92rem; }
#live {
  min-height: 120px; max-height: 240px; overflow: auto; white-space: pre-wrap;
  border: 1px solid color-mix(in srgb, var(--st-text-color) 14%, transparent);
  border-radius: 10px; padding: 10px 12px; text-align: right;
}
""",
    js=(
        "const WORKER_SOURCE = "
        + WORKER_SOURCE
        + r"""
const boots = new WeakMap()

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

  let state = boots.get(parentElement)
  if (!state) {
    state = {
      ready: false,
      recording: null,
      chunks: [],
      frozen: [],
      open: [],
      tail: [],
      worker: null,
      fileWait: null,
      stopWait: null,
    }
    boots.set(parentElement, state)
  }
  state.terms = (data && data.terms) || ""
  state.setStateValue = setStateValue
  state.setTriggerValue = setTriggerValue

  const recBtn = root.querySelector("#rec")
  const fileInput = root.querySelector("#file")
  const statusEl = root.querySelector("#status")
  const liveEl = root.querySelector("#live")

  const setStatus = (text) => { statusEl.textContent = text }
  const renderLive = () => {
    const parts = []
    const frozen = wordsToText(state.frozen)
    const open = wordsToText(state.open)
    const tail = wordsToText(state.tail)
    if (frozen) parts.push(frozen)
    if (open) parts.push(open)
    if (tail) parts.push(tail)
    liveEl.textContent = parts.join(" ")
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
    renderLive()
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
    if (current) closeMic(current)
    recBtn.textContent = "התחלת הקלטה"
    recBtn.classList.remove("on")
    setStatus("מסיים תמלול…")
    await new Promise((resolve) => {
      state.stopWait = resolve
      state.worker.postMessage({ type: "stop" })
    })
    const n = state.chunks.reduce((a, c) => a + c.length, 0)
    if (!n) {
      setStatus("לא נקלט שמע.")
      recBtn.disabled = false
      fileInput.disabled = false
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
    liveEl.textContent = text
    setStatus(text ? "התמלול מוכן. ממשיכים לניקוי ולסיכום." : "tinyasr לא זיהה דיבור בהקלטה.")
    recBtn.disabled = false
    fileInput.disabled = false
    if (text) {
      state.setStateValue("transcript", text)
      state.setTriggerValue("finished", text)
    }
  }

  async function startRecording() {
    state.chunks = []
    state.frozen = []
    state.open = []
    state.tail = []
    renderLive()
    recBtn.disabled = true
    fileInput.disabled = true
    setStatus("מבקש גישה למיקרופון…")
    const mic = await openMic((chunk) => {
      state.chunks.push(chunk.slice())
      state.worker.postMessage({ type: "audio", x: chunk }, [chunk.buffer])
    })
    state.worker.postMessage({ type: "start", file: "he.tzf", lang: "he", terms: state.terms })
    state.recording = mic
    recBtn.disabled = false
    recBtn.textContent = "עצירת הקלטה"
    recBtn.classList.add("on")
    setStatus("מקליט. התמלול מופיע תוך כדי. אל תשנו הגדרות עד העצירה.")
  }

  async function transcribeFile(file) {
    recBtn.disabled = true
    fileInput.disabled = true
    setStatus("מפענח את הקובץ…")
    const tmp = new AudioContext()
    const dec = await tmp.decodeAudioData(await file.arrayBuffer())
    tmp.close()
    const off = new OfflineAudioContext(1, Math.ceil(dec.duration * 16000), 16000)
    const src = off.createBufferSource()
    src.buffer = dec
    src.connect(off.destination)
    src.start()
    const pcm = (await off.startRendering()).getChannelData(0).slice()
    const words = await new Promise((resolve, reject) => {
      state.fileWait = { resolve, reject }
      state.worker.postMessage({ type: "file", file: "he.tzf", lang: "he", terms: state.terms, x: pcm }, [pcm.buffer])
    })
    const text = wordsToText(words)
    liveEl.textContent = text
    setStatus(text ? "התמלול מוכן. ממשיכים לניקוי ולסיכום." : "tinyasr לא זיהה דיבור בקובץ.")
    recBtn.disabled = false
    fileInput.disabled = false
    if (text) {
      state.setStateValue("transcript", text)
      state.setTriggerValue("finished", text)
    }
  }

  recBtn.onclick = () => {
    if (state.recording) finishRecording().catch((err) => setStatus("שגיאה: " + err.message))
    else startRecording().catch((err) => {
      setStatus("מיקרופון: " + err.message)
      recBtn.disabled = false
      fileInput.disabled = false
    })
  }
  fileInput.onchange = () => {
    const file = fileInput.files && fileInput.files[0]
    if (file) transcribeFile(file).catch((err) => {
      setStatus("קובץ: " + err.message)
      recBtn.disabled = false
      fileInput.disabled = false
    })
  }

  if (!state.worker) {
    const worker = new Worker(URL.createObjectURL(new Blob([WORKER_SOURCE], { type: "text/javascript" })))
    state.worker = worker
    worker.onmessage = (ev) => {
      const m = ev.data
      if (m.type === "ready") {
        worker.postMessage({ type: "model", file: "he.tzf", buf: state.modelBuf }, [state.modelBuf])
      } else if (m.type === "loaded") {
        state.ready = true
        recBtn.disabled = false
        fileInput.disabled = false
        setStatus("מוכן. הקליטו את ההרצאה, או העלו קובץ שמע.")
      } else if (m.type === "events") {
        onEvents(m.ev)
      } else if (m.type === "progress") {
        setStatus("מתמלל את ההקלטה… " + Math.round(100 * m.done) + "%")
      } else if (m.type === "stopped") {
        if (state.stopWait) { state.stopWait(); state.stopWait = null }
      } else if (m.type === "filedone") {
        if (state.fileWait) { state.fileWait.resolve(m.words || []); state.fileWait = null }
      } else if (m.type === "error") {
        setStatus("tinyasr: " + m.text)
        if (state.fileWait) { state.fileWait.reject(new Error(m.text)); state.fileWait = null }
        recBtn.disabled = false
        fileInput.disabled = false
      }
    }
    ;(async () => {
      try {
        setStatus("טוען את מודל העברית של tinyasr…")
        const [wasm, vad, para, model] = await Promise.all([
          getAsset("tinyasr.wasm", "https://dkaraush.github.io/tinyasr/web/tinyasr.wasm"),
          getAsset("silero_vad.onnx.gz", "https://huggingface.co/TelegramMessenger/TinyASR/resolve/main/models/silero_vad.onnx.gz").then(gunzip),
          getAsset("tinypar.tpar.gz", "https://huggingface.co/TelegramMessenger/TinyASR/resolve/main/models/tinypar.tpar.gz").then(gunzip),
          getAsset("he.tzf.gz", "https://dkaraush.github.io/tinyasr/models/he.tzf.gz").then(gunzip),
        ])
        state.modelBuf = model
        worker.postMessage({ type: "init", wasm, vad, para }, [wasm, vad, para])
      } catch (err) {
        setStatus("טעינת tinyasr נכשלה: " + err.message)
      }
    })()
  } else if (state.ready && !state.recording) {
    recBtn.disabled = false
    fileInput.disabled = false
  }

  return () => {
    if (state.recording) closeMic(state.recording)
    if (state.worker) state.worker.terminate()
    boots.delete(parentElement)
  }
}
"""
    ),
)


def assets_ready() -> bool:
    return all((ASSET_DIR / name).is_file() for name in REQUIRED_ASSETS)


def lecture_recorder(*, terms: str = "", key: str = "lecture_recorder"):
    if not assets_ready():
        missing = [name for name in REQUIRED_ASSETS if not (ASSET_DIR / name).is_file()]
        raise FileNotFoundError("חסרים קבצי tinyasr: " + ", ".join(missing))
    return _RECORDER(
        key=key,
        data={"terms": terms},
        on_transcript_change=lambda: None,
        on_finished_change=lambda: None,
    )
