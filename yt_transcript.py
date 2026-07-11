#!/usr/bin/env python3
"""
yt_transcript — grab a YouTube transcript for free, from the command line.

Examples:
    python yt_transcript.py https://www.youtube.com/watch?v=dQw4w9WgXcQ
    python yt_transcript.py dQw4w9WgXcQ --timestamps
    python yt_transcript.py <url> --format srt --output subtitles.srt
    python yt_transcript.py <url> --lang es en          # prefer Spanish, fall back to English
    python yt_transcript.py <url> --list-langs          # what's available for this video
"""
import argparse
import re
import sys
from urllib.parse import urlparse, parse_qs

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import (
    TextFormatter,
    SRTFormatter,
    WebVTTFormatter,
    JSONFormatter,
)


def extract_video_id(url_or_id: str) -> str:
    """Pull the 11-character video ID out of any YouTube URL, or accept a bare ID."""
    s = url_or_id.strip()

    # Already a bare video ID?
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", s):
        return s

    parsed = urlparse(s if "://" in s else "https://" + s)
    host = (parsed.hostname or "").lower().replace("www.", "")

    if host == "youtu.be":
        candidate = parsed.path.lstrip("/").split("/")[0]
        if candidate:
            return candidate

    if host in ("youtube.com", "m.youtube.com", "music.youtube.com"):
        # /watch?v=ID
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return qs["v"][0]
        # /shorts/ID, /embed/ID, /live/ID, /v/ID
        m = re.match(r"^/(shorts|embed|live|v)/([A-Za-z0-9_-]{11})", parsed.path)
        if m:
            return m.group(2)

    # Last resort: any 11-char token that looks like an ID
    m = re.search(r"([A-Za-z0-9_-]{11})", s)
    if m:
        return m.group(1)

    raise ValueError(f"Could not find a YouTube video ID in: {url_or_id!r}")


def format_timestamp(seconds: float) -> str:
    """Seconds -> [HH:MM:SS] or [MM:SS]."""
    total = int(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"[{h:02d}:{m:02d}:{s:02d}]"
    return f"[{m:02d}:{s:02d}]"


def list_languages(video_id: str) -> str:
    api = YouTubeTranscriptApi()
    transcript_list = api.list(video_id)
    lines = ["Available transcripts:"]
    for t in transcript_list:
        kind = "auto-generated" if t.is_generated else "manual"
        translatable = " (translatable)" if t.is_translatable else ""
        lines.append(f"  {t.language_code:<8} {t.language} — {kind}{translatable}")
    return "\n".join(lines)


def render(fetched, fmt: str, timestamps: bool) -> str:
    if fmt == "txt":
        if timestamps:
            return "\n".join(
                f"{format_timestamp(snip.start)} {snip.text}" for snip in fetched
            )
        return TextFormatter().format_transcript(fetched)
    if fmt == "srt":
        return SRTFormatter().format_transcript(fetched)
    if fmt == "vtt":
        return WebVTTFormatter().format_transcript(fetched)
    if fmt == "json":
        return JSONFormatter().format_transcript(fetched, indent=2)
    raise ValueError(f"Unknown format: {fmt}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Download a YouTube transcript for free.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("video", help="YouTube URL or 11-character video ID")
    parser.add_argument(
        "--lang",
        "-l",
        nargs="+",
        default=["en"],
        metavar="CODE",
        help="preferred language code(s), most-preferred first (default: en)",
    )
    parser.add_argument(
        "--format",
        "-f",
        choices=["txt", "srt", "vtt", "json"],
        default="txt",
        help="output format (default: txt)",
    )
    parser.add_argument(
        "--timestamps",
        "-t",
        action="store_true",
        help="prefix each line with a timestamp (txt format only)",
    )
    parser.add_argument(
        "--output",
        "-o",
        metavar="FILE",
        help="write to FILE instead of stdout",
    )
    parser.add_argument(
        "--list-langs",
        action="store_true",
        help="list available transcript languages and exit",
    )
    args = parser.parse_args(argv)

    try:
        video_id = extract_video_id(args.video)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    api = YouTubeTranscriptApi()

    try:
        if args.list_langs:
            print(list_languages(video_id))
            return 0

        fetched = api.fetch(video_id, languages=args.lang)
        output = render(fetched, args.format, args.timestamps)

        if args.output:
            with open(args.output, "w", encoding="utf-8") as fh:
                fh.write(output + "\n")
            print(f"Saved {args.format} transcript -> {args.output}", file=sys.stderr)
        else:
            print(output)
        return 0

    except Exception as e:  # youtube_transcript_api raises rich, printable errors
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
