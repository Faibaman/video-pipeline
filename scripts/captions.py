#!/usr/bin/env python3
from __future__ import annotations
import argparse, json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

MAX_WORDS, GAP_LEAD, MAX_HOLD = 3, 0.02, 2.0

@dataclass(frozen=True)
class WordToken:
    text: str; start: float; end: float

def fmt(s: float) -> str:
    s = max(0.0, s)
    return f"{int(s//3600)}:{int((s%3600)//60):02d}:{s%60:05.2f}"

def load_words(p: Path) -> list[WordToken]:
    d = json.loads(p.read_text(encoding="utf-8"))
    raw = d["word_segments"] if isinstance(d, dict) and isinstance(d.get("word_segments"), list) else (
        [w for seg in d.get("segments", []) for w in seg.get("words", [])] if isinstance(d, dict) else d
    )
    out = []
    for w in raw:
        if isinstance(w, dict) and "start" in w and "end" in w and str(w.get("word","")).strip():
            a, b = float(w["start"]), float(w["end"])
            if b > a: out.append(WordToken(str(w["word"]).strip(), a, b))
    return out

def chunks(tokens: Iterable[WordToken], n: int) -> list[list[WordToken]]:
    res, cur = [], []
    for t in tokens:
        cur.append(t)
        if len(cur) >= n or t.text.endswith((".", "!", "?")): res.append(cur); cur = []
    if cur: res.append(cur)
    return res

def build_ass(tokens: list[WordToken], n=MAX_WORDS, lead=GAP_LEAD, hold=MAX_HOLD) -> str:
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,74,&H00FFFFFF,&H0000FFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,60,60,260,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    cs = chunks(tokens, n)
    lines = []
    for i, c in enumerate(cs):
        st = max(0.0, c[0].start - lead)
        en = min(c[-1].end + lead, st + hold)
        if i + 1 < len(cs):
            nxt = max(0.0, cs[i+1][0].start - lead)
            if nxt > st: en = min(en, nxt)
        txt = " ".join(t.text.replace("\\","\\\\").replace("{","\\{").replace("}","\\}") for t in c)
        lines.append(f"Dialogue: 0,{fmt(st)},{fmt(max(st+0.25,en))},Default,,0,0,0,,{txt}")
    return head + "\n".join(lines) + "\n"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input_json", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=Path("captions.ass"))
    args = ap.parse_args()
    toks = load_words(args.input_json)
    args.output.write_text(build_ass(toks), encoding="utf-8")
    print(f"Wrote {args.output} ({len(toks)} words)")

if __name__ == "__main__":
    main()
