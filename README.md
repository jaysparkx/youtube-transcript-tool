# YouTube Transcript Tool

Grab transcripts from YouTube videos — free, local, no accounts, no subscriptions.
Two ways to use it: a paste-a-link web page, or a command line.

## Web app (easiest)

```bash
./web
```

Then open <http://127.0.0.1:5000> in your browser. Paste a link, pick a format,
hit **Get**. Copy or download the result. Press `Ctrl+C` in the terminal to stop.

## Command line

```bash
./transcript https://www.youtube.com/watch?v=VIDEO_ID
```

### Options

| Option | What it does |
|---|---|
| `--timestamps`, `-t` | Prefix each line with `[MM:SS]` |
| `--format {txt,srt,vtt,json}`, `-f` | Output format (default `txt`) |
| `--lang es en`, `-l` | Preferred language(s), best first (default `en`) |
| `--output FILE`, `-o` | Save to a file instead of printing |
| `--list-langs` | Show which languages the video has |

### Examples

```bash
./transcript dQw4w9WgXcQ                          # bare video ID works too
./transcript <url> -t                             # with timestamps
./transcript <url> -f srt -o subtitles.srt        # save as .srt subtitles
./transcript <url> -l es en                        # Spanish, fall back to English
./transcript <url> --list-langs                    # what languages exist?
```

Accepts any YouTube link shape: `watch?v=`, `youtu.be/`, `/shorts/`, `/embed/`,
`/live/`, or a plain 11-character video ID.

## How it works

Uses the [`youtube-transcript-api`](https://pypi.org/project/youtube-transcript-api/)
library to pull the captions YouTube already publishes for each video. Everything
runs on your machine — the only network request goes to YouTube for the captions.

## Notes

- Works on videos that have captions (manual or auto-generated). A handful of
  videos have captions disabled — those can't be fetched by anyone.
- Dependencies live in a self-contained `.venv/` folder; nothing was installed
  into your system Python.

## Requirements / reinstalling

Python 3 only. If you ever move the folder or need to rebuild the environment:

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install youtube-transcript-api flask
```
