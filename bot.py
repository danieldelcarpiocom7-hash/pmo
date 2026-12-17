
import os
from pathlib import Path
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_CHAT_ID", "0"))

MUESTRAS = Path("videos/muestras")
COMPLETOS = Path("videos/completos")


def obtener_videos():
    return sorted(
        p for p in MUESTRAS.iterdir()
        if p.is_file() and p.suffix.lower() in [".mp4", ".mov", ".mkv"]
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    archivos = obtener_videos()

    if not archivos:
        await update.message.reply_text("No hay muestras disponibles.")
        return

    context.bot_data["videos"] = archivos

    await update.message.reply_text(
        f"Bienvenido a Videos VIP. Hay {len(archivos)} videos disponibles."
    )

    for indice, archivo in enumerate(archivos):
        teclado = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "Solicitar video completo",
                callback_data=f"solicitar:{indice}"
            )
        ]])

        with open(archivo, "rb") as video:
            await context.bot.send_video(
                chat_id=update.effective_chat.id,
                video=video,
                caption=f"Video {indice + 1}",
                reply_markup=teclado
            )


async def botones(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    accion, identificador = query.data.split(":", 1)
    indice = int(identificador)

    archivos = context.bot_data.get("videos", [])

    if indice < 0 or indice >= len(archivos):
        await query.message.reply_text("Catálogo actualizado. Envía /start.")
        return

    nombre = archivos[indice].name
    original = COMPLETOS / nombre

    if not original.is_file():
        await query.message.reply_text("Video completo no disponible.")
        return

    usuario = query.from_user

    teclado = InlineKeyboardMarkup([[
        InlineKeyboardButton(
            "Aprobar",
            callback_data=f"aprobar:{usuario.id}:{indice}"
        ),
        InlineKeyboardButton(
            "Rechazar",
            callback_data=f"rechazar:{usuario.id}:{indice}"
        )
    ]])

    await context.bot.send_message(
        chat_id=ADMIN_ID,
        text=f"Nueva solicitud\nUsuario: {usuario.id}\nVideo: {indice + 1}",
        reply_markup=teclado
    )

    await query.message.reply_text(
        "Solicitud enviada. Espera la respuesta."
    )


async def administrar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        await query.message.reply_text("No tienes permiso.")
        return

    accion, usuario_id, identificador = query.data.split(":")
    usuario_id = int(usuario_id)
    indice = int(identificador)

    if accion == "rechazar":
        await context.bot.send_message(
            chat_id=usuario_id,
            text="Tu solicitud no fue aprobada."
        )
        await query.edit_message_text("Solicitud rechazada.")
        return

    await query.edit_message_text(
        "Solicitud aprobada. Verifica el pago antes de entregar el video."
    )


def main():
    if not TOKEN or not ADMIN_ID:
        raise RuntimeError("Revisa BOT_TOKEN y ADMIN_CHAT_ID en .env")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(
        administrar, pattern=r"^(aprobar|rechazar):"
    ))
    app.add_handler(CallbackQueryHandler(
        botones, pattern=r"^solicitar:"
    ))

    print("Bot de catálogo iniciado.")
    app.run_polling()


if __name__ == "__main__":
    main()

