"""Smoke test for the FastAPI service using the in-process test client.

Run from project root: python -m tests.api_smoke
"""

from __future__ import annotations

import io
import os

from fastapi.testclient import TestClient

from app.api.main import app
from tests.make_sample import make_animated, make_static

OUT = os.path.join(os.path.dirname(__file__), "out")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    static_in = os.path.join(OUT, "sample_static.png")
    anim_in = os.path.join(OUT, "sample_anim.gif")
    make_static(static_in)
    make_animated(anim_in)

    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200, health.text
    print(f"  OK GET /health -> {health.json()}")

    with open(anim_in, "rb") as f:
        r = client.post(
            "/convert",
            data={"target": "whatsapp"},
            files={"file": ("sample_anim.gif", f, "image/gif")},
        )
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "image/webp"
    print(
        f"  OK POST /convert -> {len(r.content)} o, "
        f"animated={r.headers.get('x-animated')}"
    )

    with open(static_in, "rb") as f:
        r = client.post(
            "/pack",
            data={"target": "whatsapp", "name": "Test TikTok"},
            files={"file": ("sample_static.png", f, "image/png")},
        )
    assert r.status_code == 200, r.text
    assert r.headers["content-type"] == "application/zip"
    print(f"  OK POST /pack -> {len(r.content)} o (.zip)")

    r = client.post("/convert", data={"target": "whatsapp"})
    assert r.status_code == 400, "expected 400 with no input"
    print(f"  OK POST /convert sans entrée -> {r.status_code} (rejet attendu)")

    print("\nAPI OK.")


if __name__ == "__main__":
    main()
