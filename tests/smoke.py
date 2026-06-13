"""End-to-end smoke test. Run from project root: python -m tests.smoke

Generates samples, converts them for WhatsApp + Telegram, builds a WhatsApp
pack, and validates the outputs against the platform specs.
"""

from __future__ import annotations

import io
import os
import zipfile

from PIL import Image

from app.engine.convert import convert_sticker, make_tray_icon
from app.engine.pack import build_whatsapp_pack
from app.engine.specs import TELEGRAM, WHATSAPP
from tests.make_sample import make_animated, make_static

OUT = os.path.join(os.path.dirname(__file__), "out")


def _validate(res, spec, label: str) -> None:
    img = Image.open(io.BytesIO(res.data))
    assert img.format == "WEBP", f"{label}: format is {img.format}, not WEBP"
    assert img.size == (spec.size, spec.size), f"{label}: size is {img.size}"
    ceiling = spec.max_animated_bytes if res.animated else spec.max_static_bytes
    assert res.bytes_size <= ceiling, f"{label}: {res.bytes_size} > {ceiling}"
    kind = "anime" if res.animated else "statique"
    print(
        f"  OK {label}: {img.size[0]}x{img.size[1]} - {res.bytes_size} o - "
        f"{kind} - {res.n_frames} frame(s) - q{res.quality}"
    )


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    static_in = os.path.join(OUT, "sample_static.png")
    anim_in = os.path.join(OUT, "sample_anim.gif")
    make_static(static_in)
    make_animated(anim_in)

    with open(static_in, "rb") as f:
        sdata = f.read()
    with open(anim_in, "rb") as f:
        adata = f.read()

    print("Conversions:")
    rs = convert_sticker(sdata, "whatsapp", "sample_static.png")
    _validate(rs, WHATSAPP, "statique -> whatsapp")
    with open(os.path.join(OUT, "static_whatsapp.webp"), "wb") as f:
        f.write(rs.data)

    ra = convert_sticker(adata, "whatsapp", "sample_anim.gif")
    _validate(ra, WHATSAPP, "anime   -> whatsapp")
    with open(os.path.join(OUT, "anim_whatsapp.webp"), "wb") as f:
        f.write(ra.data)

    rt = convert_sticker(adata, "telegram", "sample_anim.gif")
    _validate(rt, TELEGRAM, "anime   -> telegram")

    print("Pack WhatsApp:")
    tray = make_tray_icon(adata, "sample_anim.gif")
    zip_bytes, contents = build_whatsapp_pack(
        [ra.data, rs.data], tray, name="Test TikTok", animated=True
    )
    zpath = os.path.join(OUT, "whatsapp_pack.zip")
    with open(zpath, "wb") as f:
        f.write(zip_bytes)

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        names = sorted(z.namelist())
    pack = contents["sticker_packs"][0]
    assert "contents.json" in names, "contents.json missing"
    assert len(pack["stickers"]) >= 3, "pack needs >= 3 stickers"
    assert "tray.png" in names, "tray.png missing"
    print(
        f"  OK pack: {len(pack['stickers'])} stickers - {len(zip_bytes)} o\n"
        f"     fichiers: {names}\n"
        f"     -> {zpath}"
    )

    print("\nTOUS LES TESTS PASSENT.")


if __name__ == "__main__":
    main()
