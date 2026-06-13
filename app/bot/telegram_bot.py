"""Optional Telegram bot front-end. Run: python -m app.bot.telegram_bot

Acts as a universal hub: send it a photo / GIF / sticker and it replies with
a converted sticker file. Requires TELEGRAM_BOT_TOKEN.
"""

from __future__ import annotations

import io
import os

from app.engine.convert import convert_sticker


def run() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN to run the bot.")

    from telegram import Update
    from telegram.ext import (
        Application,
        CommandHandler,
        ContextTypes,
        MessageHandler,
        filters,
    )

    target = os.environ.get("BOT_TARGET", "whatsapp")

    async def start(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
        await update.message.reply_text(
            "Envoie-moi une image, un GIF, une video ou un sticker, "
            "je te renvoie un sticker pret a l'emploi."
        )

    async def handle_media(update: Update, _ctx: ContextTypes.DEFAULT_TYPE) -> None:
        msg = update.message
        tgfile = None
        fname = "input"
        if msg.photo:
            tgfile, fname = await msg.photo[-1].get_file(), "photo.jpg"
        elif msg.sticker:
            tgfile, fname = await msg.sticker.get_file(), "sticker.webp"
        elif msg.animation:
            tgfile, fname = await msg.animation.get_file(), "anim.gif"
        elif msg.document:
            tgfile = await msg.document.get_file()
            fname = msg.document.file_name or "document"
        if tgfile is None:
            await msg.reply_text("Format non reconnu.")
            return

        buf = io.BytesIO()
        await tgfile.download_to_memory(buf)
        try:
            res = convert_sticker(buf.getvalue(), target=target, filename=fname)
        except Exception as exc:  # noqa: BLE001
            await msg.reply_text(f"Erreur: {exc}")
            return

        out = io.BytesIO(res.data)
        out.name = "sticker.webp"
        kind = "anime" if res.animated else "statique"
        await msg.reply_document(
            document=out,
            filename="sticker.webp",
            caption=f"{res.target} - {res.width}x{res.height} - {res.bytes_size} o - {kind}",
        )

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(
            filters.PHOTO
            | filters.Sticker.ALL
            | filters.ANIMATION
            | filters.Document.ALL,
            handle_media,
        )
    )
    app.run_polling()


if __name__ == "__main__":
    run()
