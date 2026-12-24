#!/usr/bin/env python3
"""Unified CLI orchestrator for video-pipeline."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(cmd: list[str]) -> int:
    print(f"> {' '.join(cmd)}")
    return subprocess.call(cmd)


def main() -> int:
    parser = argparse.ArgumentParser(description="Unified video-pipeline CLI")
    sub = parser.add_subparsers(dest="stage", required=True)

    p_ingest = sub.add_parser("ingest", help="Sort and deduplicate incoming media")
    p_ingest.add_argument("args", nargs=argparse.REMAINDER)

    p_cap = sub.add_parser("captions", help="Convert WhisperX JSON to .ass subtitles")
    p_cap.add_argument("args", nargs=argparse.REMAINDER)

    p_pace = sub.add_parser("pace", help="Apply FFmpeg cuts and zooms")
    p_pace.add_argument("args", nargs=argparse.REMAINDER)

    p_analyze = sub.add_parser("analyze", help="Reverse-engineer a clip via rea-video")
    p_analyze.add_argument("video", help="Path to video file")

    args = parser.parse_args()

    if args.stage == "ingest":
        return run([sys.executable, str(ROOT / "marketing" / "file-inbox.py"), *args.args])
    if args.stage == "captions":
        return run([sys.executable, str(ROOT / "scripts" / "captions.py"), *args.args])
    if args.stage == "pace":
        return run([sys.executable, str(ROOT / "scripts" / "pacing_filter.py"), *args.args])
    if args.stage == "analyze":
        return run(["rea-video", args.video])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
