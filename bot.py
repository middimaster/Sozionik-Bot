"""Sozionik-Test als Telegram-Bot.

Starten:
    TELEGRAM_BOT_TOKEN=123456:ABC... python3 bot.py

Der Token steht NUR in der Umgebungsvariable, nie im Code.
Es gibt keine Datenbank und keine Dateien: Antworten und der eigene Typ
liegen nur im Arbeitsspeicher der laufenden Sitzung und sind nach einem
Neustart weg.
"""

import asyncio
import datetime
import io
import json
import logging
import os
import sys
import threading
import traceback
import urllib.request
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
import texte

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.WARNING)
log = logging.getLogger("sozionik-bot")

SPRACHWAHL = "Sprache wählen · Выберите язык · Оберіть мову · Choose language"


def begruessung(sprache, pro_achse=None):
    return texte.ui(
        sprache,
        "begruessung",
        anzahl=sozionik.fragen_pro_lauf(pro_achse),
        pool=sozionik.question_count(),
    )


def sprache_von(context):
    """Gewaehlte Sprache der Sitzung, sonst Deutsch."""
    return context.user_data.get("sprache") or "de"


def sprache_tastatur():
    """Vier Sprachen als Knoepfe, zwei pro Reihe."""
    eintraege = list(texte.SPRACHEN.items())
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(name, callback_data="s:%s" % code)
         for code, name in eintraege[i:i + 2]]
        for i in range(0, len(eintraege), 2)
    ])


# ---------------------------------------------------------------------------
# Statistik: nur Zählung, keine Namen, keine Antworten, keine User-IDs
# ---------------------------------------------------------------------------

def kalenderwoche():
    jahr, woche, _ = datetime.date.today().isocalendar()
    return "%d-W%02d" % (jahr, woche)


def statistik_eingerichtet():
    return bool(os.environ.get("UPSTASH_REDIS_REST_URL", "").strip()
                and os.environ.get("UPSTASH_REDIS_REST_TOKEN", "").strip())


def upstash(befehle):
    """Schickt eine Liste Redis-Befehle an Upstash und gibt die Ergebnisse zurück."""
    url = os.environ["UPSTASH_REDIS_REST_URL"].strip().rstrip("/") + "/pipeline"
    daten = json.dumps(befehle).encode("utf-8")
    anfrage = urllib.request.Request(
        url,
        data=daten,
        method="POST",
        headers={
            "Authorization": "Bearer " + os.environ["UPSTASH_REDIS_REST_TOKEN"].strip(),
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(anfrage, timeout=8) as antwort:
        inhalt = json.loads(antwort.read().decode("utf-8"))
    return [eintrag.get("result") if isinstance(eintrag, dict) else None for eintrag in inhalt]


def statistik_schreiben(code):
    """Zählt einen abgeschlossenen Test: Typ, Gesamtzahl, Kalenderwoche. Sonst nichts."""
    if not statistik_eingerichtet():
        return
    try:
        upstash([
            ["INCR", "sozionik:gesamt"],
            ["HINCRBY", "sozionik:typen", code, 1],
            ["INCR", "sozionik:woche:" + kalenderwoche()],
        ])
    except Exception as fehler:
        log.warning("Statistik nicht geschrieben: %s", fehler)


def statistik_lesen():
    gesamt, woche, typen = upstash([
        ["GET", "sozionik:gesamt"],
        ["GET", "sozionik:woche:" + kalenderwoche()],
        ["HGETALL", "sozionik:typen"],
    ])
    verteilung = {}
    if isinstance(typen, dict):
        verteilung = {str(schluessel): int(wert) for schluessel, wert in typen.items()}
    elif isinstance(typen, list):
        for i in range(0, len(typen) - 1, 2):
            verteilung[str(typen[i])] = int(typen[i + 1])
    return int(gesamt or 0), int(woche or 0), verteilung


def typ_schluessel(user_id):
    return "sozionik:typ:%s" % user_id


def typ_speichern(user_id, code):
    """Nur der Typ, damit /dual ihn kennt. Kein Name, keine Antworten."""
    if not statistik_eingerichtet():
        return False
    try:
        upstash([["SET", typ_schluessel(user_id), code]])
        return True
    except Exception as fehler:
        log.warning("Typ nicht gespeichert: %s", fehler)
        return False


def typ_lesen(user_id):
    if not statistik_eingerichtet():
        return None
    try:
        antwort = upstash([["GET", typ_schluessel(user_id)]])
        wert = antwort[0] if antwort else None
        return wert if wert in sozionik.TYPES else None
    except Exception as fehler:
        log.warning("Typ nicht gelesen: %s", fehler)
        return None


def typ_loeschen(user_id):
    if not statistik_eingerichtet():
        return False
    try:
        upstash([["DEL", typ_schluessel(user_id)]])
        return True
    except Exception as fehler:
        log.warning("Typ nicht geloescht: %s", fehler)
        return False


def ist_admin(update):
    admin = os.environ.get("ADMIN_ID", "").strip()
    if not admin:
        return False
    try:
        return str(update.effective_user.id) == admin
    except Exception:
        return False


async def stats(update, context):
    sprache = sprache_von(context)
    if not ist_admin(update):
        await update.effective_message.reply_text(texte.ui(sprache, "stats_verboten"))
        return
    if not statistik_eingerichtet():
        await update.effective_message.reply_text(
            texte.ui(sprache, "stats_nicht_eingerichtet")
        )
        return
    try:
        gesamt, woche, verteilung = await asyncio.to_thread(statistik_lesen)
    except Exception as fehler:
        log.warning("Statistik nicht gelesen: %s", fehler)
        await update.effective_message.reply_text(texte.ui(sprache, "stats_fehler"))
        return

    zeilen = [
        "<b>%s</b>" % texte.ui(sprache, "stats_titel"),
        texte.ui(sprache, "stats_gesamt", anzahl=gesamt),
        texte.ui(sprache, "stats_woche", kw=kalenderwoche().split("-W")[1], anzahl=woche),
        "",
    ]
    if verteilung:
        zeilen.append("<b>%s</b>" % texte.ui(sprache, "stats_typen"))
        for code, anzahl in sorted(verteilung.items(), key=lambda paar: (-paar[1], paar[0])):
            tier = texte.typ(sprache, code)["tier"] if code in sozionik.TYPES else ""
            zeilen.append("%s %s: %d" % (code, tier, anzahl))
    else:
        zeilen.append(texte.ui(sprache, "stats_leer"))
    zeilen += ["", "<i>%s</i>" % texte.ui(sprache, "stats_hinweis")]
    await update.effective_message.reply_text("\n".join(zeilen), parse_mode="HTML")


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


def passende_schrift(zeichner, text, groesse, breite, fett=False):
    """Kleinste Schriftgroesse ab `groesse` abwaerts, bei der der Text passt.

    Noetig, weil uebersetzte Rollen laenger sind als die deutschen
    (z.B. "LIE · Предприниматель").
    """
    while groesse > 20:
        schriftart = assets.schrift(groesse, fett=fett)
        if zeichner.textlength(text, font=schriftart) <= breite:
            return schriftart
        groesse -= 2
    return assets.schrift(20, fett=fett)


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


def baue_karte(code, sprache="de"):
    """Baut die Teilen-Karte im Speicher und gibt JPEG-Bytes zurueck."""
    info = texte.kurzinfo(code, sprache)

    tier = Image.open(io.BytesIO(assets.bild(code))).convert("RGB")
    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), SAND)
    karte.paste(tier.resize((KARTE_BREITE, KARTE_FOTO), Image.LANCZOS), (0, 0))

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 758), "SOZIONIK", font=assets.schrift(26, fett=True), fill=TEAL)

    rollenzeile = "%s · %s" % (info["code"], info["rolle"])
    zeichner.text((KARTE_RAND, 800), rollenzeile,
                  font=passende_schrift(zeichner, rollenzeile, 70, innen, fett=True), fill=INK)

    tierzeile = info["tier"]
    zeichner.text((KARTE_RAND, 896), tierzeile,
                  font=passende_schrift(zeichner, tierzeile, 48, innen), fill=INK)

    infozeile = "Quadra %s · Dual %s · Konflikt %s" % (
        info["quadra"], info["dual"], info["konflikt"])
    zeichner.text((KARTE_RAND, 962), infozeile,
                  font=passende_schrift(zeichner, infozeile, 28, innen), fill=GRAU)

    zeichner.line([(KARTE_RAND, 1024), (KARTE_BREITE - KARTE_RAND, 1024)], fill=LINIE, width=2)

    zeichner.text((KARTE_RAND, 1050), texte.ui(sprache, "karte_staerken"),
                  font=assets.schrift(22, fett=True), fill=TEAL)
    staerken_schrift = assets.schrift(32)
    y = 1084
    for zeile in umbrechen(zeichner, info["staerken"], staerken_schrift, innen)[:3]:
        zeichner.text((KARTE_RAND, y), zeile, font=staerken_schrift, fill=INK)
        y += 42

    zeichner.line([(KARTE_RAND, 1226), (KARTE_BREITE - KARTE_RAND, 1226)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 1250), texte.ui(sprache, "karte_disclaimer_1"),
                  font=assets.schrift(28), fill=GRAU)
    zeichner.text((KARTE_RAND, 1288), texte.ui(sprache, "karte_disclaimer_2"),
                  font=assets.schrift(28), fill=GRAU)
    zeichner.text((KARTE_RAND, 1352), "t.me/SozionikBot", font=assets.schrift(28, fett=True), fill=TEAL)

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()


def baue_dual_karte(a, b, sprache="de"):
    """Karte mit beiden Tieren und der Beziehung, zum Weiterleiten."""
    info = sozionik.beziehung(a, b)
    links = Image.open(io.BytesIO(assets.bild(a))).convert("RGB")
    rechts = Image.open(io.BytesIO(assets.bild(b))).convert("RGB")
    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), SAND)
    halb = KARTE_BREITE // 2
    karte.paste(links.resize((halb, KARTE_FOTO), Image.LANCZOS), (0, 0))
    karte.paste(rechts.resize((halb, KARTE_FOTO), Image.LANCZOS), (halb, 0))

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 758), "SOZIONIK", font=assets.schrift(26, fett=True), fill=TEAL)

    typ_a = texte.typ(sprache, a)
    typ_b = texte.typ(sprache, b)
    namenszeile = "%s %s + %s %s" % (a, typ_a["tier"], b, typ_b["tier"])
    zeichner.text((KARTE_RAND, 798), namenszeile,
                  font=passende_schrift(zeichner, namenszeile, 46, innen, fett=True), fill=INK)

    if info["dual"]:
        etikett = texte.ui(sprache, "relation_dual")
    elif info["konflikt"]:
        etikett = texte.ui(sprache, "relation_konflikt")
    elif info["gleich"]:
        etikett = texte.ui(sprache, "relation_gleich")
    else:
        etikett = ""
    if etikett:
        zeichner.text((KARTE_RAND, 872), etikett,
                      font=assets.schrift(56, fett=True), fill=TEAL)

    rollenzeile = "%s - %s" % (typ_a["rolle"], typ_b["rolle"])
    zeichner.text((KARTE_RAND, 950), rollenzeile,
                  font=passende_schrift(zeichner, rollenzeile, 32, innen), fill=GRAU)

    zeichner.line([(KARTE_RAND, 1030), (KARTE_BREITE - KARTE_RAND, 1030)], fill=LINIE, width=2)

    if info["dual"]:
        satz = texte.TEXTE[sprache]["relation"]["dual"]
    elif info["konflikt"]:
        satz = texte.TEXTE[sprache]["relation"]["konflikt"]
    elif info["gleich"]:
        satz = texte.TEXTE[sprache]["relation"]["gleich"]
    else:
        satz = texte.ui(sprache, "kein_dual")
    satz_schrift = assets.schrift(30)
    y = 1060
    for zeile in umbrechen(zeichner, satz, satz_schrift, innen)[:3]:
        zeichner.text((KARTE_RAND, y), zeile, font=satz_schrift, fill=INK)
        y += 42

    zeichner.line([(KARTE_RAND, 1226), (KARTE_BREITE - KARTE_RAND, 1226)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 1250), texte.ui(sprache, "karte_disclaimer_1"),
                  font=assets.schrift(28), fill=GRAU)
    zeichner.text((KARTE_RAND, 1288), texte.ui(sprache, "karte_disclaimer_2"),
                  font=assets.schrift(28), fill=GRAU)
    zeichner.text((KARTE_RAND, 1352), "t.me/SozionikBot",
                  font=assets.schrift(28, fett=True), fill=TEAL)

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()


def antwort_tastatur(index, sprache="de"):
    """Vier Antworten untereinander, jede ein Knopf."""
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton(label, callback_data="a:%d:%d" % (index, position))]
            for position, label in enumerate(texte.antworten(sprache))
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


def fortschritt(position, gesamt, sprache="de", breite=20):
    """Balken plus Zwischenmeldung, damit man sieht, wie weit man ist."""
    stand = int(round(breite * (position + 1) / float(gesamt)))
    stand = max(1, min(breite, stand))
    leiste = "\u2593" * stand + "\u2591" * (breite - stand)
    zeilen = ["%s  %d/%d" % (leiste, position + 1, gesamt)]
    if position + 1 == gesamt // 2:
        zeilen.append(texte.ui(sprache, "fortschritt_halbzeit"))
    elif gesamt - (position + 1) == 6:
        zeilen.append(texte.ui(sprache, "fortschritt_rest", anzahl=6))
    return "\n".join(zeilen)


def frage_text(position, fragen, sprache="de"):
    return "{kopf}\n{stand}\n\n{frage}".format(
        kopf=texte.ui(sprache, "frage_kopf", nummer=position + 1, anzahl=len(fragen)),
        stand=fortschritt(position, len(fragen), sprache),
        frage=texte.frage(sprache, fragen[position]),
    )


def naechste_frage(answers):
    for index in range(sozionik.question_count()):
        if index not in answers:
            return index
    return None


async def frage_schicken(update, context, position):
    fragen = context.user_data.get("fragen") or []
    sprache = sprache_von(context)
    text = frage_text(position, fragen, sprache)
    tastatur = antwort_tastatur(position, sprache)
    if update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=tastatur)
    else:
        await update.message.reply_text(text, reply_markup=tastatur)


async def laenge_fragen(update, context):
    """Kurz (24 Fragen) oder genau (48) fragen."""
    sprache = sprache_von(context)
    tastatur = InlineKeyboardMarkup([
        [InlineKeyboardButton(texte.ui(sprache, "laenge_kurz"), callback_data="l:6")],
        [InlineKeyboardButton(texte.ui(sprache, "laenge_lang"), callback_data="l:12")],
    ])
    if update.callback_query:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=texte.ui(sprache, "laenge_frage"),
            reply_markup=tastatur,
        )
    else:
        await update.effective_message.reply_text(
            texte.ui(sprache, "laenge_frage"), reply_markup=tastatur
        )


async def test_starten(update, context):
    """Erklaerung schicken und die erste Frage stellen."""
    sprache = sprache_von(context)
    pro_achse = context.user_data.get("pro_achse") or sozionik.PRO_ACHSE
    context.user_data["answers"] = {}
    context.user_data["fragen"] = sozionik.waehle_fragen(pro_achse)
    await context.bot.send_message(
        chat_id=update.effective_chat.id, text=begruessung(sprache, pro_achse)
    )
    await frage_schicken(update, context, 0)


async def laenge_gewaehlt(update, context, wert):
    query = update.callback_query
    sprache = sprache_von(context)
    try:
        pro_achse = int(wert)
    except (TypeError, ValueError):
        await query.answer()
        return
    if pro_achse not in (6, 12):
        await query.answer()
        return
    context.user_data["pro_achse"] = pro_achse
    await query.answer()
    try:
        await query.edit_message_text(
            texte.ui(sprache, "laenge_gewaehlt",
                     anzahl=sozionik.fragen_pro_lauf(pro_achse))
        )
    except Exception:
        pass
    await test_starten(update, context)


async def start(update, context):
    if not context.user_data.get("sprache"):
        await update.effective_message.reply_text(
            SPRACHWAHL, reply_markup=sprache_tastatur()
        )
        return
    if not context.user_data.get("pro_achse"):
        await laenge_fragen(update, context)
        return
    await test_starten(update, context)


async def sprache_befehl(update, context):
    """/sprache: Sprache jederzeit neu waehlen."""
    await update.effective_message.reply_text(
        SPRACHWAHL, reply_markup=sprache_tastatur()
    )


async def sprache_gewaehlt(update, context, sprache):
    query = update.callback_query
    if sprache not in texte.SPRACHEN:
        await query.answer()
        return
    context.user_data["sprache"] = sprache
    await query.answer(
        texte.ui(sprache, "sprache_gesetzt", sprache=texte.sprache_name(sprache))
    )
    try:
        await query.edit_message_text(
            texte.ui(sprache, "sprache_gesetzt", sprache=texte.sprache_name(sprache))
        )
    except Exception:
        # Zweimal auf denselben Knopf getippt: Text ist schon da, nicht schlimm.
        pass
    await laenge_fragen(update, context)


async def erneut(update, context):
    sprache = sprache_von(context)
    if not context.user_data.get("pro_achse"):
        await laenge_fragen(update, context)
        return
    pro_achse = context.user_data["pro_achse"]
    context.user_data["answers"] = {}
    context.user_data["fragen"] = sozionik.waehle_fragen(pro_achse)
    await update.effective_message.reply_text(texte.ui(sprache, "erneut"))
    await frage_schicken(update, context, 0)


async def abbrechen(update, context):
    sprache = sprache_von(context)
    context.user_data.pop("answers", None)
    context.user_data.pop("fragen", None)
    await update.effective_message.reply_text(texte.ui(sprache, "abgebrochen"))


async def hilfe(update, context):
    await update.effective_message.reply_text(texte.ui(sprache_von(context), "hilfe"))


async def vergessen(update, context):
    """/vergessen: den gespeicherten Typ loeschen."""
    sprache = sprache_von(context)
    context.user_data.pop("mein_typ", None)
    if update.effective_user:
        await asyncio.to_thread(typ_loeschen, update.effective_user.id)
    await update.effective_message.reply_text(texte.ui(sprache, "vergessen_weg"))


async def typen(update, context):
    await update.effective_message.reply_text(
        texte.typen_uebersicht(sprache_von(context)),
        parse_mode="HTML",
        reply_markup=typen_tastatur("t"),
    )


async def dual(update, context):
    sprache = sprache_von(context)
    eigene = context.user_data.get("mein_typ")
    if not eigene and update.effective_user:
        eigene = await asyncio.to_thread(typ_lesen, update.effective_user.id)
        if eigene:
            context.user_data["mein_typ"] = eigene
    argumente = context.args or []

    if argumente:
        partner = argumente[0].strip().upper()
        if partner not in sozionik.TYPES:
            await update.effective_message.reply_text(
                texte.ui(sprache, "dual_unbekannt", liste=", ".join(sozionik.TYPES))
            )
            return
        if eigene:
            await update.effective_message.reply_text(
                texte.build_dual_text(eigene, partner, sprache), parse_mode="HTML"
            )
        else:
            context.user_data["partner"] = partner
            await update.effective_message.reply_text(
                texte.ui(sprache, "dual_eigener"),
                reply_markup=typen_tastatur("d1"),
            )
        return

    if eigene:
        await update.effective_message.reply_text(
            texte.ui(sprache, "dual_gespeichert", code=eigene),
            reply_markup=typen_tastatur("d2"),
        )
    else:
        await update.effective_message.reply_text(
            texte.ui(sprache, "dual_eigener"),
            reply_markup=typen_tastatur("d1"),
        )


async def antwort(update, context):
    query = update.callback_query
    answers = context.user_data.get("answers")

    sprache = sprache_von(context)

    if answers is None:
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return

    fragen = context.user_data.get("fragen") or []
    teile = (query.data or "").split(":")
    if len(teile) != 3:
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return
    try:
        position, antwort_index = int(teile[1]), int(teile[2])
    except ValueError:
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return

    if not (0 <= position < len(fragen)) or not (
        0 <= antwort_index < len(sozionik.ANSWER_VALUES)
    ):
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return

    if position in answers:
        await query.answer(texte.ui(sprache, "schon_beantwortet"))
        return

    answers[position] = sozionik.ANSWER_VALUES[antwort_index]
    await query.answer()

    if len(answers) >= len(fragen):
        await ergebnis(update, context)
    else:
        await frage_schicken(update, context, naechste_frage(answers))


async def ergebnis(update, context):
    sprache = sprache_von(context)
    answers = context.user_data.get("answers", {})
    fragen = context.user_data.get("fragen") or []
    code, detail = sozionik.evaluate(answers, fragen)
    text = texte.build_result_text(code, detail, anzahl=len(fragen), sprache=sprache)

    try:
        await update.callback_query.edit_message_text(
            texte.ui(sprache, "fertig", anzahl=len(fragen))
        )
    except Exception:  # Nachricht zu alt oder unveraendert: nicht schlimm
        pass

    knopf = InlineKeyboardMarkup(
        [[InlineKeyboardButton(texte.ui(sprache, "karte_knopf"),
                               callback_data="k:%s" % code)]]
    )
    chat = update.effective_chat.id

    if len(text) <= 1020:  # Telegram erlaubt 1024 Zeichen als Bildunterschrift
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
            caption="<b>%s – %s</b> · %s" % (
                code, texte.typ(sprache, code)["rolle"], texte.typ(sprache, code)["tier"]),
            parse_mode="HTML",
        )
        await context.bot.send_message(
            chat_id=chat, text=text, parse_mode="HTML", reply_markup=knopf
        )

    # Nur im Arbeitsspeicher, damit /dual den eigenen Typ kennt. Kein Speichern.
    context.user_data["mein_typ"] = code
    context.user_data.pop("answers", None)
    context.user_data.pop("fragen", None)

    # Statistik: nur der Typ und die Kalenderwoche, nichts Personenbezogenes.
    await asyncio.to_thread(statistik_schreiben, code)

    # Eigener Typ, damit /dual ihn kennt. Mit /vergessen wieder weg.
    await asyncio.to_thread(typ_speichern, update.effective_user.id, code)


async def typ_zeigen(update, context, code):
    query = update.callback_query
    sprache = sprache_von(context)
    await query.answer()
    if code == "alle":
        await query.edit_message_text(
            texte.typen_uebersicht(sprache),
            parse_mode="HTML",
            reply_markup=typen_tastatur("t"),
        )
        return
    await query.edit_message_text(
        texte.build_type_text(code, sprache),
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(texte.ui(sprache, "karte_kurz"), callback_data="k:%s" % code),
            InlineKeyboardButton(texte.ui(sprache, "zurueck"), callback_data="t:alle"),
        ]]),
    )


async def dual_zeigen(update, context, eigene, partner):
    sprache = sprache_von(context)
    knopf = InlineKeyboardMarkup([[
        InlineKeyboardButton(texte.ui(sprache, "karte_dual_knopf"),
                             callback_data="kd:%s:%s" % (eigene, partner))
    ]])
    await update.callback_query.edit_message_text(
        texte.build_dual_text(eigene, partner, sprache),
        parse_mode="HTML",
        reply_markup=knopf,
    )


async def dual_karte_senden(update, context, a, b):
    query = update.callback_query
    sprache = sprache_von(context)
    if a not in sozionik.TYPES or b not in sozionik.TYPES:
        await query.answer()
        return
    await query.answer(texte.ui(sprache, "karte_bauen"))
    daten = baue_dual_karte(a, b, sprache)
    await context.bot.send_photo(
        chat_id=update.effective_chat.id,
        photo=io.BytesIO(daten),
        caption=texte.ui(sprache, "karte_dual_caption"),
    )


async def karte_senden(update, context, code):
    query = update.callback_query
    sprache = sprache_von(context)
    await query.answer(texte.ui(sprache, "karte_bauen"))
    daten = baue_karte(code, sprache)
    eintrag = texte.typ(sprache, code)
    await context.bot.send_photo(
        chat_id=update.effective_chat.id,
        photo=io.BytesIO(daten),
        caption="<b>%s – %s</b> · %s\n%s"
                % (code, eintrag["rolle"], eintrag["tier"],
                   texte.ui(sprache, "karte_caption")),
        parse_mode="HTML",
    )


async def callback(update, context):
    query = update.callback_query
    daten = query.data or ""
    art, _, wert = daten.partition(":")

    if art == "s":
        await sprache_gewaehlt(update, context, wert)
    elif art == "l":
        await laenge_gewaehlt(update, context, wert)
    elif art == "kd":
        teile = daten.split(":")
        if len(teile) == 3:
            await dual_karte_senden(update, context, teile[1], teile[2])
        else:
            await query.answer()
    elif art == "a":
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
                texte.ui(sprache_von(context), "dual_dein_typ", code=wert),
                reply_markup=typen_tastatur("d2"),
            )
    elif art == "d2":
        eigene = context.user_data.get("mein_typ")
        if not eigene or wert not in sozionik.TYPES:
            await query.answer(texte.ui(sprache_von(context), "dual_eigener"),
                               show_alert=True)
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
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("sprache", sprache_befehl))
    app.add_handler(CommandHandler("vergessen", vergessen))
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
