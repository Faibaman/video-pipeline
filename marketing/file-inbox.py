#!/usr/bin/env python3
"""Move B-roll assets into reusable or single-reel buckets with deduplication."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

MEDIA_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".png", ".jpg", ".jpeg", ".webp"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def known_hashes(broll_root: Path) -> set[str]:
    hashes: set[str] = set()
    if not broll_root.exists():
        return hashes
    for file_path in broll_root.rglob("*"):
        if file_path.is_file() and file_path.name != ".gitkeep" and file_path.suffix.lower() in MEDIA_EXTENSIONS:
            hashes.add(sha256_file(file_path))
    return hashes


def unique_target(dest_dir: Path, filename: str) -> Path:
    candidate = dest_dir / filename
    if not candidate.exists():
        return candidate
    stem, suffix, idx = Path(filename).stem, Path(filename).suffix, 1
    while (dest_dir / f"{stem}_{idx}{suffix}").exists():
        idx += 1
    return dest_dir / f"{stem}_{idx}{suffix}"


def append_log(log_path: Path, record: dict[str, str]) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sort media inbox into B-roll buckets")
    parser.add_argument("--inbox", type=Path, default=Path("marketing/inbox"))
    parser.add_argument("--broll-root", type=Path, default=Path("marketing/assets/b-roll"))
    parser.add_argument("--mode", choices=["reusable", "single-reel"], default="single-reel")
    parser.add_argument("--log", type=Path, default=Path("marketing/move_log.jsonl"))
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()

    args.inbox.mkdir(parents=True, exist_ok=True)
    dest_dir = args.broll_root / args.mode
    dest_dir.mkdir(parents=True, exist_ok=True)

    seen = known_hashes(args.broll_root)
    moved = 0
    skipped = 0

    for item in sorted(args.inbox.iterdir()):
        if not item.is_file() or item.suffix.lower() not in MEDIA_EXTENSIONS:
            continue
        digest = sha256_file(item)
        if digest in seen:
            skipped += 1
            print(f"Skipped duplicate: {item.name}")
            continue

        target = unique_target(dest_dir, item.name)
        if not args.dry_run:
            shutil.move(str(item), str(target))
        seen.add(digest)
        moved += 1
        append_log(
            args.log,
            {
                "ts": datetime.now(timezone.utc).isoformat(),
                "bucket": args.mode,
                "source": item.name,
                "dest": str(target),
                "sha256": digest, "size_bytes": target.stat().st_size if target.exists() else item.stat().st_size,
            },
        )
        print(f"Moved {item.name} -> {target}")

    print(f"Done: moved={moved}, skipped_duplicates={skipped}")


if __name__ == "__main__":
    main()
