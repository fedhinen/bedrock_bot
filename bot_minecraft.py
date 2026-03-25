import logging
import os
import subprocess

import psutil
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
)

load_dotenv()

TOKEN = os.getenv("TOKEN")
USER_ID = int(os.getenv("USER_ID") or 0)
RUTA_SERVIDOR = os.getenv("RUTA_SERVIDOR")
RUTA_PLAYIT = os.getenv("RUTA_PLAYIT")

process_mc = None
proceso_playit = None

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)


async def has_auth(update: Update):
    if update.effective_user is None:
        return False

    if update.effective_user.id != USER_ID:
        return False

    return True


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return

    await update.message.reply_text(
        "🤖 Bot de Minecraft activo. Usa /encender, /apagar o /status."
    )


async def start_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global process_mc
    if update.message is None:
        return

    if not await has_auth(update):
        await update.message.reply_text(
            "No tienes permiso para controlar este servidor."
        )
        return

    if process_mc and process_mc.poll() is None:
        await update.message.reply_text("El servidor ya está en ejecución.")
        return

    try:
        server_directory = os.path.dirname(RUTA_SERVIDOR)
        process_mc = subprocess.Popen(
            RUTA_SERVIDOR,
            cwd=server_directory,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        await update.message.reply_text("🚀 ¡Servidor de Minecraft Bedrock iniciando!")
    except Exception as e:
        await update.message.reply_text(f"❌ Error al encender: {e}")


async def stop_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global process_mc
    if update.message is None:
        return

    if not await has_auth(update):
        await update.message.reply_text(
            "No tienes permiso para controlar este servidor."
        )
        return

    if not process_mc or process_mc.poll() is not None:
        await update.message.reply_text("El servidor no está en ejecución.")
        return

    process_mc.terminate()
    await update.message.reply_text("Servidor de Minecraft Bedrock detenido.")


async def status_server(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return

    if not await has_auth(update):
        await update.message.reply_text(
            "No tienes permiso para controlar este servidor."
        )
        return

    cpu = psutil.cpu_percent()
    ram = psutil.virtual_memory().percent

    status_sv = (
        "🟢 Online" if process_mc and process_mc.poll() is None else "🔴 Offline"
    )

    mensaje = (
        f"📊 **Estado del Sistema**\n"
        f"--- \n"
        f"Servidor: {status_sv}\n"
        f"Uso de CPU: {cpu}%\n"
        f"Uso de RAM: {ram}%"
    )
    await update.message.reply_text(mensaje, parse_mode="Markdown")


async def exec_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return

    if not await has_auth(update):
        await update.message.reply_text(
            "No tienes permiso para controlar este servidor."
        )
        return

    if not context.args:
        await update.message.reply_text("Debes proporcionar un comando para ejecutar.")
        return

    cmd_mc = " ".join(context.args)

    if not cmd_mc:
        await update.message.reply_text("Debes proporcionar un comando para ejecutar.")
        return

    if not process_mc or process_mc.poll() is not None:
        await update.message.reply_text("El servidor no está en ejecución.")
        return

    try:
        process_mc.stdin.write(cmd_mc + "\n")
        process_mc.stdin.flush()
        await update.message.reply_text(
            f"✅ Comando enviado a la consola: `{cmd_mc}`", parse_mode="Markdown"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Error al interactuar con la terminal: {e}")


async def playit_on(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global proceso_playit
    if update.message is None:
        return

    if not await has_auth(update):
        await update.message.reply_text(
            "No tienes permiso para controlar este servidor."
        )
        return

    if proceso_playit and proceso_playit.poll() is None:
        await update.message.reply_text("🌐 Playit ya está activo.")
    else:
        proceso_playit = subprocess.Popen([RUTA_PLAYIT, "--stdout", "start"])
        await update.message.reply_text("🌐 Tunnel Playit.gg iniciado.")


async def playit_off(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global proceso_playit
    if update.message is None:
        return

    if not await has_auth(update):
        await update.message.reply_text(
            "No tienes permiso para controlar este servidor."
        )
        return

    if proceso_playit and proceso_playit.poll() is None:
        proceso_playit.terminate()
        await update.message.reply_text("🌐 Tunnel Playit.gg detenido.")
    else:
        await update.message.reply_text("❓ Playit no está activo.")


async def help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message is None:
        return

    if not await has_auth(update):
        await update.message.reply_text(
            "No tienes permiso para controlar este servidor."
        )
        return

    await update.message.reply_text("""
    Comandos disponibles:
    - /mc_on: Iniciar el servidor
    - /mc_off: Detener el servidor
    - /status: Ver estado del servidor
    - /cmd: Ejecutar un comando en el servidor
    - /playit_on: Iniciar el tunnel Playit.gg
    - /playit_off: Detener el tunnel Playit.gg
    - /help: Mostrar esta ayuda
    """)


def main():
    if not TOKEN:
        print("TOKEN no está configurado.")
        return

    if not USER_ID:
        print("USER_ID no está configurado.")
        return

    if not RUTA_SERVIDOR:
        print("RUTA_SERVIDOR no está configurado.")
        return

    if not RUTA_PLAYIT:
        print("RUTA_PLAYIT no está configurado.")
        return

    application = ApplicationBuilder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("mc_on", start_server))
    application.add_handler(CommandHandler("mc_off", stop_server))
    application.add_handler(CommandHandler("status", status_server))
    application.add_handler(CommandHandler("cmd", exec_command))
    application.add_handler(CommandHandler("playit_on", playit_on))
    application.add_handler(CommandHandler("playit_off", playit_off))
    application.add_handler(CommandHandler("help", help))

    application.run_polling()


if __name__ == "__main__":
    main()
