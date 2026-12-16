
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


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    archivos = sorted(
        p for p in MUESTRAS.glob("*")
        if p.suffix.lower() in [".mp4", ".mov", ".mkv"]
    )

    if not archivos:
        await update.message.reply_text("No hay muestras disponibles.")
        return

    await update.message.reply_text(
        f"Bienvenido al catálogo. Hay {len(archivos)} videos disponibles."
    )

    for archivo in archivos:
        teclado = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "Solicitar video completo",
                callback_data=f"solicitar:{archivo.name}"
            )
        ]])

        with open(archivo, "rb") as video:
            await context.bot.send_video(
                chat_id=update.effective_chat.id,
                video=video,
                caption=archivo.stem.replace("_", " "),
                reply_markup=teclado
            )


async def prueba(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("No tienes permiso.")
        return

    teclado = InlineKeyboardMarkup([[
        InlineKeyboardButton("Aprobar", callback_data="prueba"),
        InlineKeyboardButton("Rechazar", callback_data="prueba")
    ]])

    await update.message.reply_text(
        "Prueba de botones:",
        reply_markup=teclado
    )


async def botones(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if not query.data.startswith("solicitar:"):
        return

    nombre = query.data.split(":", 1)[1]
    original = COMPLETOS / nombre

    if not original.is_file():
        await query.message.reply_text(
            "Este video no está disponible."
        )
        return

    usuario = query.from_user

    if ADMIN_ID:
        teclado = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "Aprobar",
                callback_data=f"aprobar:{usuario.id}:{nombre}"
            ),
            InlineKeyboardButton(
                "Rechazar",
                callback_data=f"rechazar:{usuario.id}:{nombre}"
            )
        ]])

        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                f"Nueva solicitud de @{usuario.username or 'usuario'}\n"
                f"ID: {usuario.id}\n"
                f"Video: {nombre}"
            ),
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

    if query.data == "prueba":
        await query.edit_message_text("Los botones funcionan correctamente.")
        return

    accion, usuario_id, nombre = query.data.split(":", 2)
    usuario_id = int(usuario_id)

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
    if not TOKEN:
        raise RuntimeError("Falta BOT_TOKEN en .env")

    if not ADMIN_ID:
        raise RuntimeError("Falta ADMIN_CHAT_ID en .env")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("prueba", prueba))

    app.add_handler(CallbackQueryHandler(
        administrar,
        pattern=r"^(aprobar|rechazar|prueba)"
    ))

    app.add_handler(CallbackQueryHandler(
        botones,
        pattern=r"^solicitar:"
    ))

    print("Bot de catálogo iniciado.")
    app.run_polling()


if __name__ == "__main__":
    main()
