#!/usr/bin/env python3
"""Convert WhisperX word timestamps into ASS subtitles."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

MAX_WORDS = 3
GAP_LEAD = 0.02
MAX_HOLD = 2.0


@dataclass(frozen=True)
class WordToken:
    text: str
    start: float
    end: float


def format_ass_time(seconds: float) -> str:
    value = max(0.0, seconds)
    hours = int(value // 3600)
    minutes = int((value % 3600) // 60)
    secs = value % 60
    return f"{hours}:{minutes:02d}:{secs:05.2f}"


def escape_ass_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").strip()


def load_words(path: Path) -> list[WordToken]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    raw: list[object] = []

    if isinstance(payload, dict):
        if isinstance(payload.get("word_segments"), list):
            raw = payload["word_segments"]
        elif isinstance(payload.get("segments"), list):
            for seg in payload["segments"]:
                if isinstance(seg, dict) and isinstance(seg.get("words"), list):
                    raw.extend(seg["words"])
    elif isinstance(payload, list):
        raw = payload

    tokens: list[WordToken] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        word = str(item.get("word", "")).strip()
        if not word or "start" not in item or "end" not in item:
            continue
        start = float(item["start"])
        end = float(item["end"])
        if end > start:
            tokens.append(WordToken(text=word, start=start, end=end))

    if not tokens:
        raise ValueError(f"No valid word tokens found in {path}")
    return tokens


def chunk_tokens(tokens: Iterable[WordToken], max_words: int) -> list[list[WordToken]]:
    groups: list[list[WordToken]] = []
    current: list[WordToken] = []
    for token in tokens:
        current.append(token)
        if len(current) >= max_words or token.text.endswith((".", "!", "?")):
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def build_ass(tokens: list[WordToken], max_words: int, gap_lead: float, max_hold: float) -> str:
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Default,Arial,74,&H00FFFFFF,&H0000FFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,80,80,280,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    groups = chunk_tokens(tokens, max_words)
    events: list[str] = []

    for idx, group in enumerate(groups):
        start = max(0.0, group[0].start - gap_lead)
        end = min(group[-1].end + gap_lead, start + max_hold)
        if idx + 1 < len(groups):
            next_start = max(0.0, groups[idx + 1][0].start - gap_lead)
            if next_start > start:
                end = min(end, next_start)
        end = max(start + 0.25, end)
        text = " ".join(escape_ass_text(tok.text) for tok in group)
        events.append(f"Dialogue: 0,{format_ass_time(start)},{format_ass_time(end)},Default,,0,0,0,,{text}")

    return header + "\n".join(events) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate ASS subtitles from WhisperX JSON")
    parser.add_argument("input_json", type=Path)
    parser.add_argument("-o", "--output", type=Path, default=Path("captions.ass"))
    parser.add_argument("--max-words", type=int, default=MAX_WORDS)
    parser.add_argument("--gap-lead", type=float, default=GAP_LEAD)
    parser.add_argument("--max-hold", type=float, default=MAX_HOLD)
    args = parser.parse_args()

    if args.max_hold <= 0 or args.gap_lead < 0:
        raise ValueError('max_hold must be > 0 and gap_lead must be >= 0')
    tokens = load_words(args.input_json)
    ass_text = build_ass(tokens, args.max_words, args.gap_lead, args.max_hold)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(ass_text, encoding="utf-8")
    print(f"Wrote {args.output} ({len(tokens)} words)")


if __name__ == "__main__":
    main()
