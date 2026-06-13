"""Build a WhatsApp-compatible sticker pack (.zip with contents.json).

Follows the layout expected by WhatsApp's sample sticker apps
(github.com/WhatsApp/stickers): a contents.json describing the pack plus
NN.webp sticker files and a tray.png icon. A pack must hold 3..30 stickers.
"""

from __future__ import annotations

import io
import json
import uuid
import zipfile

DEFAULT_EMOJIS = ["\U0001F600", "\U0001F525"]  # 😀 🔥


def build_whatsapp_pack(
    stickers: list[bytes],
    tray_png: bytes,
    name: str = "My pack",
    publisher: str = "StickerForge",
    animated: bool = False,
    emojis: list[str] | None = None,
) -> tuple[bytes, dict]:
    """Return (zip_bytes, contents_dict)."""
    stickers = list(stickers)
    if not stickers:
        raise ValueError("No stickers provided")
    # WhatsApp requires at least 3 stickers; pad by repeating the last one.
    while len(stickers) < 3:
        stickers.append(stickers[-1])
    stickers = stickers[:30]

    emojis = emojis or DEFAULT_EMOJIS
    identifier = uuid.uuid4().hex[:12]

    files: dict[str, bytes] = {}
    sticker_entries: list[dict] = []
    for i, data in enumerate(stickers, 1):
        fname = f"{i:02d}.webp"
        files[fname] = data
        sticker_entries.append({"image_file": fname, "emojis": emojis})
    files["tray.png"] = tray_png

    contents = {
        "android_play_store_link": "",
        "ios_app_store_link": "",
        "sticker_packs": [
            {
                "identifier": identifier,
                "name": name,
                "publisher": publisher,
                "tray_image_file": "tray.png",
                "image_data_version": "1",
                "avoid_cache": False,
                "publisher_email": "",
                "publisher_website": "",
                "privacy_policy_website": "",
                "license_agreement_website": "",
                "animated_sticker_pack": animated,
                "stickers": sticker_entries,
            }
        ],
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("contents.json", json.dumps(contents, indent=2, ensure_ascii=False))
        for fname, data in files.items():
            z.writestr(fname, data)
    return buf.getvalue(), contents
