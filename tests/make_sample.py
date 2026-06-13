"""Generate sample inputs for the smoke test (a static PNG and an animated GIF)."""

from __future__ import annotations

from PIL import Image, ImageDraw


def make_static(path: str) -> None:
    img = Image.new("RGBA", (300, 400), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([20, 60, 280, 340], fill=(255, 90, 60, 255))
    d.ellipse([90, 150, 140, 200], fill=(255, 255, 255, 255))
    d.ellipse([160, 150, 210, 200], fill=(255, 255, 255, 255))
    d.arc([100, 210, 200, 300], start=20, end=160, fill=(255, 255, 255, 255), width=8)
    img.save(path)


def make_animated(path: str, frames: int = 12) -> None:
    size = 240
    imgs = []
    for i in range(frames):
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        y = 20 + int((size - 100) * (i / (frames - 1)))
        d.ellipse([90, y, 170, y + 70], fill=(60, 140, 240, 255))
        imgs.append(im)
    imgs[0].save(
        path,
        save_all=True,
        append_images=imgs[1:],
        duration=80,
        loop=0,
        disposal=2,
    )
