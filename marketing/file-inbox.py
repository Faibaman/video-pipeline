#!/usr/bin/env python3
from __future__ import annotations
import argparse, shutil
from pathlib import Path

EXTS = {".mp4",".mov",".mkv",".webm",".avi",".png",".jpg",".jpeg",".webp"}

def uniq(d: Path, name: str) -> Path:
    c = d / name
    if not c.exists(): return c
    s, x, i = Path(name).stem, Path(name).suffix, 1
    while (d / f"{s}_{i}{x}").exists(): i += 1
    return d / f"{s}_{i}{x}"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inbox", type=Path, default=Path("marketing/inbox"))
    ap.add_argument("--broll-root", type=Path, default=Path("marketing/assets/b-roll"))
    ap.add_argument("--mode", choices=["reusable","single-reel"], default="single-reel")
    args = ap.parse_args()
    args.inbox.mkdir(parents=True, exist_ok=True)
    dest = args.broll_root / args.mode
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for f in sorted(args.inbox.iterdir()):
        if f.is_file() and f.suffix.lower() in EXTS:
            t = uniq(dest, f.name)
            shutil.move(str(f), str(t)); print(f"Moved {f.name} -> {t}"); n += 1
    print(f"Processed {n} file(s).")

if __name__ == "__main__":
    main()
