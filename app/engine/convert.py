"""Core conversion: any image/animation/video -> target sticker bytes.

Strategy (hub-and-spoke):
  1. Decode the input into a list of RGBA frames (+ per-frame durations).
  2. Fit every frame onto a transparent size x size canvas (the pivot).
  3. Re-encode to the target format, shrinking quality/frames until the
     file fits under the target's byte ceiling.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass

from PIL import Image, ImageSequence

from .specs import StickerSpec, get_spec

VIDEO_EXTS = {".mp4", ".webm", ".mov", ".m4v"}

_RESAMPLE = Image.Resampling.LANCZOS


@dataclass
class ConversionResult:
    data: bytes
    animated: bool
    width: int
    height: int
    n_frames: int
    bytes_size: int
    quality: int
    target: str


def _has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def _fit_canvas(frame: Image.Image, size: int) -> Image.Image:
    """Scale frame to fit within size x size, centered on transparent canvas."""
    frame = frame.convert("RGBA")
    w, h = frame.size
    if w == 0 or h == 0:
        raise ValueError("Encountered an empty frame")
    scale = min(size / w, size / h)
    new_w = max(1, round(w * scale))
    new_h = max(1, round(h * scale))
    resized = frame.resize((new_w, new_h), _RESAMPLE)
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.paste(resized, ((size - new_w) // 2, (size - new_h) // 2), resized)
    return canvas


def _load_frames(img: Image.Image) -> tuple[list[Image.Image], list[int]]:
    frames: list[Image.Image] = []
    durations: list[int] = []
    for frame in ImageSequence.Iterator(img):
        frames.append(frame.convert("RGBA").copy())
        durations.append(int(frame.info.get("duration", 100) or 100))
    return frames, durations


def _frames_from_video_bytes(
    data: bytes, ext: str, fps: int, max_seconds: float
) -> tuple[list[Image.Image], list[int]]:
    if not _has_ffmpeg():
        raise RuntimeError(
            "ffmpeg is required for video inputs (mp4/webm/mov). "
            "Provide a GIF/WebP/PNG instead, or run inside the Docker image "
            "(it bundles ffmpeg)."
        )
    tmp = tempfile.mkdtemp(prefix="sf_")
    try:
        src = os.path.join(tmp, f"in{ext or '.mp4'}")
        with open(src, "wb") as fh:
            fh.write(data)
        pattern = os.path.join(tmp, "f_%04d.png")
        subprocess.run(
            ["ffmpeg", "-y", "-i", src, "-t", str(max_seconds),
             "-vf", f"fps={fps}", pattern],
            check=True, capture_output=True,
        )
        files = sorted(
            os.path.join(tmp, x) for x in os.listdir(tmp) if x.endswith(".png")
        )
        if not files:
            raise RuntimeError("ffmpeg produced no frames")
        frames = [Image.open(f).convert("RGBA").copy() for f in files]
        durations = [int(1000 / fps)] * len(frames)
        return frames, durations
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _trim_duration(
    frames: list[Image.Image], durations: list[int], spec: StickerSpec
) -> tuple[list[Image.Image], list[int]]:
    durations = [max(d, spec.min_frame_ms) for d in durations]
    if sum(durations) <= spec.max_duration_ms:
        return frames, durations
    kept_f: list[Image.Image] = []
    kept_d: list[int] = []
    acc = 0
    for f, d in zip(frames, durations):
        if acc + d > spec.max_duration_ms:
            break
        kept_f.append(f)
        kept_d.append(d)
        acc += d
    return (kept_f or frames[:1]), (kept_d or durations[:1])


def _encode_static(frame: Image.Image, spec: StickerSpec) -> tuple[bytes, int]:
    buf = io.BytesIO()
    for quality in (95, 90, 85, 80, 75, 70, 60, 50, 40, 30):
        buf = io.BytesIO()
        frame.save(buf, format="WEBP", quality=quality, method=6)
        if buf.tell() <= spec.max_static_bytes:
            return buf.getvalue(), quality
    return buf.getvalue(), 30  # best effort if it never fit


def _encode_animated(
    frames: list[Image.Image], durations: list[int], spec: StickerSpec
) -> tuple[bytes, int]:
    work_f, work_d = frames, durations
    buf = io.BytesIO()
    for _ in range(4):  # progressively drop frames if quality alone won't fit
        for quality in (80, 70, 60, 50, 40, 30, 20):
            buf = io.BytesIO()
            work_f[0].save(
                buf, format="WEBP", save_all=True,
                append_images=work_f[1:], duration=work_d, loop=0,
                quality=quality, method=4, minimize_size=True,
            )
            if buf.tell() <= spec.max_animated_bytes:
                return buf.getvalue(), quality
        if len(work_f) > 4:
            work_f = work_f[::2]
            work_d = [d * 2 for d in work_d[::2]]
        else:
            break
    return buf.getvalue(), 20


def convert_sticker(
    input_bytes: bytes, target: str = "whatsapp", filename: str = ""
) -> ConversionResult:
    """Convert raw input bytes into a target-ready sticker."""
    spec = get_spec(target)
    ext = os.path.splitext(filename or "")[1].lower()

    if ext in VIDEO_EXTS:
        frames, durations = _frames_from_video_bytes(
            input_bytes, ext, fps=15, max_seconds=spec.max_duration_ms / 1000
        )
    else:
        img = Image.open(io.BytesIO(input_bytes))
        is_anim = getattr(img, "is_animated", False) and getattr(img, "n_frames", 1) > 1
        if is_anim:
            frames, durations = _load_frames(img)
        else:
            frames, durations = [img.convert("RGBA").copy()], [0]

    frames = [_fit_canvas(f, spec.size) for f in frames]
    animated = len(frames) > 1

    if animated:
        frames, durations = _trim_duration(frames, durations, spec)
        data, quality = _encode_animated(frames, durations, spec)
    else:
        data, quality = _encode_static(frames[0], spec)

    return ConversionResult(
        data=data,
        animated=animated,
        width=spec.size,
        height=spec.size,
        n_frames=len(frames),
        bytes_size=len(data),
        quality=quality,
        target=spec.name,
    )


def make_tray_icon(
    input_bytes: bytes, filename: str = "", size: int = 96
) -> bytes:
    """Build a small PNG tray/preview icon from the first frame."""
    ext = os.path.splitext(filename or "")[1].lower()
    if ext in VIDEO_EXTS:
        frames, _ = _frames_from_video_bytes(input_bytes, ext, fps=1, max_seconds=1)
        first = frames[0]
    else:
        first = Image.open(io.BytesIO(input_bytes)).convert("RGBA").copy()
    icon = _fit_canvas(first, size)
    buf = io.BytesIO()
    icon.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
