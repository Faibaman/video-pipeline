#!/usr/bin/env python3
"""Unified CLI orchestrator for video-pipeline with auto-updating on-demand repos."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE_DIR = ROOT / ".cache" / "repos"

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


def ensure_repo(name: str, sparse_path: str | None = None) -> Path:
    """Try to pull the latest version; if offline/unreachable, fall back to cached copy."""
    key = name.lower()
    if key not in REPO_REGISTRY:
        available = ", ".join(sorted(REPO_REGISTRY))
        raise SystemExit(f"Unknown repo '{name}'. Available: {available}")

    dest = CACHE_DIR / key
    if dest.exists():
        print(f"[pipeline] Checking for updates to '{key}' ...")
        try:
            rc = subprocess.call(
                ["git", "pull", "--ff-only"],
                cwd=dest,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if rc == 0:
                print(f"[pipeline] '{key}' is up to date.")
            else:
                print(f"[pipeline] Offline or update skipped — using cached '{key}'.")
        except OSError:
            print(f"[pipeline] Could not run git pull — using cached '{key}'.")
        return dest

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    url = REPO_REGISTRY[key]
    print(f"[pipeline] Cloning '{key}' on demand into {dest} ...")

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

    sub.add_parser("repos", help="List all 10 registered on-demand repos")

    p_fetch = sub.add_parser("fetch", help="Pull/clone a repo on demand and open it automatically")
    p_fetch.add_argument("name", help="Repo key (e.g. ffmpeg-skill, autoclip)")
    p_fetch.add_argument("--path", dest="sparse_path", default=None, help="Optional subpath for sparse checkout")
    p_fetch.add_argument("--clean", action="store_true", help="Remove cached repo after confirming path")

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
        open_path(repo_path)
        return 0

    if args.stage == "repos":
        for k, v in sorted(REPO_REGISTRY.items()):
            status = "cached" if (CACHE_DIR / k).exists() else "on-demand"
            print(f"{k:<16} [{status:<9}] {v}")
        return 0

    if args.stage == "fetch":
        repo_path = ensure_repo(args.name, sparse_path=args.sparse_path)
        target = repo_path / args.sparse_path if args.sparse_path else repo_path
        print(f"[pipeline] Ready: {target}")
        if args.clean:
            shutil.rmtree(repo_path, ignore_errors=True)
            print(f"[pipeline] Cleaned cache: {repo_path}")
        else:
            open_path(target)
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
