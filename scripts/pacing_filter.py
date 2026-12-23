#!/usr/bin/env python3
"""Build an FFmpeg command with hard cuts and periodic punch-in zooms."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def probe_duration_seconds(video_path: Path) -> float:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    data = json.loads(proc.stdout)
    duration = float(data["format"]["duration"])
    if duration <= 0:
        raise ValueError(f"Invalid video duration for {video_path}: {duration}")
    return duration


def build_filter_complex(duration: float, interval: float, zoom: float, width: int, height: int) -> str:
    segments: list[str] = []
    labels: list[str] = []
    start = 0.0
    idx = 0

    while start < duration - 0.05:
        end = min(duration, start + interval)
        zoom_filter = ""
        if idx % 2 == 1 and (end - start) >= 0.6:
            scaled_w = int(round(width * zoom))
            scaled_h = int(round(height * zoom))
            crop_x = (scaled_w - width) // 2
            crop_y = (scaled_h - height) // 2
            zoom_filter = f"scale={scaled_w}:{scaled_h},crop={width}:{height}:{crop_x}:{crop_y},"

        label = f"v{idx}"
        segments.append(
            f"[0:v]trim=start={start:.3f}:end={end:.3f},setpts=PTS-STARTPTS,"
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,{zoom_filter}setsar=1[{label}]"
        )
        labels.append(f"[{label}]")
        start = end
        idx += 1

    segments.append(f"{''.join(labels)}concat=n={len(labels)}:v=1:a=0[vout]")
    return ";".join(segments)


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply ~3s pacing cuts and zooms")
    parser.add_argument("input_video", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("paced.mp4"))
    parser.add_argument("--interval", type=float, default=3.0)
    parser.add_argument("--zoom", type=float, default=1.12)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()

    if args.width <= 0 or args.height <= 0 or args.interval <= 0:
        raise ValueError('width, height, and interval must be positive')
    duration = probe_duration_seconds(args.input_video)
    filter_complex = build_filter_complex(duration, args.interval, args.zoom, args.width, args.height)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(args.input_video),
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
        "-map",
        "0:a?",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-preset",
        "medium",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        str(args.output),
    ]
    if args.run:
        subprocess.run(cmd, check=True)
    else:
        print(subprocess.list2cmdline(cmd))


if __name__ == "__main__":
    main()
