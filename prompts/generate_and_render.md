# Video Generation + 1080p Cloud Render Prompt

Copy and paste this prompt into your video generation session:

```text
Use the animation-engine skill (and read RENDER.md) to build and render my new Short in stories/<project-name>/.

Topic / idea:
<PASTE YOUR VIDEO IDEA OR SCRIPT HERE>

Rendering & workflow rules for this machine (Intel HD Graphics 5500):
1. Target resolution: I only need 1080p (`preview`), not 4K (`final`). Never run `final` (4K).
2. Local checks only for quick previews: use `python -m engine still` for framing checks and `python -m engine render ... --shot <shot> --quality draft` ONLY for a single short test shot (<=10s).
3. For ALL full-length `draft` (540p) and `preview` (1080p) renders, DO NOT run `python -m engine render` locally on the full video. Always use the GitHub Actions chunked render pipeline instead:
   - Draft (540p, 12 balanced chunks): `powershell -ExecutionPolicy Bypass -File .\render.ps1 stories/<project-name> draft --push`
   - Final deliverable (1080p preview, 18 balanced chunks): `powershell -ExecutionPolicy Bypass -File .\render.ps1 stories/<project-name> preview --push`
4. Notice `--push` only force-adds and pushes `scene.py`, `voice.mp3`, `words.json`, and `*.glsl` for that project. Never commit or push `.env`, `out/`, `.cache/`, or other stories.
5. After the 540p draft downloads, run `python -m engine sheet stories/<project-name>/out/draft.mp4` and `python -m engine check stories/<project-name> --video stories/<project-name>/out/draft.mp4`, fix any issues, then render 1080p (`preview --push`) and verify `stories/<project-name>/out/preview.mp4` + `render_log.jsonl`.
6. If any remote chunk fails, rerun only failed chunks with `.\render.ps1 stories/<project-name> preview --rerun-failed <run_id>`. Only fall back to `--local` if offline or GitHub CLI is unavailable.
```
