# video-pipeline

Local scripts and docs for short-form video assembly:

- `docs/content/hooks.md` — hook library and retention log
- `scripts/captions.py` — WhisperX word JSON to BGR-styled `.ass` subtitles
- `marketing/file-inbox.py` — deduplicating B-roll sorter with JSONL log
- `scripts/pacing_filter.py` — FFmpeg 3-second cut and zoom builder
- `docs/content/cta-and-loop.md` — CTA templates and post-posted review loop

## Quick Run
- Captions: `python scripts/captions.py words.raw.json -o captions.ass`
- Inbox: `python marketing/file-inbox.py --mode reusable`
- Pacing: `python scripts/pacing_filter.py input.mp4 -o paced.mp4 --run`

## References
- [Video Editing & AI Agent References](docs/video-references.md)

