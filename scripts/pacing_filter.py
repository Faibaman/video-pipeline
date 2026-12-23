#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, subprocess
from pathlib import Path

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("input_video", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=Path("paced.mp4"))
    ap.add_argument("--interval", type=float, default=3.0)
    ap.add_argument("--zoom", type=float, default=1.12)
    ap.add_argument("--run", action="store_true")
    args = ap.parse_args()
    dur = float(json.loads(subprocess.check_output(
        ["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(args.input_video)], text=True
    ))["format"]["duration"])
    segs, ins, s, i = [], [], 0.0, 0
    while s < dur - 0.05:
        e = min(dur, s + args.interval)
        z = f"scale=iw*{args.zoom}:ih*{args.zoom}:eval=frame,crop=1080:1920:(iw-1080)/2:(ih-1920)/2," if (i%2==1 and e-s>=0.6) else ""
        segs.append(f"[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS,scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,{z}setsar=1[v{i}]")
        ins.append(f"[v{i}]"); s = e; i += 1
    fc = ";".join(segs + [f"{''.join(ins)}concat=n={len(ins)}:v=1:a=0[vout]"])
    cmd = ["ffmpeg","-y","-i",str(args.input_video),"-filter_complex",fc,"-map","[vout]","-map","0:a?","-c:v","libx264","-crf","18","-preset","medium","-c:a","aac","-b:a","192k",str(args.output)]
    subprocess.run(cmd, check=True) if args.run else print(" ".join(cmd))

if __name__ == "__main__":
    main()
