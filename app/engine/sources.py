"""Fetch sticker media from a URL (direct media or GIPHY/Tenor link).

For closed platforms (TikTok/Instagram/Snapchat) there is no API; the
realistic legal path is the GIPHY/Tenor content that backs them, or a
direct media URL the user already has.
"""

from __future__ import annotations

import os
import re

import httpx

GIPHY_API_KEY = os.environ.get("GIPHY_API_KEY")
TENOR_API_KEY = os.environ.get("TENOR_API_KEY")

_DIRECT_RE = re.compile(r"\.(gif|webp|png|jpe?g|mp4|webm|mov)(\?|$)", re.I)
_GIPHY_RE = re.compile(r"giphy\.com/(?:gifs|stickers)/(?:.*-)?([A-Za-z0-9]+)/?$")
_UA = {"User-Agent": "Mozilla/5.0 (StickerForge)"}


def _resolve(url: str) -> tuple[str, str]:
    """Map a page/share URL to a downloadable media URL + filename."""
    if _DIRECT_RE.search(url):
        return url, os.path.basename(url.split("?")[0]) or "download.bin"

    m = _GIPHY_RE.search(url)
    if m:
        gid = m.group(1)
        return f"https://media.giphy.com/media/{gid}/giphy.gif", f"{gid}.gif"

    # Tenor share links generally need the API; surface a clear hint.
    if "tenor.com" in url and not TENOR_API_KEY:
        raise ValueError(
            "Tenor page links need TENOR_API_KEY, or paste a direct media URL "
            "(ending in .gif/.mp4/.webp)."
        )
    return url, "download.bin"


def fetch_url(url: str) -> tuple[bytes, str]:
    """Download media; return (bytes, suggested_filename)."""
    media_url, fname = _resolve(url)
    with httpx.Client(follow_redirects=True, timeout=30.0) as client:
        resp = client.get(media_url, headers=_UA)
        resp.raise_for_status()
        return resp.content, fname
