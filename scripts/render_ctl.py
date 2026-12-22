"""Unified render controller for local low-priority and GitHub Actions chunked rendering."""

from __future__ import annotations

import argparse
import json
import os
import runpy
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

CONFIG_PATH = ROOT / "render.config.json"


def load_config() -> dict:
    """Load centralized render configuration and validate free-runner guardrails."""
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    runner = cfg.get("runner", "")
    allowed = set(cfg.get("allowed_free_runners", ()))
    if runner not in allowed:
        raise ValueError(f"Runner {runner!r} is not in allowed_free_runners {sorted(allowed)}")
    return cfg


def resolve_project(project: str) -> Path:
    """Resolve project folder from path or short name under stories/ or examples/."""
    for candidate in (Path(project), ROOT / project, ROOT / "stories" / project, ROOT / "examples" / project):
        if (candidate / "scene.py").is_file():
            return candidate.resolve()
    raise FileNotFoundError(f"Could not find scene.py for project {project!r}")


def project_rel(project_dir: Path) -> str:
    """Return POSIX path relative to repo root."""
    return project_dir.resolve().relative_to(ROOT).as_posix()


def load_scene_info(project_dir: Path):
    """Validate project files and return (scene, total_frames)."""
    from engine.voice import _validate

    for req in ("scene.py", "voice.mp3", "words.json"):
        if not (project_dir / req).is_file():
            raise FileNotFoundError(f"Missing required asset: {project_dir / req}")
    loaded = runpy.run_path(str(project_dir / "scene.py"))["scene"]
    if isinstance(loaded, dict):
        raise ValueError("Variant-dict scenes are not supported by chunked pipeline yet")
    _validate(json.loads((project_dir / "words.json").read_text(encoding="utf-8-sig")))
    frames = loaded.frames()
    return loaded, frames


def frame_weights(scene, start: int, stop: int, width: int) -> list[int]:
    """Compute per-frame shutter-sample weights matching Renderer.draw()."""
    weights = []
    for f in range(start, stop):
        shot = scene.shot(f)
        t = f / scene.fps
        quick = any(a <= t <= b for a, b in shot.fast)
        rush = any(a <= t <= b for a, b in shot.rush)
        samples = (10 if rush else 5 if quick else 2) if width == 540 else (20 if rush else 11 if quick else 5)
        if width == 2160:
            samples *= 2
        weights.append(samples)
    return weights


def split_chunks(
    start: int,
    stop: int,
    chunk_count: int,
    only_chunks: set[int] | None = None,
    weights: list[int] | None = None,
) -> list[dict]:
    """Split [start, stop) into contiguous chunk descriptors, balanced by weights when provided."""
    total = stop - start
    if total <= 0:
        raise ValueError(f"Empty frame range [{start}, {stop})")
    count = max(1, min(int(chunk_count), total))
    if weights is not None and len(weights) != total:
        raise ValueError(f"weights length {len(weights)} != frame count {total}")

    chunks = []
    if weights is None:
        base, rem = divmod(total, count)
        cur = start
        for idx in range(count):
            size = base + (1 if idx < rem else 0)
            nxt = cur + size
            if only_chunks is None or idx in only_chunks:
                chunks.append({"index": idx, "id": f"{idx:04d}", "start": cur, "end": nxt, "frames": size})
            cur = nxt
        return chunks

    prefix = [0]
    for w in weights:
        prefix.append(prefix[-1] + max(1, int(w)))
    total_w = prefix[-1]
    cur_off = 0
    for idx in range(count):
        rem_chunks = count - idx - 1
        if rem_chunks == 0:
            nxt_off = total
        else:
            target = prefix[cur_off] + (total_w - prefix[cur_off]) / (rem_chunks + 1)
            max_off = total - rem_chunks
            nxt_off = cur_off + 1
            while nxt_off < max_off and abs(prefix[nxt_off + 1] - target) <= abs(prefix[nxt_off] - target):
                nxt_off += 1
        if only_chunks is None or idx in only_chunks:
            chunks.append(
                {
                    "index": idx,
                    "id": f"{idx:04d}",
                    "start": start + cur_off,
                    "end": start + nxt_off,
                    "frames": nxt_off - cur_off,
                    "weight": prefix[nxt_off] - prefix[cur_off],
                }
            )
        cur_off = nxt_off
    return chunks


def probe_video(video_path: Path) -> dict:
    """Inspect video and audio streams using ffprobe (or ffmpeg fallback) and engine.review.decode."""
    import re

    import cv2 as cv

    from engine.audio import ffmpeg
    from engine.review import decode

    levels = decode(video_path)
    ff = ffmpeg()
    ffprobe = shutil.which("ffprobe") or str(Path(ff).with_name("ffprobe" + Path(ff).suffix))
    streams = []
    format_info = {}
    if Path(ffprobe).exists() or shutil.which(ffprobe):
        out = subprocess.check_output(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=index,codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels",
                "-of",
                "json",
                str(video_path),
            ]
        )
        parsed = json.loads(out)
        streams = parsed.get("streams", [])
        format_info = parsed.get("format", {})
    else:
        proc = subprocess.run([ff, "-hide_banner", "-i", str(video_path)], capture_output=True, text=True)
        err = proc.stderr
        if m := re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", err):
            format_info["duration"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
        if m := re.search(r"Stream #\S+: Video:\s*(\w+)", err):
            streams.append({"codec_type": "video", "codec_name": m.group(1)})
        if m := re.search(r"Stream #\S+: Audio:\s*(\w+).*?(\d+)\s*Hz,\s*(stereo|mono)", err):
            streams.append(
                {
                    "codec_type": "audio",
                    "codec_name": m.group(1),
                    "sample_rate": int(m.group(2)),
                    "channels": 2 if m.group(3) == "stereo" else 1,
                }
            )

    cap = cv.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"OpenCV cannot open {video_path}")
    try:
        cv_frames = round(cap.get(cv.CAP_PROP_FRAME_COUNT))
        cv_fps = cap.get(cv.CAP_PROP_FPS)
        cv_w = round(cap.get(cv.CAP_PROP_FRAME_WIDTH))
        cv_h = round(cap.get(cv.CAP_PROP_FRAME_HEIGHT))
    finally:
        cap.release()

    v_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
    return {
        "video": str(video_path),
        "width": int(v_stream.get("width") or cv_w),
        "height": int(v_stream.get("height") or cv_h),
        "fps": cv_fps,
        "frames": int(v_stream.get("nb_frames") or cv_frames),
        "duration_sec": float(format_info.get("duration") or (cv_frames / max(cv_fps, 1))),
        "video_codec": v_stream.get("codec_name", "h264"),
        "audio_codec": a_stream.get("codec_name", "aac" if a_stream else ""),
        "audio_sample_rate": int(a_stream.get("sample_rate") or 0),
        "audio_channels": int(a_stream.get("channels") or 0),
        "lufs": levels["lufs"],
        "peak_dbtp": levels["peak_dbtp"],
    }


def verify_output(video_path: Path, expected_w: int, expected_h: int, expected_frames: int, fps: int, max_peak: float) -> dict:
    """Verify duration, resolution, frame count, and audio levels of a rendered MP4."""
    info = probe_video(video_path)
    expected_dur = expected_frames / fps
    errors = []
    if (info["width"], info["height"]) != (expected_w, expected_h):
        errors.append(f"Resolution {info['width']}x{info['height']} != {expected_w}x{expected_h}")
    if info["frames"] != expected_frames:
        errors.append(f"Frame count {info['frames']} != {expected_frames}")
    if abs(info["duration_sec"] - expected_dur) > 0.15:
        errors.append(f"Duration {info['duration_sec']:.3f}s != {expected_dur:.3f}s")
    if not info["audio_codec"]:
        errors.append("Missing audio stream")
    if info["peak_dbtp"] > max_peak:
        errors.append(f"True peak {info['peak_dbtp']} > {max_peak} dBTP")
    info["passed"] = not errors
    info["errors"] = errors
    if errors:
        raise ValueError("Verification failed: " + "; ".join(errors))
    return info


def render_sample_frames(project_dir: Path, quality: str, start: int, stop: int, cfg: dict) -> dict:
    """Render 3 sample frames locally to validate scene rendering and measure per-frame timing."""
    from engine.renderer import Renderer
    from engine.review import save
    from engine.voice import _validate

    scene, _ = load_scene_info(project_dir)
    words = _validate(json.loads((project_dir / "words.json").read_text(encoding="utf-8-sig")))
    qcfg = cfg["qualities"][quality]
    span = stop - start
    sample_indices = sorted({start, start + span // 2, max(start, stop - max(1, span // 7))})[: cfg.get("samples_count", 3)]
    out_dir = project_dir / "out" / "samples"
    out_dir.mkdir(parents=True, exist_ok=True)
    renderer = Renderer(scene, qcfg["width"], words)
    t0 = time.monotonic()
    saved = []
    try:
        for f in sample_indices:
            im = renderer.draw(f, still=False)
            dest = out_dir / f"{quality}-frame-{f:05d}.png"
            save(dest, im)
            saved.append(str(dest))
    finally:
        renderer.ctx.release()
    elapsed = time.monotonic() - t0
    sec_per_frame = elapsed / len(sample_indices)
    return {
        "samples": saved,
        "sample_elapsed_sec": round(elapsed, 2),
        "sec_per_frame_local": round(sec_per_frame, 3),
        "estimated_local_sec": round(sec_per_frame * span, 1),
    }


def log_render_run(project_dir: Path, record: dict) -> Path:
    """Append render metrics to <project>/out/render_log.jsonl."""
    log_path = project_dir / "out" / "render_log.jsonl"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"timestamp": datetime.now(timezone.utc).isoformat(), **record}) + "\n")
    return log_path


def _parse_only_chunks(raw: str | None) -> set[int] | None:
    if not raw or not raw.strip():
        return None
    return {int(x.strip()) for x in raw.split(",") if x.strip()}


def cmd_preflight(args):
    cfg = load_config()
    quality = args.quality or cfg.get("default_quality", "preview")
    project_dir = resolve_project(args.project)
    scene, base_frames = load_scene_info(project_dir)
    start = base_frames.start if args.start_frame is None else args.start_frame
    stop = base_frames.stop if args.end_frame is None else args.end_frame
    if not (base_frames.start <= start < stop <= base_frames.stop):
        raise ValueError(f"Range [{start}, {stop}) outside [{base_frames.start}, {base_frames.stop})")
    qcfg = cfg["qualities"][quality]
    chunk_count = args.chunks or qcfg["chunks"]
    only = _parse_only_chunks(args.only_chunks)
    weights = frame_weights(scene, start, stop, qcfg["width"])
    chunks = split_chunks(start, stop, chunk_count, only, weights=weights)
    sample_info = {}
    if not args.skip_samples:
        sample_info = render_sample_frames(project_dir, quality, start, stop, cfg)
    payload = {
        "project": project_rel(project_dir),
        "quality": quality,
        "width": qcfg["width"],
        "height": qcfg["height"],
        "crf": qcfg["crf"],
        "preset": qcfg["preset"],
        "threads": qcfg["threads"],
        "fps": scene.fps,
        "start_frame": start,
        "end_frame": stop,
        "total_frames": stop - start,
        "chunk_count": chunk_count,
        "chunks": chunks,
        "audio_bitrate": cfg["audio"]["bitrate"],
        "max_true_peak_dbtp": cfg["audio"]["max_true_peak_dbtp"],
        **sample_info,
    }
    print(json.dumps(payload, indent=2))
    return 0


def cmd_verify(args):
    cfg = load_config()
    project_dir = resolve_project(args.project)
    scene, base_frames = load_scene_info(project_dir)
    start = base_frames.start if args.start_frame is None else args.start_frame
    stop = base_frames.stop if args.end_frame is None else args.end_frame
    qcfg = cfg["qualities"][args.quality]
    video = Path(args.video) if args.video else project_dir / "out" / f"{args.quality}.mp4"
    info = verify_output(
        video,
        qcfg["width"],
        qcfg["height"],
        stop - start,
        scene.fps,
        cfg["audio"]["max_true_peak_dbtp"],
    )
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))
    return 0


def _low_priority_popen_kwargs() -> dict:
    if os.name == "nt":
        return {"creationflags": 0x00004000}  # BELOW_NORMAL_PRIORITY_CLASS
    return {"preexec_fn": lambda: os.nice(10)}


def _run_local(args, cfg: dict, project_dir: Path, start: int, stop: int, chunks: list[dict], sample_info: dict):
    qcfg = cfg["qualities"][args.quality]
    py = sys.executable
    t0 = time.monotonic()
    work_dir = project_dir / "out" / f"chunks-{args.quality}"
    work_dir.mkdir(parents=True, exist_ok=True)
    audio_file = work_dir / "audio.m4a"
    popen_kw = _low_priority_popen_kwargs()

    print(f"[local] Rendering audio once ({start}..{stop}) at low priority...")
    subprocess.run(
        [
            py, "-m", "engine", "audio", str(project_dir),
            "--start-frame", str(start), "--end-frame", str(stop),
            "--out", str(audio_file), "--bitrate", cfg["audio"]["bitrate"],
        ],
        cwd=ROOT, check=True, **popen_kw,
    )

    chunk_files = []
    for ch in chunks:
        cfile = work_dir / f"chunk-{ch['id']}.mp4"
        chunk_files.append(cfile)
        print(f"[local] Rendering chunk {ch['id']} ({ch['start']}..{ch['end']})...")
        subprocess.run(
            [
                py, "-m", "engine", "render", str(project_dir),
                "--quality", args.quality,
                "--start-frame", str(ch["start"]), "--end-frame", str(ch["end"]),
                "--no-audio",
                "--crf", str(qcfg["crf"]), "--preset", qcfg["preset"], "--threads", str(qcfg["threads"]),
                "--out", str(cfile),
            ],
            cwd=ROOT, check=True, **popen_kw,
        )

    dest = Path(args.out) if args.out else project_dir / "out" / f"{args.quality}.mp4"
    print(f"[local] Joining {len(chunk_files)} chunk(s) + audio -> {dest}...")
    subprocess.run(
        [py, "-m", "engine", "join", "--chunks", *(str(p) for p in chunk_files), "--audio", str(audio_file), "--out", str(dest)],
        cwd=ROOT, check=True, **popen_kw,
    )
    info = verify_output(dest, qcfg["width"], qcfg["height"], stop - start, cfg["fps"], cfg["audio"]["max_true_peak_dbtp"])
    elapsed = round(time.monotonic() - t0, 2)
    log_path = log_render_run(
        project_dir,
        {
            "mode": "local",
            "quality": args.quality,
            "frames": stop - start,
            "chunks": len(chunks),
            "elapsed_sec": elapsed,
            **sample_info,
            "verified": info,
        },
    )
    print(f"[local] Done in {elapsed}s -> {dest} (logged to {log_path})")


def _find_gh() -> str | None:
    found = shutil.which("gh")
    if found:
        return found
    if os.name == "nt":
        for cand in (
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "GitHub CLI" / "gh.exe",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "GitHub CLI" / "gh.exe",
        ):
            if cand.is_file():
                return str(cand)
    return None


def _origin_repo() -> str:
    """Resolve owner/repo from git origin remote URL."""
    url = subprocess.check_output(["git", "remote", "get-url", "origin"], cwd=ROOT, text=True).strip()
    url = url.rstrip("/").removesuffix(".git")
    if url.startswith("git@github.com:"):
        return url.split("git@github.com:", 1)[1]
    if "github.com/" in url:
        return url.split("github.com/", 1)[1]
    raise ValueError(f"Unsupported origin remote URL: {url}")


def _gh_available() -> bool:
    gh = _find_gh()
    if not gh:
        return False
    res = subprocess.run([gh, "auth", "status"], cwd=ROOT, capture_output=True)
    return res.returncode == 0


def _run_remote(args, cfg: dict, project_dir: Path, start: int, stop: int, sample_info: dict):
    gh = _find_gh()
    if not gh:
        raise RuntimeError("GitHub CLI ('gh') not found")
    repo = _origin_repo()
    rel = project_rel(project_dir)
    qcfg = cfg["qualities"][args.quality]
    if args.rerun_failed:
        print(f"[remote] Rerunning failed jobs for run {args.rerun_failed} on {repo}...")
        subprocess.run([gh, "run", "rerun", str(args.rerun_failed), "--failed", "-R", repo], cwd=ROOT, check=True)
        run_id = str(args.rerun_failed)
    else:
        cmd = [
            gh, "workflow", "run", "render.yml", "-R", repo,
            "-f", f"project={rel}",
            "-f", f"quality={args.quality}",
            "-f", f"chunks={args.chunks or qcfg['chunks']}",
            "-f", f"start_frame={start}",
            "-f", f"end_frame={stop}",
            "-f", f"only_chunks={args.only_chunks or ''}",
            "-f", f"previous_run_id={args.previous_run_id or ''}",
        ]
        subprocess.run(cmd, cwd=ROOT, check=True)
        time.sleep(3)
        out = subprocess.check_output(
            [gh, "run", "list", "-R", repo, "--workflow=render.yml", "--limit=1", "--json", "databaseId,url"],
            cwd=ROOT,
        )
        run = json.loads(out)[0]
        run_id = str(run["databaseId"])
        print(f"[remote] Dispatched run {run_id}: {run['url']}")

    t0 = time.monotonic()
    watch = subprocess.run([gh, "run", "watch", run_id, "-R", repo, "--exit-status"], cwd=ROOT)
    if watch.returncode != 0:
        raise RuntimeError(
            f"Remote run {run_id} failed. Rerun failed chunks with: gh run rerun {run_id} --failed -R {repo}"
        )
    slug = rel.replace("/", "-")
    artifact_name = f"render-output-{slug}-{args.quality}"
    dl_dir = project_dir / "out" / f"run-{run_id}"
    dl_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [gh, "run", "download", run_id, "-R", repo, "-n", artifact_name, "-D", str(dl_dir)],
        cwd=ROOT, check=True,
    )
    dest = Path(args.out) if args.out else project_dir / "out" / f"{args.quality}.mp4"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dl_dir / f"{args.quality}.mp4", dest)
    info = verify_output(dest, qcfg["width"], qcfg["height"], stop - start, cfg["fps"], cfg["audio"]["max_true_peak_dbtp"])
    elapsed = round(time.monotonic() - t0, 2)
    log_path = log_render_run(
        project_dir,
        {
            "mode": "github-actions",
            "run_id": run_id,
            "quality": args.quality,
            "frames": stop - start,
            "chunks": args.chunks or qcfg["chunks"],
            "elapsed_sec": elapsed,
            **sample_info,
            "verified": info,
        },
    )
    print(f"[remote] Downloaded & verified in {elapsed}s -> {dest} (logged to {log_path})")


def _project_input_files(project_dir: Path) -> list[Path]:
    files = [project_dir / f for f in ("scene.py", "voice.mp3", "words.json")]
    files.extend(sorted(project_dir.glob("*.glsl")))
    return [f for f in files if f.is_file()]


def _sync_project_inputs(project_dir: Path, auto_push: bool) -> None:
    """Ensure minimal render inputs for project_dir are committed and pushed to origin for remote runners."""
    rel = project_rel(project_dir)
    inputs = [p.relative_to(ROOT).as_posix() for p in _project_input_files(project_dir)]
    if auto_push:
        subprocess.run(["git", "add", "-f", "--", *inputs], cwd=ROOT, check=True)
        staged = subprocess.check_output(["git", "diff", "--cached", "--name-only"], cwd=ROOT, text=True).strip()
        if staged:
            subprocess.run(["git", "commit", "-m", f"Render inputs: {rel}"], cwd=ROOT, check=True)
        subprocess.run(["git", "push", "origin", "HEAD"], cwd=ROOT, check=True)
        return

    for path in inputs:
        tracked = subprocess.check_output(["git", "ls-files", "--", path], cwd=ROOT, text=True).strip()
        if not tracked:
            raise RuntimeError(
                f"Remote render requires {path} on GitHub. Re-run with --push (stages only scene.py, voice.mp3, words.json, *.glsl)."
            )
        diff = subprocess.check_output(["git", "status", "--porcelain", "--", path], cwd=ROOT, text=True).strip()
        if diff:
            raise RuntimeError(
                f"Local changes in {path} are not committed/pushed. Re-run with --push to sync before remote render."
            )
    ahead = subprocess.check_output(["git", "rev-list", "--count", "@{u}..HEAD"], cwd=ROOT, text=True).strip()
    if ahead != "0":
        raise RuntimeError("Local branch has unpushed commits. Re-run with --push (or git push) before remote render.")


def cmd_run(args):
    cfg = load_config()
    args.quality = args.quality or cfg.get("default_quality", "preview")
    project_dir = resolve_project(args.project)
    scene, base_frames = load_scene_info(project_dir)
    start = base_frames.start if args.start_frame is None else args.start_frame
    stop = base_frames.stop if args.end_frame is None else args.end_frame
    if args.poc and args.end_frame is None:
        stop = min(base_frames.stop, start + cfg["poc_frames"])
    if not (base_frames.start <= start < stop <= base_frames.stop):
        raise ValueError(f"Range [{start}, {stop}) outside [{base_frames.start}, {base_frames.stop})")

    qcfg = cfg["qualities"][args.quality]
    chunk_count = args.chunks or qcfg["chunks"]
    only = _parse_only_chunks(args.only_chunks)
    weights = frame_weights(scene, start, stop, qcfg["width"])
    chunks = split_chunks(start, stop, chunk_count, only, weights=weights)

    print(
        f"Preflight OK: {project_rel(project_dir)} | {args.quality} ({qcfg['width']}x{qcfg['height']}) | "
        f"frames {start}..{stop} ({stop - start} frames, {len(chunks)} balanced chunks)"
    )
    sample_info = {}
    if not args.skip_samples:
        sample_info = render_sample_frames(project_dir, args.quality, start, stop, cfg)
        est_remote_sec = round(sample_info["estimated_local_sec"] * 1.85 / max(1, min(len(chunks), 20)) + 90, 1)
        sample_info["estimated_remote_sec"] = est_remote_sec
        print(
            f"Samples rendered ({len(sample_info['samples'])} frames in {sample_info['sample_elapsed_sec']}s) | "
            f"Est. local: ~{sample_info['estimated_local_sec']/60:.1f} min | "
            f"Est. GitHub Actions ({len(chunks)} chunks): ~{est_remote_sec/60:.1f} min"
        )

    use_remote = not args.local and (_gh_available() or args.remote)
    if args.remote and not _gh_available():
        raise RuntimeError("GitHub CLI ('gh') is not installed or not authenticated. Run 'gh auth login'.")
    if use_remote:
        _sync_project_inputs(project_dir, auto_push=args.push)
        _run_remote(args, cfg, project_dir, start, stop, sample_info)
    else:
        if not args.local:
            print("[fallback] gh CLI unavailable or unauthenticated; falling back to local low-priority render.")
        _run_local(args, cfg, project_dir, start, stop, chunks, sample_info)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="render_ctl")
    sub = p.add_subparsers(dest="sub", required=True)

    for name in ("preflight", "verify", "run"):
        sp = sub.add_parser(name)
        sp.add_argument("project")
        sp.add_argument("quality", choices=("draft", "preview", "final"), default=None, nargs="?")
        sp.add_argument("--start-frame", type=int)
        sp.add_argument("--end-frame", type=int)
        if name == "preflight":
            sp.add_argument("--chunks", type=int)
            sp.add_argument("--only-chunks")
            sp.add_argument("--skip-samples", action="store_true")
        elif name == "verify":
            sp.add_argument("--video")
            sp.add_argument("--json-out")
        else:
            sp.add_argument("--chunks", type=int)
            sp.add_argument("--only-chunks")
            sp.add_argument("--previous-run-id")
            sp.add_argument("--rerun-failed")
            sp.add_argument("--poc", action="store_true")
            sp.add_argument("--local", action="store_true")
            sp.add_argument("--remote", action="store_true")
            sp.add_argument("--push", action="store_true")
            sp.add_argument("--skip-samples", action="store_true")
            sp.add_argument("--out")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.sub == "preflight":
        return cmd_preflight(args)
    if args.sub == "verify":
        return cmd_verify(args)
    return cmd_run(args)


if __name__ == "__main__":
    sys.exit(main())
