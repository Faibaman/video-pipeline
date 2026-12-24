import argparse
import json
import subprocess
from pathlib import Path
from probe import probe_media

def load_config() -> dict:
    cfg_path = Path("pipeline.config.json")
    return json.loads(cfg_path.read_text(encoding="utf-8"))

def run_cmd(cmd: list[str], dry_run: bool) -> None:
    print("CMD:", " ".join(cmd))
    if not dry_run:
        subprocess.run(cmd, check=True)

def build_video(input_video: Path, ass_subs: Path | None, out_name: str, dry_run: bool) -> None:
    cfg = load_config()
    meta = probe_media(input_video)

    if not meta["has_video"]:
        raise ValueError(f"No video stream found in {input_video}")

    out_dir = Path(cfg["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / out_name

    vf_parts = [
        f"scale={cfg['width']}:{cfg['height']}:force_original_aspect_ratio=increase",
        f"crop={cfg['width']}:{cfg['height']}",
        f"fps={cfg['fps']}",
    ]
    if ass_subs and ass_subs.exists():
        # Escape Windows backslashes/colons for FFmpeg subtitles filter
        escaped = str(ass_subs.resolve()).replace("\\", "/").replace(":", "\\:")
        vf_parts.append(f"ass='{escaped}'")

    cmd = ["ffmpeg", "-y", "-i", str(input_video)]
    cmd += ["-vf", ",".join(vf_parts)]

    if meta["has_audio"]:
        cmd += ["-af", f"loudnorm=I={cfg['target_lufs']}:TP=-1.5:LRA=11"]
        cmd += ["-c:a", "aac", "-ar", "48000", "-b:a", cfg["audio_bitrate"]]

    cmd += [
        "-c:v", "libx264",
        "-preset", cfg["preset"],
        "-crf", str(cfg["crf"]),
        "-movflags", "+faststart",
        str(out_path),
    ]

    print(f"Input: {meta['width']}x{meta['height']} | {meta['duration']:.2f}s | audio={meta['has_audio']}")
    run_cmd(cmd, dry_run=dry_run)
    if not dry_run:
        print(f"Done -> {out_path}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Build vertical video via FFprobe + FFmpeg.")
    p.add_argument("input", type=Path, help="Input video file")
    p.add_argument("--subs", type=Path, default=None, help="Optional .ass subtitle file")
    p.add_argument("--out", default="final.mp4", help="Output filename inside out/")
    p.add_argument("--dry-run", action="store_true", help="Print FFmpeg command without rendering")
    args = p.parse_args()
    build_video(args.input, args.subs, args.out, args.dry_run)

