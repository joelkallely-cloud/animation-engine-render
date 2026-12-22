# Rendering Guide (Free Cloud + Local Fallback)

## One-Command Render

```powershell
# PowerShell (1080p preview is the default)
.\render.ps1 stories/<name> preview --push

# CMD
render stories/<name> preview --push

# Fast 540p draft on GitHub Actions
.\render.ps1 stories/<name> draft --push

# Force local low-priority render (keeps PC usable; best for <=10s tests or offline)
.\render.ps1 stories/<name> draft --local
```

> **What `--push` commits:** Only `scene.py`, `voice.mp3`, `words.json`, and `*.glsl` inside the project folder. `.env`, `out/`, `.cache/`, `story.md`, `script.txt`, `brief.md`, and other stories stay local and gitignored.

## What Each Render Does Automatically
1. **Preflight**: Validates `scene.py`, `voice.mp3`, and `words.json`; renders 3 local sample frames into `<project>/out/samples/`; prints local and GitHub Actions time estimates.
2. **Split & Audio**: Splits frames into work-balanced chunks (weighting `fast` and `rush` motion-blur frames evenly across runners) and renders mixed audio (`-14 LUFS`, `<= -1 dBTP`) **once** for the whole video.
3. **Parallel Render**: Dispatches free standard `ubuntu-24.04` 4-vCPU runners (`12` chunks for `draft`, `18` for `preview` 1080p) with Mesa EGL and pinned cached dependencies (`requirements-render.txt`).
4. **Join & Verify**: Concatenates video chunks with identical codec settings (`libx264`, `bt709`, `yuv420p`, `90k` timescale) + single AAC audio track, verifies duration, resolution, frame count, and audio peak, cleans up intermediate chunk artifacts, downloads `<project>/out/<quality>.mp4`, and logs actual timing to `<project>/out/render_log.jsonl`.

## Rerunning Only Failed Chunks
```powershell
# Rerun failed jobs in the same workflow run
.\render.ps1 stories/<name> preview --rerun-failed <run_id>

# Or re-render specific chunk indices while reusing prior chunks
.\render.ps1 stories/<name> preview --only-chunks 2,5 --previous-run-id <run_id>
```

## Configuration
All chunk counts, resolutions, codec presets, runner guardrails, timeouts, and 1-day artifact retention live in [`render.config.json`](render.config.json). Paid/larger runners are explicitly blocked.
