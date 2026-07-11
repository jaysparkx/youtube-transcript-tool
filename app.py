#!/usr/bin/env python3
"""
Local web UI for the YouTube transcript tool.

Run:   python app.py     (then open http://127.0.0.1:5000)

Everything runs on your machine. No accounts, no payments, nothing leaves
your computer except the request to YouTube for the captions.
"""
from flask import Flask, request, jsonify, Response

from yt_transcript import extract_video_id, format_timestamp, render
from youtube_transcript_api import YouTubeTranscriptApi

app = Flask(__name__)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>YouTube Transcript</title>
<style>
  :root { color-scheme: light dark; }
  * { box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
    margin: 0; padding: 2rem 1rem; line-height: 1.5;
    background: #f6f7f9; color: #1a1a1a;
  }
  @media (prefers-color-scheme: dark) {
    body { background: #16181c; color: #e8e8e8; }
    input, select, textarea { background: #23262b !important; color: #e8e8e8 !important; border-color: #3a3f46 !important; }
    .card { background: #1e2126 !important; }
    .hint { color: #9aa0a8 !important; }
  }
  .wrap { max-width: 780px; margin: 0 auto; }
  h1 { font-size: 1.5rem; margin: 0 0 .25rem; }
  .hint { color: #666; font-size: .9rem; margin: 0 0 1.5rem; }
  .card { background: #fff; border-radius: 14px; padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,.08); margin-bottom: 1rem; }
  .row { display: flex; gap: .5rem; flex-wrap: wrap; }
  input[type=text] {
    flex: 1 1 320px; padding: .7rem .9rem; font-size: 1rem;
    border: 1px solid #d5d9df; border-radius: 10px; min-width: 0;
  }
  select { padding: .7rem .6rem; border: 1px solid #d5d9df; border-radius: 10px; font-size: .95rem; }
  button {
    padding: .7rem 1.3rem; font-size: 1rem; font-weight: 600; cursor: pointer;
    border: none; border-radius: 10px; background: #ff0033; color: #fff;
  }
  button:disabled { opacity: .5; cursor: default; }
  button.ghost { background: #e9ebee; color: #1a1a1a; }
  @media (prefers-color-scheme: dark) { button.ghost { background: #2c3037; color: #e8e8e8; } }
  .opts { display: flex; gap: 1rem; align-items: center; margin-top: .75rem; flex-wrap: wrap; font-size: .9rem; }
  label.chk { display: flex; align-items: center; gap: .35rem; cursor: pointer; }
  textarea {
    width: 100%; min-height: 340px; margin-top: .5rem; padding: 1rem;
    font-family: ui-monospace, "SF Mono", Menlo, monospace; font-size: .85rem;
    border: 1px solid #d5d9df; border-radius: 10px; resize: vertical; white-space: pre-wrap;
  }
  .bar { display: flex; justify-content: space-between; align-items: center; gap: .5rem; flex-wrap: wrap; }
  .status { font-size: .85rem; color: #666; min-height: 1.2em; }
  .status.err { color: #d00; }
  .actions { display: flex; gap: .5rem; }
</style>
</head>
<body>
<div class="wrap">
  <h1>YouTube Transcript</h1>
  <p class="hint">Paste a video link, hit Get. Runs entirely on your machine — free.</p>

  <div class="card">
    <div class="row">
      <input id="url" type="text" placeholder="https://www.youtube.com/watch?v=..." autofocus>
      <select id="fmt" title="Format">
        <option value="txt">Plain text</option>
        <option value="srt">SubRip (.srt)</option>
        <option value="vtt">WebVTT (.vtt)</option>
        <option value="json">JSON</option>
      </select>
      <button id="go">Get</button>
    </div>
    <div class="opts">
      <label class="chk"><input type="checkbox" id="ts"> Timestamps</label>
      <label class="chk">Language <input type="text" id="lang" value="en" style="width:5rem;padding:.35rem .5rem;border-radius:8px;border:1px solid #d5d9df;"></label>
    </div>
  </div>

  <div class="card">
    <div class="bar">
      <span id="status" class="status"></span>
      <span class="actions">
        <button class="ghost" id="copy">Copy</button>
        <button class="ghost" id="download">Download</button>
      </span>
    </div>
    <textarea id="out" placeholder="Transcript will appear here..." spellcheck="false"></textarea>
  </div>
</div>

<script>
const $ = id => document.getElementById(id);
const go = $('go'), url = $('url'), out = $('out'), status = $('status');

async function fetchTranscript() {
  const u = url.value.trim();
  if (!u) { setStatus('Paste a YouTube link first.', true); return; }
  go.disabled = true; setStatus('Fetching…'); out.value = '';
  try {
    const r = await fetch('/api/transcript', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ url: u, format: $('fmt').value, timestamps: $('ts').checked, lang: $('lang').value })
    });
    const data = await r.json();
    if (!r.ok) { setStatus(data.error || 'Something went wrong.', true); return; }
    out.value = data.transcript;
    setStatus(`Done — ${data.transcript.length.toLocaleString()} characters.`);
  } catch (e) {
    setStatus('Network error: ' + e.message, true);
  } finally { go.disabled = false; }
}
function setStatus(msg, err=false) { status.textContent = msg; status.className = 'status' + (err ? ' err' : ''); }

go.onclick = fetchTranscript;
url.addEventListener('keydown', e => { if (e.key === 'Enter') fetchTranscript(); });

$('copy').onclick = async () => {
  if (!out.value) return;
  await navigator.clipboard.writeText(out.value);
  setStatus('Copied to clipboard.');
};
$('download').onclick = () => {
  if (!out.value) return;
  const ext = { txt:'txt', srt:'srt', vtt:'vtt', json:'json' }[$('fmt').value];
  const blob = new Blob([out.value], {type: 'text/plain'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'transcript.' + ext;
  a.click();
  URL.revokeObjectURL(a.href);
};
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return Response(PAGE, mimetype="text/html")


@app.route("/api/transcript", methods=["POST"])
def api_transcript():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    fmt = data.get("format", "txt")
    timestamps = bool(data.get("timestamps", False))
    lang = (data.get("lang") or "en").strip() or "en"
    langs = [c.strip() for c in lang.replace(",", " ").split() if c.strip()]

    if fmt not in ("txt", "srt", "vtt", "json"):
        return jsonify(error=f"Unknown format: {fmt}"), 400

    try:
        video_id = extract_video_id(url)
    except ValueError as e:
        return jsonify(error=str(e)), 400

    try:
        api = YouTubeTranscriptApi()
        fetched = api.fetch(video_id, languages=langs or ["en"])
        transcript = render(fetched, fmt, timestamps)
        return jsonify(transcript=transcript, video_id=video_id)
    except Exception as e:
        return jsonify(error=str(e)), 502


if __name__ == "__main__":
    print("YouTube Transcript tool running at  http://127.0.0.1:5000")
    print("Press Ctrl+C to stop.")
    app.run(host="127.0.0.1", port=5000, debug=False)
