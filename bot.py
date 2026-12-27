"""Sozionik-Test als Telegram-Bot.

Starten:
    TELEGRAM_BOT_TOKEN=123456:ABC... python3 bot.py

Der Token steht NUR in der Umgebungsvariable, nie im Code.
Es gibt keine Datenbank und keine Dateien: Antworten und der eigene Typ
liegen nur im Arbeitsspeicher der laufenden Sitzung und sind nach einem
Neustart weg.
"""

import io
import logging
import os
import sys
import threading
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer

from PIL import Image, ImageDraw
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.error import InvalidToken
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

import assets
import sozionik

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.WARNING)
log = logging.getLogger("sozionik-bot")

BEGRUESSUNG = (
    "Hallo! Hier ist der Sozionik-Test.\n\n"
    "{anzahl} Fragen, jede mit vier Antworten. Dauert etwa fünf Minuten.\n"
    "Am Ende bekommst du deinen Typ mit Tier, Quadra, Stärken und Schwächen, "
    "dazu Dual und Konflikt.\n\n"
    "Danach: /typen zeigt alle 16 Typen, /dual den Vergleich mit einem anderen Typ.\n\n"
    "Ich speichere nichts: nach dem Ergebnis oder einem Neustart ist alles weg."
).format(anzahl=sozionik.question_count())

HILFE = (
    "/start – Test beginnen\n"
    "/erneut – von vorne anfangen\n"
    "/abbrechen – aufhören\n"
    "/typen – alle 16 Typen mit Tieren\n"
    "/dual – Beziehung zu einem anderen Typ\n"
    "/hilfe – diese Übersicht"
)


# ---------------------------------------------------------------------------
# Teilen-Karte: ein fertiges Bild mit Typ, Tier und Quadra
# ---------------------------------------------------------------------------

KARTE_BREITE = 1080
KARTE_HOEHE = 1440
KARTE_FOTO = 720
KARTE_RAND = 80

SAND = (245, 241, 232)
INK = (27, 27, 25)
TEAL = (15, 61, 58)
GRAU = (120, 117, 108)
LINIE = (210, 203, 188)


def umbrechen(zeichner, text, schriftart, breite):
    """Bricht Text so um, dass er in die verfuegbare Breite passt."""
    zeilen = []
    aktuell = ""
    for wort in text.split():
        probe = (aktuell + " " + wort).strip()
        if zeichner.textlength(probe, font=schriftart) <= breite or not aktuell:
            aktuell = probe
        else:
            zeilen.append(aktuell)
            aktuell = wort
    if aktuell:
        zeilen.append(aktuell)
    return zeilen


def baue_karte(code):
    """Baut die Teilen-Karte im Speicher und gibt JPEG-Bytes zurueck."""
    info = sozionik.kurzinfo(code)

    tier = Image.open(io.BytesIO(assets.bild(code))).convert("RGB")
    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), SAND)
    karte.paste(tier.resize((KARTE_BREITE, KARTE_FOTO), Image.LANCZOS), (0, 0))

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 758), "SOZIONIK", font=assets.schrift(26, fett=True), fill=TEAL)
    zeichner.text((KARTE_RAND, 800), "%s · %s" % (info["code"], info["rolle"]),
                  font=assets.schrift(70, fett=True), fill=INK)
    zeichner.text((KARTE_RAND, 896), info["tier"], font=assets.schrift(48), fill=INK)
    zeichner.text((KARTE_RAND, 962), "Quadra %s · Dual %s · Konflikt %s"
                  % (info["quadra"], info["dual"], info["konflikt"]),
                  font=assets.schrift(28), fill=GRAU)

    zeichner.line([(KARTE_RAND, 1024), (KARTE_BREITE - KARTE_RAND, 1024)], fill=LINIE, width=2)

    zeichner.text((KARTE_RAND, 1050), "STÄRKEN", font=assets.schrift(22, fett=True), fill=TEAL)
    staerken_schrift = assets.schrift(34)
    y = 1086
    for zeile in umbrechen(zeichner, info["staerken"], staerken_schrift, innen)[:2]:
        zeichner.text((KARTE_RAND, y), zeile, font=staerken_schrift, fill=INK)
        y += 44

    zeichner.line([(KARTE_RAND, 1226), (KARTE_BREITE - KARTE_RAND, 1226)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 1250), "Nur zur Unterhaltung und Selbstreflexion.",
                  font=assets.schrift(28), fill=GRAU)
    zeichner.text((KARTE_RAND, 1288), "Keine Diagnose.", font=assets.schrift(28), fill=GRAU)
    zeichner.text((KARTE_RAND, 1352), "t.me/SozionikBot", font=assets.schrift(28, fett=True), fill=TEAL)

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()


def antwort_tastatur(index):
    """Vier Antworten untereinander, jede ein Knopf."""
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(label, callback_data="a:%d:%d" % (index, position))]
            for position, label in enumerate(sozionik.ANSWER_LABELS)
        ]
    )


def typen_tastatur(praefix):
    """Alle 16 Typen als Knöpfe, vier pro Reihe."""
    codes = list(sozionik.TYPES)
    reihen = []
    for i in range(0, len(codes), 4):
        reihen.append([
            InlineKeyboardButton(code, callback_data="%s:%s" % (praefix, code))
            for code in codes[i:i + 4]
        ])
    return InlineKeyboardMarkup(reihen)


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
    tastatur = antwort_tastatur(index)
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=tastatur)
    else:
        await update.message.reply_text(text, reply_markup=tastatur)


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


async def typen(update, context):
    await update.effective_message.reply_text(
        sozionik.typen_uebersicht(),
        parse_mode="HTML",
        reply_markup=typen_tastatur("t"),
    )


async def dual(update, context):
    eigene = context.user_data.get("mein_typ")
    argumente = context.args or []

    if argumente:
        partner = argumente[0].strip().upper()
        if partner not in sozionik.TYPES:
            await update.effective_message.reply_text(
                "Den Typ kenne ich nicht. Erlaubt sind: %s" % ", ".join(sozionik.TYPES)
            )
            return
        if eigene:
            await update.effective_message.reply_text(
                sozionik.build_dual_text(eigene, partner), parse_mode="HTML"
            )
        else:
            context.user_data["partner"] = partner
            await update.effective_message.reply_text(
                "Welcher ist dein Typ?",
                reply_markup=typen_tastatur("d1"),
            )
        return

    if eigene:
        await update.effective_message.reply_text(
            "Welcher Typ ist der andere?",
            reply_markup=typen_tastatur("d2"),
        )
    else:
        await update.effective_message.reply_text(
            "Welcher ist dein Typ?",
            reply_markup=typen_tastatur("d1"),
        )


async def antwort(update, context):
    query = update.callback_query
    answers = context.user_data.get("answers")

    if answers is None:
        await query.answer("Bitte mit /start beginnen.", show_alert=True)
        return

    teile = (query.data or "").split(":")
    if len(teile) != 3:
        await query.answer("Bitte mit /start beginnen.", show_alert=True)
        return
    try:
        index, position = int(teile[1]), int(teile[2])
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
            "Fertig! Alle %d Fragen sind beantwortet." % sozionik.question_count()
        )
    except Exception:  # Nachricht zu alt oder unveraendert: nicht schlimm
        pass

    knopf = InlineKeyboardMarkup(
        [[InlineKeyboardButton("Karte zum Weiterleiten", callback_data="k:%s" % code)]]
    )
    chat = update.effective_chat.id

    if len(text) <= 1000:
        await context.bot.send_photo(
            chat_id=chat,
            photo=io.BytesIO(assets.bild(code)),
            caption=text,
            parse_mode="HTML",
            reply_markup=knopf,
        )
    else:
        await context.bot.send_photo(
            chat_id=chat,
            photo=io.BytesIO(assets.bild(code)),
            caption="<b>%s – %s</b> · %s" % (code, sozionik.TYPES[code]["rolle"], sozionik.TYPES[code]["tier"]),
            parse_mode="HTML",
        )
        await context.bot.send_message(
            chat_id=chat, text=text, parse_mode="HTML", reply_markup=knopf
        )

    # Nur im Arbeitsspeicher, damit /dual den eigenen Typ kennt. Kein Speichern.
    context.user_data["mein_typ"] = code
    context.user_data.pop("answers", None)


async def typ_zeigen(update, context, code):
    query = update.callback_query
    await query.answer()
    if code == "alle":
        await query.edit_message_text(
            sozionik.typen_uebersicht(),
            parse_mode="HTML",
            reply_markup=typen_tastatur("t"),
        )
        return
    await query.edit_message_text(
        sozionik.build_type_text(code),
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("Karte", callback_data="k:%s" % code),
            InlineKeyboardButton("◀ Alle Typen", callback_data="t:alle"),
        ]]),
    )


async def dual_zeigen(update, context, eigene, partner):
    await update.callback_query.edit_message_text(
        sozionik.build_dual_text(eigene, partner), parse_mode="HTML"
    )


async def karte_senden(update, context, code):
    query = update.callback_query
    await query.answer("Karte wird gebaut …")
    daten = baue_karte(code)
    typ = sozionik.TYPES[code]
    await context.bot.send_photo(
        chat_id=update.effective_chat.id,
        photo=io.BytesIO(daten),
        caption="<b>%s – %s</b> · %s\nZum Weiterleiten einfach diese Nachricht weiterleiten."
                % (code, typ["rolle"], typ["tier"]),
        parse_mode="HTML",
    )


async def callback(update, context):
    query = update.callback_query
    daten = query.data or ""
    art, _, wert = daten.partition(":")

    if art == "a":
        await antwort(update, context)
    elif art == "t":
        await typ_zeigen(update, context, wert)
    elif art == "k":
        if wert in sozionik.TYPES:
            await karte_senden(update, context, wert)
        else:
            await query.answer()
    elif art == "d1":
        if wert not in sozionik.TYPES:
            await query.answer()
            return
        context.user_data["mein_typ"] = wert
        partner = context.user_data.get("partner")
        if partner:
            context.user_data.pop("partner", None)
            await dual_zeigen(update, context, wert, partner)
        else:
            await query.answer()
            await query.edit_message_text(
                "Dein Typ: %s. Und welcher ist der andere?" % wert,
                reply_markup=typen_tastatur("d2"),
            )
    elif art == "d2":
        eigene = context.user_data.get("mein_typ")
        if not eigene or wert not in sozionik.TYPES:
            await query.answer("Bitte zuerst /dual.", show_alert=True)
            return
        await dual_zeigen(update, context, eigene, wert)
    else:
        await query.answer()


def meldung(text):
    """Meldung ins Log, sofort sichtbar (Render zeigt stdout/stderr im Log)."""
    print(text, flush=True)


def health_server_starten():
    """Kleiner HTTP-Server, damit der Bot bei Render als Web Service laeuft.

    Render verlangt einen offenen Port, sonst gilt der Deploy als gescheitert.
    Der Server antwortet nur mit "ok" und speichert nichts.
    Lokal (ohne PORT) startet er gar nicht.
    """
    port = os.environ.get("PORT")
    if not port:
        meldung("Kein PORT gesetzt: Health-Server aus (das ist lokal richtig so).")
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

    try:
        server = HTTPServer(("0.0.0.0", int(port)), Handler)
    except OSError as fehler:
        meldung("FEHLER: Port %s laesst sich nicht oeffnen: %s" % (port, fehler))
        raise SystemExit(3)

    threading.Thread(target=server.serve_forever, daemon=True).start()
    meldung("Health-Server offen auf Port %s" % port)


def main():
    meldung("=== Sozionik-Bot startet ===")
    meldung("Python %s" % sys.version.split()[0])
    meldung("Arbeitsordner: %s" % os.getcwd())
    meldung("PORT: %s" % os.environ.get("PORT", "(nicht gesetzt)"))

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        meldung("FEHLER: Kein Token gefunden.")
        meldung("Bitte die Umgebungsvariable TELEGRAM_BOT_TOKEN setzen "
                "(Render: Environment -> Add Environment Variable).")
        raise SystemExit(2)
    meldung("Token gefunden: %d Zeichen, beginnt mit %s..." % (len(token), token[:4]))
    if len(token) < 20 or ":" not in token:
        meldung("WARNUNG: Der Token sieht nicht aus wie ein BotFather-Token "
                "(Form: 1234567890:AAE...). Bitte pruefen.")

    health_server_starten()

    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("erneut", erneut))
    app.add_handler(CommandHandler("abbrechen", abbrechen))
    app.add_handler(CommandHandler("hilfe", hilfe))
    app.add_handler(CommandHandler("typen", typen))
    app.add_handler(CommandHandler("dual", dual))
    app.add_handler(CallbackQueryHandler(callback))

    meldung("Bot laeuft. Beenden mit Strg+C.")
    try:
        app.run_polling(timeout=30, poll_interval=1.0)
    except InvalidToken:
        meldung("FEHLER: Telegram lehnt den Token ab (InvalidToken).")
        meldung("Der Token ist falsch, abgeschnitten oder wurde in BotFather "
                "widerrufen. In Render unter Environment neu eintragen.")
        raise SystemExit(4)
    except Exception:
        meldung("FEHLER beim Start. Vollstaendiger Fehler folgt:")
        traceback.print_exc()
        raise SystemExit(5)


if __name__ == "__main__":
    main()
