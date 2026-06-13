"""FastAPI service: web UI + conversion endpoints."""

from __future__ import annotations

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, Response

from app.api.ui import INDEX_HTML
from app.engine.convert import convert_sticker, make_tray_icon
from app.engine.pack import build_whatsapp_pack
from app.engine.sources import fetch_url
from app.engine.specs import SPECS

app = FastAPI(title="StickerForge", version="0.1.0")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return INDEX_HTML


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "targets": list(SPECS)}


async def _get_input(file: UploadFile | None, url: str) -> tuple[bytes, str]:
    if file is not None:
        return await file.read(), (file.filename or "upload")
    if url:
        try:
            return fetch_url(url)
        except Exception as exc:  # noqa: BLE001 - surface fetch errors to client
            raise HTTPException(400, f"Fetch failed: {exc}") from exc
    raise HTTPException(400, "Provide a file or a url")


@app.post("/convert")
async def convert(
    target: str = Form("whatsapp"),
    url: str = Form(""),
    file: UploadFile | None = File(None),
) -> Response:
    data, filename = await _get_input(file, url)
    try:
        res = convert_sticker(data, target=target, filename=filename)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, str(exc)) from exc
    return Response(
        res.data,
        media_type="image/webp",
        headers={
            "Content-Disposition": 'attachment; filename="sticker.webp"',
            "X-Animated": str(res.animated),
            "X-Bytes": str(res.bytes_size),
        },
    )


@app.post("/pack")
async def pack(
    target: str = Form("whatsapp"),
    name: str = Form("My pack"),
    publisher: str = Form("StickerForge"),
    url: str = Form(""),
    file: UploadFile | None = File(None),
) -> Response:
    data, filename = await _get_input(file, url)
    try:
        res = convert_sticker(data, target=target, filename=filename)
        tray = make_tray_icon(data, filename=filename)
        zip_bytes, _ = build_whatsapp_pack(
            [res.data], tray, name=name, publisher=publisher, animated=res.animated
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, str(exc)) from exc
    return Response(
        zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="whatsapp_pack.zip"'},
    )
