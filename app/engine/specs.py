"""Per-platform sticker specifications.

These encode the hard constraints each target imposes so the encoder knows
what to aim for (output dimensions, file-size ceilings, animation limits).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StickerSpec:
    name: str
    size: int = 512                 # output is a size x size square canvas
    fmt: str = "WEBP"
    max_static_bytes: int = 100_000     # static sticker ceiling
    max_animated_bytes: int = 500_000   # animated sticker ceiling
    tray_size: int = 96                 # tray/preview icon side
    max_tray_bytes: int = 50_000
    max_duration_ms: int = 10_000       # total animation length cap
    min_frame_ms: int = 8               # minimum per-frame duration


# WhatsApp: github.com/WhatsApp/stickers — 512x512 WebP, static <=100KB,
# animated <=500KB, tray icon 96x96 PNG <=50KB, 3..30 stickers per pack.
WHATSAPP = StickerSpec(
    name="whatsapp",
    size=512,
    max_static_bytes=100_000,
    max_animated_bytes=500_000,
    tray_size=96,
    max_tray_bytes=50_000,
    max_duration_ms=10_000,
    min_frame_ms=8,
)

# Telegram: one side must be 512px; static .webp <=512KB.
TELEGRAM = StickerSpec(
    name="telegram",
    size=512,
    max_static_bytes=512_000,
    max_animated_bytes=256_000,
    tray_size=100,
    max_tray_bytes=50_000,
    max_duration_ms=3_000,
    min_frame_ms=8,
)

SPECS: dict[str, StickerSpec] = {
    "whatsapp": WHATSAPP,
    "telegram": TELEGRAM,
}


def get_spec(name: str) -> StickerSpec:
    key = (name or "").lower().strip()
    if key not in SPECS:
        raise ValueError(f"Unknown target '{name}'. Available: {', '.join(SPECS)}")
    return SPECS[key]
