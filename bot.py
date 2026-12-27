"""Sozionik-Test als Telegram-Bot.

Starten:
    TELEGRAM_BOT_TOKEN=123456:ABC... python3 bot.py

Der Token steht NUR in der Umgebungsvariable, nie im Code.
Es gibt keine Datenbank und keine Dateien: die Antworten liegen nur im
Arbeitsspeicher der laufenden Sitzung und sind nach einem Neustart weg.
"""

import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

import sozionik

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.WARNING)
log = logging.getLogger("sozionik-bot")

BEGRUESSUNG = (
    "Hallo! Hier ist der Sozionik-Test.\n\n"
    "{anzahl} Fragen, jede mit vier Antworten. Dauert etwa fünf Minuten.\n"
    "Am Ende bekommst du deinen Typ mit Tier, Quadra, Stärken und Schwächen, "
    "dazu Dual und Konflikt.\n\n"
    "Ich speichere nichts: nach dem Ergebnis oder einem Neustart ist alles weg."
).format(anzahl=sozionik.question_count())

HILFE = (
    "/start – Test beginnen\n"
    "/erneut – von vorne anfangen\n"
    "/abbrechen – aufhören\n"
    "/hilfe – diese Übersicht"
)


def tastatur(index):
    """Vier Antworten untereinander, jede ein Knopf."""
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(label, callback_data=f"{index}:{position}")]
            for position, label in enumerate(sozionik.ANSWER_LABELS)
        ]
    )


def frage_text(index):
    return "Frage {nummer} von {anzahl}\n\n{frage}".format(
        nummer=index + 1,
        anzahl=sozionik.question_count(),
        frage=sozionik.QUESTIONS[index][0],
    )


def naechste_frage(answers):
    for index in range(sozionik.question_count()):
        if index not in answers:
            return index
    return None


async def frage_schicken(update, context, index):
    text = frage_text(index)
    markup = tastatur(index)
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)


async def start(update, context):
    context.user_data["answers"] = {}
    await update.effective_message.reply_text(BEGRUESSUNG)
    await frage_schicken(update, context, 0)


async def erneut(update, context):
    context.user_data["answers"] = {}
    await update.effective_message.reply_text("Alles klar, wir fangen von vorne an.")
    await frage_schicken(update, context, 0)


async def abbrechen(update, context):
    context.user_data.pop("answers", None)
    await update.effective_message.reply_text(
        "Abgebrochen. Mit /start geht es wieder los."
    )


async def hilfe(update, context):
    await update.effective_message.reply_text(HILFE)


async def antwort(update, context):
    query = update.callback_query
    answers = context.user_data.get("answers")

    if answers is None:
        await query.answer("Bitte mit /start beginnen.", show_alert=True)
        return

    try:
        index_teil, position_teil = (query.data or "").split(":")
        index, position = int(index_teil), int(position_teil)
    except ValueError:
        await query.answer("Bitte mit /start beginnen.", show_alert=True)
        return

    if not (0 <= index < sozionik.question_count()) or not (
        0 <= position < len(sozionik.ANSWER_VALUES)
    ):
        await query.answer("Bitte mit /start beginnen.", show_alert=True)
        return

    if index in answers:
        await query.answer("Diese Frage ist schon beantwortet.")
        return

    answers[index] = sozionik.ANSWER_VALUES[position]
    await query.answer()

    if len(answers) >= sozionik.question_count():
        await ergebnis(update, context)
    else:
        await frage_schicken(update, context, naechste_frage(answers))


async def ergebnis(update, context):
    answers = context.user_data.get("answers", {})
    code, detail = sozionik.evaluate(answers)
    text = sozionik.build_result_text(code, detail)

    try:
        await update.callback_query.edit_message_text(
            "Fertig! Alle {anzahl} Fragen sind beantwortet.".format(
                anzahl=sozionik.question_count()
            )
        )
    except Exception:  # Nachricht zu alt oder unveraendert: nicht schlimm
        pass

    await update.effective_chat.send_message(text, parse_mode="HTML")
    # Sitzung loeschen: nichts bleibt ueber das Ergebnis hinaus erhalten.
    context.user_data.pop("answers", None)


def health_server_starten():
    """Kleiner HTTP-Server, damit der Bot bei Render als Web Service laeuft.

    Render verlangt einen offenen Port. Der Server antwortet nur mit "ok"
    und speichert nichts. Lokal (ohne PORT) startet er gar nicht.
    """
    port = os.environ.get("PORT")
    if not port:
        return

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b"ok"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_HEAD(self):
            self.send_response(200)
            self.end_headers()

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("0.0.0.0", int(port)), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    log.warning("Health-Server laeuft auf Port %s", port)


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "Kein Token gefunden. Bitte die Umgebungsvariable TELEGRAM_BOT_TOKEN setzen."
        )

    health_server_starten()

    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("erneut", erneut))
    app.add_handler(CommandHandler("abbrechen", abbrechen))
    app.add_handler(CommandHandler("hilfe", hilfe))
    app.add_handler(CallbackQueryHandler(antwort))

    print("Bot laeuft. Beenden mit Strg+C.")
    app.run_polling(timeout=30, poll_interval=1.0)


if __name__ == "__main__":
    main()
