#!/usr/bin/env python3
"""Unified CLI orchestrator for video-pipeline with shared local skill storage."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Shared local skills directory accessible by any local agent
SHARED_SKILLS_DIR = Path.home() / ".agents" / "skills"

# All local locations checked before cloning
SKILL_SEARCH_DIRS = [
    SHARED_SKILLS_DIR,
    Path.home() / ".gemini" / "config" / "skills",
    Path.home() / ".gemini" / "skills",
    Path.home(),
]

# Registry of the 10 external video/agent repositories
REPO_REGISTRY = {
    "hyperframes":     "https://github.com/heygen-com/hyperframes.git",
    "openmontage":     "https://github.com/OpenMontageInc/OpenMontage.git",
    "video-use":       "https://github.com/browser-use/video-use.git",
    "lemo-opuscar":    "https://github.com/lemomo-ai/lemo-opuscar.git",
    "video-shotcraft": "https://github.com/Vincentwei1021/video-shotcraft.git",
    "brag":            "https://github.com/latent-spaces/brag.git",
    "autoclip":        "https://github.com/zhouxiaoka/autoclip.git",
    "openmotion":      "https://github.com/nexu-io/openmotion.git",
    "rea-video":       "https://github.com/JuneYaooo/rea-video.git",
    "ffmpeg-skill":    "https://github.com/kajisho5/ffmpeg-skill.git",
}


def run(cmd: list[str], cwd: Path | None = None) -> int:
    print(f"> {' '.join(cmd)}")
    return subprocess.call(cmd, cwd=cwd)


def open_path(path: Path) -> None:
    """Open the target folder automatically on Windows, macOS, or Linux."""
    print(f"[pipeline] Opening: {path}")
    if sys.platform == "win32":
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def find_local_repo(key: str) -> Path | None:
    """Look for an already-installed copy before cloning."""
    # 1. Explicit env var override, e.g. FFMPEG_SKILL_PATH
    env_key = f"{key.upper().replace('-', '_')}_PATH"
    if env_key in os.environ:
        p = Path(os.environ[env_key]).expanduser()
        if p.exists():
            return p

    # 2. Check shared agent skill folders and home directory
    for base in SKILL_SEARCH_DIRS:
        candidate = base / key
        if candidate.exists():
            return candidate
    return None


def ensure_repo(name: str, sparse_path: str | None = None) -> Path:
    """Use existing local copy (auto-pull with offline fallback) or clone into ~/.agents/skills/."""
    key = name.lower()
    if key not in REPO_REGISTRY:
        available = ", ".join(sorted(REPO_REGISTRY))
        raise SystemExit(f"Unknown repo '{name}'. Available: {available}")

    existing = find_local_repo(key)
    if existing:
        print(f"[pipeline] Found '{key}' locally at: {existing}")
        if (existing / ".git").exists():
            print(f"[pipeline] Checking for updates to '{key}' ...")
            try:
                rc = subprocess.call(
                    ["git", "pull", "--ff-only"],
                    cwd=existing,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if rc == 0:
                    print(f"[pipeline] '{key}' is up to date.")
                else:
                    print(f"[pipeline] Offline or update skipped — using local '{key}'.")
            except OSError:
                print(f"[pipeline] Could not run git pull — using local '{key}'.")
        return existing

    SHARED_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    dest = SHARED_SKILLS_DIR / key
    url = REPO_REGISTRY[key]
    print(f"[pipeline] Cloning '{key}' into shared skills folder: {dest} ...")

    if sparse_path:
        rc = run(["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", url, str(dest)])
        if rc != 0:
            raise SystemExit(rc)
        rc = run(["git", "sparse-checkout", "set", sparse_path], cwd=dest)
        if rc != 0:
            raise SystemExit(rc)
    else:
        rc = run(["git", "clone", "--depth", "1", url, str(dest)])
        if rc != 0:
            raise SystemExit(rc)

    return dest


def main() -> int:
    parser = argparse.ArgumentParser(description="Unified video-pipeline CLI")
    sub = parser.add_subparsers(dest="stage", required=True)

    # Local pipeline scripts
    p_ingest = sub.add_parser("ingest", help="Sort and deduplicate incoming media")
    p_ingest.add_argument("args", nargs=argparse.REMAINDER)

    p_cap = sub.add_parser("captions", help="Convert WhisperX JSON to .ass subtitles")
    p_cap.add_argument("args", nargs=argparse.REMAINDER)

    p_pace = sub.add_parser("pace", help="Apply FFmpeg cuts and zooms")
    p_pace.add_argument("args", nargs=argparse.REMAINDER)

    # On-demand external repo commands
    p_analyze = sub.add_parser("analyze", help="Reverse-engineer a clip via rea-video")
    p_analyze.add_argument("video", help="Path to video file")

    sub.add_parser("repos", help="List all 10 registered repos and where they live locally")

    p_fetch = sub.add_parser("fetch", help="Find/update or clone a repo into ~/.agents/skills/ and open it")
    p_fetch.add_argument("name", help="Repo key (e.g. ffmpeg-skill, autoclip)")
    p_fetch.add_argument("--path", dest="sparse_path", default=None, help="Optional subpath for sparse checkout")

    args = parser.parse_args()

    if args.stage == "ingest":
        return run([sys.executable, str(ROOT / "marketing" / "file-inbox.py"), *args.args])

    if args.stage == "captions":
        return run([sys.executable, str(ROOT / "scripts" / "captions.py"), *args.args])

    if args.stage == "pace":
        return run([sys.executable, str(ROOT / "scripts" / "pacing_filter.py"), *args.args])

    if args.stage == "analyze":
        if shutil.which("rea-video"):
            return run(["rea-video", args.video])
        repo_path = ensure_repo("rea-video")
        video_path = Path(args.video).resolve()
        if not video_path.exists():
            raise SystemExit(f"Video not found: {video_path}")
        print(f"\n[pipeline] Clip metadata (ffprobe): {video_path.name}")
        if shutil.which("ffprobe"):
            run([
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration,size,bit_rate",
                "-show_entries", "stream=codec_name,width,height,r_frame_rate",
                "-of", "default=noprint_wrappers=1",
                str(video_path),
            ])
        skill_md = repo_path / "SKILL.md"
        print(f"\n[pipeline] rea-video is an agent skill (no standalone CLI).")
        print(f"[pipeline] Hand this to your AI agent (e.g. Gemini CLI):")
        print(f'  "Read {skill_md} and analyze {video_path}"\n')
        return 0

    if args.stage == "repos":
        for k, v in sorted(REPO_REGISTRY.items()):
            found = find_local_repo(k)
            status = f"local: {found}" if found else "not installed"
            print(f"{k:<16} [{status}] {v}")
        return 0

    if args.stage == "fetch":
        repo_path = ensure_repo(args.name, sparse_path=args.sparse_path)
        target = repo_path / args.sparse_path if args.sparse_path else repo_path
        print(f"[pipeline] Ready: {target}")
        open_path(target)
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

