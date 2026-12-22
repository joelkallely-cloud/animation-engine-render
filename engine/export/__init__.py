from functools import lru_cache
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..core import ease


def _font(size):
    font = ImageFont.truetype(str(Path(__file__).parents[1] / "fonts" / "Fredoka.ttf"), size)
    font.set_variation_by_name("Bold")
    return font


@lru_cache(128)
def _label(text):
    font = _font(240)
    box = font.getbbox(text, stroke_width=32)
    tile = Image.new("RGBA", (box[2] - box[0], box[3] - box[1]))
    ImageDraw.Draw(tile).text(
        (-box[0], -box[1]), text, font=font, fill="white", stroke_width=32, stroke_fill="#130d1c"
    )
    return np.array(tile.crop(tile.getbbox()))


def caption(frame, t, words):
    i = next((i for i in reversed(range(len(words))) if words[i]["s"] <= t + 0.016), -1)
    if i < 0 or t > words[i]["e"] + 0.3:
        return
    word = words[i]["w"].strip('" ')
    if (
        i
        and words[i - 1]["w"].lower() in "the a an on in one to of his your he it are you and so is".split()
        and words[i]["s"] - words[i - 1]["s"] < 0.3
    ):
        if len(word) + len(words[i - 1]["w"]) <= 10:
            word = words[i - 1]["w"] + " " + word
    if not word:
        return
    im = _label(word)
    H, W = frame.shape[:2]
    dt = t - words[i]["s"]
    pop = 0.94 + 0.14 * ease(0, 0.044, dt) - 0.08 * ease(0.044, 0.109, dt)
    scale = min(W * 0.00054, W * 0.86 / im.shape[1]) * pop
    w, h = [max(1, round(a * scale)) for a in im.shape[1::-1]]
    data = cv.resize(im, (w, h), interpolation=cv.INTER_AREA if scale < 1 else cv.INTER_CUBIC)
    x = (W - w) // 2
    y = int(0.685 * H) - h // 2
    roi = frame[y : y + h, x : x + w]
    roi[:] = roi + data[:, :, 3:] / 255.0 * (data[:, :, 2::-1].astype(float) - roi)


def render(renderer, voice, frames, dest, cache, *, audio=True, crf=None, preset=None, threads=4):
    import subprocess
    from tempfile import TemporaryDirectory
    from time import monotonic

    from ..audio import ffmpeg, mix
    from ..review import decode

    start = monotonic()
    w, h = renderer.w, renderer.h
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    v_preset = preset or ("fast" if w < 2160 else "slow")
    v_crf = str(crf if crf is not None else (17 if w == 540 else 14))
    with TemporaryDirectory(dir=cache) as tmp:
        audio_args = ["-an"]
        audio_in = []
        if audio:
            wav = Path(tmp) / "mix.wav"
            mix(renderer.scene, voice, frames, wav)
            audio_in = ["-i", str(wav)]
            audio_args = ["-c:a", "aac", "-b:a", "256k"]
        output = dest.with_suffix(".partial.mp4")
        cmd = [
            ffmpeg(),
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "bgr24",
            "-s",
            f"{w}x{h}",
            "-r",
            str(renderer.scene.fps),
            "-i",
            "-",
            *audio_in,
            "-c:v",
            "libx264",
            "-preset",
            v_preset,
            "-threads",
            str(threads),
            "-crf",
            v_crf,
            "-vf",
            "scale=out_color_matrix=bt709,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-video_track_timescale",
            "90000",
            *audio_args,
            "-movflags",
            "+faststart",
            str(output),
        ]
        try:
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as pipe:
                for i, f in enumerate(frames):
                    if i % 30 == 0:
                        print(f"{i}/{len(frames)} frames | {monotonic() - start:.1f}s", flush=True)
                    pipe.stdin.write(renderer.draw(f).tobytes())
                pipe.stdin.close()
                if pipe.wait():
                    raise RuntimeError("H.264 encode failed")
            if audio:
                levels = decode(output)
                if levels["peak_dbtp"] > -1:
                    raise ValueError("True peak exceeds -1 dBTP")
            output.replace(dest)
            print(f"{dest} | {len(frames)} frames | {monotonic() - start:.1f}s")
        finally:
            output.unlink(missing_ok=True)


def render_audio(scene, voice, frames, dest, cache, *, bitrate="256k"):
    """Render mixed audio once for the given frame range and encode to dest (.wav or .m4a)."""
    import shutil
    import subprocess
    from tempfile import TemporaryDirectory

    from ..audio import _meter, ffmpeg, mix

    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=cache) as tmp:
        wav = Path(tmp) / "mix.wav"
        mix(scene, voice, frames, wav)
        _, peak = _meter(["-i", str(wav), "-map", "0:a:0"])
        if peak > -1:
            raise ValueError(f"True peak {peak} exceeds -1 dBTP")
        if dest.suffix.lower() == ".wav":
            shutil.copyfile(wav, dest)
            return dest
        output = dest.with_suffix(".partial" + dest.suffix)
        try:
            subprocess.run(
                [
                    ffmpeg(),
                    "-loglevel",
                    "error",
                    "-y",
                    "-i",
                    str(wav),
                    "-c:a",
                    "aac",
                    "-b:a",
                    bitrate,
                    "-movflags",
                    "+faststart",
                    str(output),
                ],
                check=True,
            )
            output.replace(dest)
            return dest
        finally:
            output.unlink(missing_ok=True)


def join_chunks(chunk_paths, audio_path, dest):
    """Stream-copy concatenate video chunks with a single audio track."""
    import subprocess
    from tempfile import TemporaryDirectory

    from ..audio import ffmpeg
    from ..review import decode

    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    chunks = [Path(p).resolve() for p in chunk_paths]
    if not chunks:
        raise ValueError("No chunk videos to join")
    with TemporaryDirectory(dir=dest.parent) as tmp:
        lst = Path(tmp) / "chunks.txt"
        lines = ["file '{}'".format(str(p).replace("'", "'\\''")) for p in chunks]
        lst.write_text("\n".join(lines) + "\n", encoding="utf-8")
        output = dest.with_suffix(".partial.mp4")
        try:
            cmd = [
                ffmpeg(),
                "-loglevel",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-i",
                str(Path(audio_path).resolve()),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "copy" if Path(audio_path).suffix.lower() in (".m4a", ".aac", ".mp4") else "aac",
                *([] if Path(audio_path).suffix.lower() in (".m4a", ".aac", ".mp4") else ["-b:a", "256k"]),
                "-movflags",
                "+faststart",
                str(output),
            ]
            subprocess.run(cmd, check=True)
            levels = decode(output)
            if levels["peak_dbtp"] > -1:
                raise ValueError("True peak exceeds -1 dBTP")
            output.replace(dest)
            return dest
        finally:
            output.unlink(missing_ok=True)

