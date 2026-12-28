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
import re
import secrets
import sys
import threading
import time
import traceback
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

from PIL import Image, ImageDraw
from telegram import (
    BotCommand,
    InputMediaPhoto,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.error import BadRequest, Conflict, InvalidToken, NetworkError, RetryAfter, TimedOut
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

import assets
import sozionik
import texte

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.WARNING)
log = logging.getLogger("sozionik-bot")

SPRACHWAHL = "Sprache wählen · Выберите язык · Оберіть мову · Choose language"


def begruessung(sprache, pro_achse=None):
    anzahl = sozionik.fragen_pro_lauf(pro_achse)
    return texte.ui(
        sprache,
        "begruessung",
        anzahl=anzahl,
        wort=texte.fragen_wort(sprache, anzahl),
        pool=sozionik.question_count(),
        dauer=max(3, int(round(anzahl / 24.0 * 5))),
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


BOT_LINK = "https://t.me/SozionikBot?start="


def einladung_anlegen(user_id, typ, sprache):
    """Kurzen Code erzeugen, der auf diesen Nutzer und seinen Typ zeigt."""
    if not statistik_eingerichtet():
        return None
    code = secrets.token_urlsafe(6).replace("=", "").replace("/", "_")[:10]
    try:
        upstash([["SET", "sozionik:einladung:" + code,
                  "%s|%s|%s" % (user_id, typ, sprache), "EX", str(30 * 24 * 3600)]])
        return code
    except Exception as fehler:
        log.warning("Einladung nicht gespeichert: %s", fehler)
        return None


def einladung_lesen(code):
    """(user_id, typ, sprache) zu einem Einladungs-Code, oder None."""
    if not statistik_eingerichtet() or not code:
        return None
    try:
        antwort = upstash([["GET", "sozionik:einladung:" + code]])
    except Exception as fehler:
        log.warning("Einladung nicht gelesen: %s", fehler)
        return None
    wert = antwort[0] if antwort else None
    if not wert or "|" not in str(wert):
        return None
    teile = str(wert).split("|")
    if len(teile) != 3 or teile[1] not in sozionik.TYPES:
        return None
    return teile[0], teile[1], teile[2]


def feedback_schreiben(code, passt):
    """Nur zaehlen, wie oft ein Typ als passend oder nicht bewertet wurde."""
    if not statistik_eingerichtet():
        return False
    feld = "sozionik:feedback:ja" if passt else "sozionik:feedback:nein"
    try:
        upstash([["HINCRBY", feld, code, 1]])
        return True
    except Exception as fehler:
        log.warning("Feedback nicht gezaehlt: %s", fehler)
        return False


def feedback_lesen():
    """{code: (ja, nein)} aus den beiden Zaehlern."""
    if not statistik_eingerichtet():
        return {}
    try:
        ja, nein = upstash([
            ["HGETALL", "sozionik:feedback:ja"],
            ["HGETALL", "sozionik:feedback:nein"],
        ])
    except Exception as fehler:
        log.warning("Feedback nicht gelesen: %s", fehler)
        return {}

    def zu_dict(roh):
        ergebnis = {}
        if isinstance(roh, dict):
            for schluessel, wert in roh.items():
                ergebnis[str(schluessel)] = int(wert)
        elif isinstance(roh, list):
            for i in range(0, len(roh) - 1, 2):
                ergebnis[str(roh[i])] = int(roh[i + 1])
        return ergebnis

    positiv = zu_dict(ja)
    negativ = zu_dict(nein)
    return {code: (positiv.get(code, 0), negativ.get(code, 0))
            for code in set(positiv) | set(negativ)}


def profil_speichern(user_id, sprache=None, pro_achse=None):
    """Sprache und Laenge merken, damit /start nicht jedes Mal fragt."""
    if not statistik_eingerichtet():
        return False
    befehle = []
    if sprache:
        befehle.append(["HSET", "sozionik:profil:%s" % user_id, "sprache", sprache])
    if pro_achse:
        befehle.append(["HSET", "sozionik:profil:%s" % user_id, "laenge", str(pro_achse)])
    if not befehle:
        return False
    try:
        upstash(befehle)
        return True
    except Exception as fehler:
        log.warning("Profil nicht gespeichert: %s", fehler)
        return False


def profil_lesen(user_id):
    """{sprache, pro_achse} aus dem gespeicherten Profil."""
    if not statistik_eingerichtet():
        return {}
    try:
        antwort = upstash([["HGETALL", "sozionik:profil:%s" % user_id]])
    except Exception as fehler:
        log.warning("Profil nicht gelesen: %s", fehler)
        return {}
    roh = antwort[0] if antwort else None
    daten = {}
    if isinstance(roh, dict):
        daten = {str(k): str(v) for k, v in roh.items()}
    elif isinstance(roh, list):
        for i in range(0, len(roh) - 1, 2):
            daten[str(roh[i])] = str(roh[i + 1])
    ergebnis = {}
    if daten.get("sprache") in texte.SPRACHEN:
        ergebnis["sprache"] = daten["sprache"]
    try:
        laenge = int(daten.get("laenge", ""))
        if laenge in (3, 6, 12):
            ergebnis["pro_achse"] = laenge
    except (TypeError, ValueError):
        pass
    return ergebnis


def profil_loeschen(user_id):
    if not statistik_eingerichtet():
        return False
    try:
        upstash([["DEL", "sozionik:profil:%s" % user_id]])
        return True
    except Exception as fehler:
        log.warning("Profil nicht geloescht: %s", fehler)
        return False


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
    try:
        rueckmeldungen = await asyncio.to_thread(feedback_lesen)
    except Exception:
        rueckmeldungen = {}
    if rueckmeldungen:
        zeilen += ["", "<b>%s</b>" % texte.ui(sprache, "stats_feedback")]
        sortiert = sorted(
            rueckmeldungen.items(),
            key=lambda paar: (-paar[1][1], -paar[1][0], paar[0]),
        )
        for code, (ja, nein) in sortiert[:8]:
            zeilen.append("%s: %d \U0001F44D / %d \U0001F44E" % (code, ja, nein))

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

# Farbakzent je Quadra. Er zieht sich durch Karten, Ergebnis und Galerie,
# damit ein Typ auch ohne Lesen erkennbar ist.
QUADRA_FARBEN = {
    "Alpha": (34, 110, 72),   # gruen
    "Beta": (150, 52, 45),    # rot
    "Gamma": (38, 78, 140),   # blau
    "Delta": (140, 100, 20),  # gold, dunkler fuer besseren Kontrast
}
INK = (27, 27, 25)
TEAL = (15, 61, 58)
GRAU = (100, 97, 90)
LINIE = (210, 203, 188)      # Haarlinien, duenn
TRACK = (180, 173, 157)      # Spur der Achsen-Balken, sichtbar aber ruhig



def caption_laenge(text):
    """Telegram zaehlt UTF-16-Einheiten, ein Emoji belegt zwei Zeichen."""
    return len(text.encode("utf-16-le")) // 2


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
    farbbalken(karte, KARTE_FOTO, quadra_farbe(code))

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 758), "SOZIONIK", font=assets.schrift(26, fett=True),
                  fill=quadra_farbe(code))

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
    zeichner.text((KARTE_RAND, 1244), texte.ui(sprache, "karte_disclaimer_1"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_1"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1288), texte.ui(sprache, "karte_disclaimer_2"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_2"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1352), "t.me/SozionikBot", font=assets.schrift(30, fett=True), fill=TEAL)

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()


def quadra_farbe(code_oder_quadra):
    """Farbakzent fuer einen Typcode oder eine Quadra, sonst Teal."""
    quadra = code_oder_quadra
    if quadra in sozionik.TYPES:
        quadra = sozionik.TYPES[quadra]["quadra"]
    return QUADRA_FARBEN.get(quadra, TEAL)


def farbbalken(karte, y, farbe, hoehe=12):
    """Duenne Farbkante unter dem Foto, markiert die Quadra."""
    zeichner = ImageDraw.Draw(karte)
    zeichner.rectangle([0, y, KARTE_BREITE, y + hoehe], fill=farbe)


def achsen_balken(zeichner, y, erster, zweiter, mittel, wort, farbe, innen):
    """Eine Achse als gezeichneter Balken: Spur, Fuellung ab der Mitte, Wort."""
    links = KARTE_RAND
    spur_anfang, spur_ende = KARTE_RAND + 110, KARTE_RAND + 640
    zeichner.text((links, y - 12), "%s/%s" % (erster, zweiter),
                  font=assets.schrift(30, fett=True), fill=INK)
    zeichner.rounded_rectangle([spur_anfang, y, spur_ende, y + 16], radius=8, fill=TRACK)
    mitte = (spur_anfang + spur_ende) / 2.0
    anteil = max(-1.0, min(1.0, -mittel / 2.0))
    ende = mitte + anteil * (spur_ende - spur_anfang) / 2.0
    x0, x1 = sorted((mitte, ende))
    if x1 - x0 > 6:
        # Fuellung etwas hoeher als die Spur, damit sie sich abhebt.
        zeichner.rounded_rectangle([x0, y - 3, x1, y + 19], radius=10, fill=farbe)
    else:
        # Ausgeglichen: ein Punkt in der Mitte statt einer leeren Spur.
        zeichner.ellipse([mitte - 11, y - 4, mitte + 11, y + 20], fill=farbe)
    zeichner.text((spur_ende + 30, y - 11), wort,
                  font=passende_schrift(zeichner, wort, 30, KARTE_BREITE - KARTE_RAND - spur_ende - 30),
                  fill=GRAU)


def baue_ergebnis_karte(code, detail, sprache="de"):
    """Das Ergebnis als gestaltete Karte: Typ, Tier, Quadra und vier Achsen."""
    info = texte.kurzinfo(code, sprache)
    farbe = quadra_farbe(code)
    tier = Image.open(io.BytesIO(assets.bild(code))).convert("RGB")

    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), SAND)
    karte.paste(tier.resize((KARTE_BREITE, 600), Image.LANCZOS), (0, 0))
    farbbalken(karte, 600, farbe)

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 640), "SOZIONIK", font=assets.schrift(26, fett=True), fill=farbe)

    rollenzeile = "%s · %s" % (info["code"], info["rolle"])
    zeichner.text((KARTE_RAND, 678), rollenzeile,
                  font=passende_schrift(zeichner, rollenzeile, 76, innen, fett=True), fill=INK)

    zeichner.text((KARTE_RAND, 782), info["tier"],
                  font=passende_schrift(zeichner, info["tier"], 44, innen), fill=INK)

    infozeile = "Quadra %s · Dual %s · Konflikt %s" % (
        info["quadra"], info["dual"], info["konflikt"])
    zeichner.text((KARTE_RAND, 846), infozeile,
                  font=passende_schrift(zeichner, infozeile, 28, innen), fill=GRAU)

    zeichner.line([(KARTE_RAND, 900), (KARTE_BREITE - KARTE_RAND, 900)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 918), texte.ui(sprache, "achsen").upper(),
                  font=assets.schrift(22, fett=True), fill=TEAL)

    y = 966
    for achse, erster, zweiter in sozionik.AXES:
        mittel = detail.get(achse, {}).get("mittel", 0)
        wort = texte._staerke_wort(sprache, mittel, erster, zweiter)
        achsen_balken(zeichner, y, erster, zweiter, mittel, wort, farbe, innen)
        y += 78

    zeichner.line([(KARTE_RAND, 1258), (KARTE_BREITE - KARTE_RAND, 1258)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 1264), texte.ui(sprache, "karte_disclaimer_1"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_1"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1306), texte.ui(sprache, "karte_disclaimer_2"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_2"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1366), "t.me/SozionikBot",
                  font=assets.schrift(28, fett=True), fill=TEAL)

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
    farbbalken(karte, KARTE_FOTO, quadra_farbe(a))

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 758), "SOZIONIK", font=assets.schrift(26, fett=True),
                  fill=quadra_farbe(a))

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
    zeichner.text((KARTE_RAND, 1244), texte.ui(sprache, "karte_disclaimer_1"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_1"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1288), texte.ui(sprache, "karte_disclaimer_2"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_2"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1352), "t.me/SozionikBot",
                  font=assets.schrift(30, fett=True), fill=TEAL)

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()


def baue_tageskarte(code, sprache="de"):
    """Karte fuer /heute: Tier, Typ und ein Satz fuer den Tag."""
    info = texte.kurzinfo(code, sprache)
    tier = Image.open(io.BytesIO(assets.bild(code))).convert("RGB")
    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), SAND)
    karte.paste(tier.resize((KARTE_BREITE, KARTE_FOTO), Image.LANCZOS), (0, 0))
    farbbalken(karte, KARTE_FOTO, quadra_farbe(code))

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 758), "SOZIONIK",
                  font=assets.schrift(26, fett=True), fill=quadra_farbe(code))
    zeichner.text((KARTE_RAND, 796), texte.ui(sprache, "tageskarte_titel"),
                  font=assets.schrift(26), fill=GRAU)

    rollenzeile = "%s · %s" % (info["code"], info["rolle"])
    zeichner.text((KARTE_RAND, 840), rollenzeile,
                  font=passende_schrift(zeichner, rollenzeile, 56, innen, fett=True), fill=INK)

    tierzeile = info["tier"]
    zeichner.text((KARTE_RAND, 918), tierzeile,
                  font=passende_schrift(zeichner, tierzeile, 40, innen), fill=INK)

    zeichner.line([(KARTE_RAND, 986), (KARTE_BREITE - KARTE_RAND, 986)], fill=LINIE, width=2)

    satz = texte.tagesimpuls(sprache)
    satz_schrift = assets.schrift(40)
    y = 1024
    for zeile in umbrechen(zeichner, satz, satz_schrift, innen)[:4]:
        zeichner.text((KARTE_RAND, y), zeile, font=satz_schrift, fill=INK)
        y += 52

    heute = datetime.date.today().strftime("%d.%m.%Y")
    zeichner.text((KARTE_RAND, 1226), heute, font=assets.schrift(28), fill=GRAU)

    zeichner.text((KARTE_RAND, 1252), texte.ui(sprache, "karte_disclaimer_1"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_1"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1294), texte.ui(sprache, "karte_disclaimer_2"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_2"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1352), "t.me/SozionikBot",
                  font=assets.schrift(28, fett=True), fill=TEAL)

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()


_COVER_CACHE = {}


def cover_bild(sprache="de"):
    """Das Titelbild je Sprache nur einmal bauen und dann wiederverwenden."""
    if sprache not in _COVER_CACHE:
        _COVER_CACHE[sprache] = baue_cover(sprache)
    return _COVER_CACHE[sprache]


def baue_cover(sprache="de"):
    """Titelbild fuer den ersten Start: Wortmarke, Versprechen, alle 16 Tiere."""
    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), SAND)
    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 96), "SOZIONIK", font=assets.schrift(30, fett=True), fill=TEAL)
    zeichner.line([(KARTE_RAND, 152), (KARTE_BREITE - KARTE_RAND, 152)], fill=LINIE, width=2)

    titel = texte.ui(sprache, "cover_titel")
    titelschrift = passende_schrift(zeichner, "Dein Typ in", 96, innen, fett=True)
    y = 210
    for zeile in umbrechen(zeichner, titel, titelschrift, innen):
        zeichner.text((KARTE_RAND, y), zeile, font=titelschrift, fill=INK)
        y += int(titelschrift.size * 1.15)

    unter = texte.ui(sprache, "cover_untertitel")
    zeichner.text((KARTE_RAND, y + 26), unter,
                  font=passende_schrift(zeichner, unter, 36, innen), fill=GRAU)

    # Die 16 Tiere als Reihe: zwei Reihen zu acht, mittig im freien Feld.
    kante = (innen - 7 * 10) // 8
    feld_oben, feld_unten = 560, 1010
    feld_hoehe = 2 * kante + 12
    start_y = feld_oben + (feld_unten - feld_oben - feld_hoehe) // 2
    for i, code in enumerate(sozionik.TYPES):
        reihe, spalte = divmod(i, 8)
        bild = Image.open(io.BytesIO(assets.bild(code))).convert("RGB")
        bild = bild.resize((kante, kante), Image.LANCZOS)
        x = KARTE_RAND + spalte * (kante + 10)
        yy = start_y + reihe * (kante + 12)
        karte.paste(bild, (x, yy))

    schritte = texte.ui(sprache, "cover_schritte")
    zeichner.text((KARTE_RAND, 1090), schritte,
                  font=passende_schrift(zeichner, schritte, 32, innen), fill=INK)
    zeichner.line([(KARTE_RAND, 1160), (KARTE_BREITE - KARTE_RAND, 1160)], fill=LINIE, width=2)

    schluss = "t.me/SozionikBot"
    zeichner.text((KARTE_RAND, 1240), schluss, font=assets.schrift(34, fett=True), fill=TEAL)
    hinweis = texte.disclaimer(sprache)
    hinweisschrift = assets.schrift(26)
    y = 1296
    for zeile in umbrechen(zeichner, hinweis, hinweisschrift, innen)[:2]:
        zeichner.text((KARTE_RAND, y), zeile, font=hinweisschrift, fill=GRAU)
        y += 34

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()


def antwort_tastatur(index, sprache="de"):
    """Fuenf Antworten untereinander, ab der zweiten Frage mit Zurueck-Knopf."""
    reihen = [
        [InlineKeyboardButton(label, callback_data="a:%d:%d" % (index, position))]
        for position, label in enumerate(texte.antworten(sprache))
    ]
    if index > 0:
        reihen.append([InlineKeyboardButton(texte.ui(sprache, "zurueck_frage"),
                                            callback_data="z:0")])
    return InlineKeyboardMarkup(reihen)


def galerie_tastatur(code, sprache="de"):
    """Blaettern durch die 16 Typen: zurueck, Zaehler, weiter, dazu Liste."""
    codes = list(sozionik.TYPES)
    stelle = codes.index(code)
    vorher = codes[(stelle - 1) % len(codes)]
    nachher = codes[(stelle + 1) % len(codes)]
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("\u25C0", callback_data="g:%s" % vorher),
         InlineKeyboardButton("%d/%d" % (stelle + 1, len(codes)),
                              callback_data="g:%s" % code),
         InlineKeyboardButton("\u25B6", callback_data="g:%s" % nachher)],
        [InlineKeyboardButton(texte.ui(sprache, "zurueck"), callback_data="t:alle"),
         InlineKeyboardButton(texte.ui(sprache, "galerie_mehr"), callback_data="t:%s" % code)],
    ])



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
        [InlineKeyboardButton(texte.ui(sprache, "laenge_mini"), callback_data="l:3")],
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
    # Titelbild und der ganze Erklaertext in einer Nachricht, damit am Anfang
    # alles steht: was das ist, wie lange es dauert und was danach kommt.
    try:
        await context.bot.send_photo(
            chat_id=update.effective_chat.id,
            photo=io.BytesIO(cover_bild(sprache)),
            caption=begruessung(sprache, pro_achse),
        )
    except Exception as fehler:
        log.warning("Titelbild nicht gesendet: %s", fehler)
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
    if pro_achse not in (3, 6, 12):
        await query.answer()
        return
    context.user_data["pro_achse"] = pro_achse
    if update.effective_user:
        await asyncio.to_thread(profil_speichern, update.effective_user.id, None, pro_achse)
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
    # Deep-Link: t.me/SozionikBot?start=<code> kommt als erstes Argument an.
    if context.args:
        code = str(context.args[0]).strip()
        if re.fullmatch(r"[A-Za-z0-9_-]{4,32}", code or ""):
            context.user_data["einladung_von"] = code
            await update.effective_message.reply_text(
                texte.ui(sprache_von(context), "einladung_hinweis")
            )
    if (not context.user_data.get("sprache") or not context.user_data.get("pro_achse")) \
            and update.effective_user:
        profil = await asyncio.to_thread(profil_lesen, update.effective_user.id)
        for schluessel in ("sprache", "pro_achse"):
            if profil.get(schluessel) and not context.user_data.get(schluessel):
                context.user_data[schluessel] = profil[schluessel]

    if not context.user_data.get("sprache"):
        await update.effective_message.reply_text(
            texte.TEXTE["start_kontext"] + "\n\n" + SPRACHWAHL,
            reply_markup=sprache_tastatur(),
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
    if update.effective_user:
        await asyncio.to_thread(profil_speichern, update.effective_user.id, sprache, None)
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
    hinweis = texte.ui(sprache, "erneut")
    if update.effective_message is not None:
        await update.effective_message.reply_text(hinweis)
    else:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=hinweis)
    await frage_schicken(update, context, 0)


async def freitext(update, context):
    """Alles, was kein Befehl ist: freundlich zurueck auf die Spur."""
    sprache = sprache_von(context)
    await update.effective_message.reply_text(texte.ui(sprache, "freitext"))


async def gruppen_hinweis(update, context):
    """Im Gruppenchat einmal sagen, dass der Test privat laeuft, dann Ruhe."""
    gewarnt = context.bot_data.setdefault("gruppen_gewarnt", set())
    chat_id = update.effective_chat.id if update.effective_chat else None
    if chat_id in gewarnt:
        return
    if len(gewarnt) > 500:
        gewarnt.clear()
    gewarnt.add(chat_id)
    try:
        await update.effective_message.reply_text(texte.ui(sprache_von(context), "nur_privat"))
    except Exception as fehler:
        log.warning("Gruppen-Hinweis nicht gesendet: %s", fehler)


async def befehle_setzen(app):
    """Das Telegram-Befehlsmenue fuellen, damit / die Befehle anzeigt."""
    try:
        for sprache in texte.SPRACHEN:
            await app.bot.set_my_commands(
                [BotCommand(name, text) for name, text in texte.befehle_liste(sprache)],
                language_code=sprache,
            )
        await app.bot.set_my_commands(
            [BotCommand(name, text) for name, text in texte.befehle_liste("de")]
        )
        meldung("Befehlsmenue gesetzt.")
    except Exception as fehler:
        log.warning("Befehlsmenue nicht gesetzt: %s", fehler)


async def abbrechen(update, context):
    sprache = sprache_von(context)
    context.user_data.pop("answers", None)
    context.user_data.pop("fragen", None)
    await update.effective_message.reply_text(texte.ui(sprache, "abgebrochen"))


async def hilfe(update, context):
    await update.effective_message.reply_text(texte.ui(sprache_von(context), "hilfe"))


async def heute(update, context):
    """/heute: Tageskarte mit dem eigenen Typ."""
    sprache = sprache_von(context)
    eigene = context.user_data.get("mein_typ")
    if not eigene and update.effective_user:
        eigene = await asyncio.to_thread(typ_lesen, update.effective_user.id)
    if not eigene:
        await update.effective_message.reply_text(
            texte.ui(sprache, "tageskarte_erst"),
            reply_markup=typen_tastatur("h"),
        )
        return
    context.user_data["mein_typ"] = eigene
    await tageskarte_senden(update, context, eigene)


async def tageskarte_senden(update, context, code):
    sprache = sprache_von(context)
    if code not in sozionik.TYPES:
        return
    daten = baue_tageskarte(code, sprache)
    await context.bot.send_photo(
        chat_id=update.effective_chat.id,
        photo=io.BytesIO(daten),
        caption="%s \u00b7 %s \u2013 %s" % (
            texte.ui(sprache, "tageskarte_titel"), code,
            texte.typ(sprache, code)["rolle"]),
    )


async def vergessen(update, context):
    """/vergessen: den gespeicherten Typ loeschen."""
    sprache = sprache_von(context)
    context.user_data.pop("mein_typ", None)
    if update.effective_user:
        await asyncio.to_thread(typ_loeschen, update.effective_user.id)
        await asyncio.to_thread(profil_loeschen, update.effective_user.id)
    await update.effective_message.reply_text(texte.ui(sprache, "vergessen_weg"))


async def galerie_zeigen(update, context, code):
    """Eine Typkarte als Bild, mit Pfeilen zum Durchblaettern."""
    query = update.callback_query
    sprache = sprache_von(context)
    if query is not None:
        await query.answer()
    eintrag = texte.typ(sprache, code)
    caption = "<b>%s \u2013 %s</b> \u00b7 %s" % (code, eintrag["rolle"], eintrag["tier"])
    daten = baue_karte(code, sprache)
    tastatur = galerie_tastatur(code, sprache)
    if query is not None:
        try:
            await query.edit_message_media(
                media=InputMediaPhoto(
                    media=io.BytesIO(daten), caption=caption, parse_mode="HTML"
                ),
                reply_markup=tastatur,
            )
            return
        except Exception as fehler:
            log.warning("Galerie nicht gewechselt: %s", fehler)
    await context.bot.send_photo(
        chat_id=update.effective_chat.id,
        photo=io.BytesIO(daten),
        caption=caption,
        parse_mode="HTML",
        reply_markup=tastatur,
    )



async def typen(update, context):
    """Alle 16 Typen als Galerie, Start beim eigenen Typ wenn bekannt."""
    start = context.user_data.get("mein_typ")
    if not start and update.effective_user:
        start = await asyncio.to_thread(typ_lesen, update.effective_user.id)
    if start not in sozionik.TYPES:
        start = next(iter(sozionik.TYPES))
    await galerie_zeigen(update, context, start)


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


async def eine_zurueck(update, context):
    """Eine Frage zurueck: die letzte Antwort verwerfen und neu zeigen."""
    query = update.callback_query
    sprache = sprache_von(context)
    answers = context.user_data.get("answers")
    if not answers:
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return
    letzte = max(answers)
    answers.pop(letzte)
    await query.answer()
    await frage_schicken(update, context, letzte)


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

    knopf = InlineKeyboardMarkup([
        [InlineKeyboardButton(texte.ui(sprache, "karte_knopf"),
                              callback_data="k:%s" % code),
         InlineKeyboardButton(texte.ui(sprache, "nochmal_knopf"),
                              callback_data="n:%s" % code)],
        [InlineKeyboardButton(texte.ui(sprache, "feedback_ja"),
                              callback_data="fb:1:%s" % code),
         InlineKeyboardButton(texte.ui(sprache, "feedback_nein"),
                              callback_data="fb:0:%s" % code)],
        [InlineKeyboardButton(texte.ui(sprache, "einladung_knopf"),
                              callback_data="ei:%s" % code)],
    ])
    chat = update.effective_chat.id

    if caption_laenge(text) <= 1024:  # 1024 UTF-16-Einheiten erlaubt Telegram
        await context.bot.send_photo(
            chat_id=chat,
            photo=io.BytesIO(baue_ergebnis_karte(code, detail, sprache)),
            caption=text,
            parse_mode="HTML",
            reply_markup=knopf,
        )
    else:
        await context.bot.send_photo(
            chat_id=chat,
            photo=io.BytesIO(baue_ergebnis_karte(code, detail, sprache)),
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

    # Damit nach dem Test wieder da steht, was der Bot noch kann.
    try:
        await context.bot.send_message(
            chat_id=chat, text=texte.ui(sprache, "befehle_kurz"), parse_mode="HTML"
        )
    except Exception as fehler:
        log.warning("Befehlsliste nicht gesendet: %s", fehler)

    await einladung_auswerten(update, context, code)


async def einladung_senden(update, context, typ):
    """Einladungslink erzeugen und zeigen."""
    query = update.callback_query
    sprache = sprache_von(context)
    await query.answer()
    if typ not in sozionik.TYPES:
        return
    code = await asyncio.to_thread(
        einladung_anlegen, update.effective_user.id, typ, sprache
    )
    if not code:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=texte.ui(sprache, "stats_nicht_eingerichtet"),
        )
        return
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=texte.ui(sprache, "einladung_text", link=BOT_LINK + code),
    )


async def einladung_auswerten(update, context, eigener_typ):
    """Wer über eine Einladung kam: beiden die Beziehung zeigen."""
    code = context.user_data.pop("einladung_von", None)
    if not code:
        return
    daten = await asyncio.to_thread(einladung_lesen, code)
    if not daten:
        return
    einlader_id, einlader_typ, einlader_sprache = daten
    sprache = sprache_von(context)

    # Der neue Nutzer sieht die Beziehung.
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=texte.ui(sprache, "einladung_paar") + "\n\n"
             + texte.kurz_dual(einlader_typ, eigener_typ, sprache),
        parse_mode="HTML",
    )

    # Die Person, die eingeladen hat, erfaehrt davon.
    try:
        await context.bot.send_message(
            chat_id=int(einlader_id),
            text=texte.ui(einlader_sprache, "einladung_ergebnis",
                          code=eigener_typ,
                          rolle=texte.typ(einlader_sprache, eigener_typ)["rolle"],
                          tier=texte.typ(einlader_sprache, eigener_typ)["tier"])
                 + "\n\n" + texte.kurz_dual(einlader_typ, eigener_typ, einlader_sprache),
            parse_mode="HTML",
        )
    except Exception as fehler:
        log.warning("Einladungs-Nachricht nicht zugestellt: %s", fehler)


async def feedback(update, context, wert, code):
    """Passt / Passt nicht: anonym mitzaehlen, kein User-Bezug."""
    query = update.callback_query
    sprache = sprache_von(context)
    if wert not in ("0", "1") or code not in sozionik.TYPES:
        await query.answer()
        return
    gemerkt = context.user_data.setdefault("feedback", set())
    marke = "%s:%s" % (code, wert)
    if marke in gemerkt:
        await query.answer(texte.ui(sprache, "feedback_schon"))
        return
    gemerkt.add(marke)
    await query.answer(texte.ui(sprache, "feedback_danke"))
    await asyncio.to_thread(feedback_schreiben, code, wert == "1")


async def text_statt_bild(update, context, text, tastatur):
    """Text an die Stelle schicken, an der gerade ein Bild steht.

    Aus einer Bildnachricht laesst sich kein Text machen (Telegram erlaubt das
    nicht). Dann wird die Karte geloescht und der Text neu geschickt, damit
    "Alle Typen" auch aus der Galerie heraus funktioniert.
    """
    query = update.callback_query
    try:
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=tastatur)
        return
    except Exception as fehler:
        log.info("Kein Textwechsel moeglich: %s", fehler)
    try:
        await query.message.delete()
    except Exception as fehler:
        log.info("Karte nicht geloescht: %s", fehler)
    await context.bot.send_message(
        chat_id=update.effective_chat.id, text=text, parse_mode="HTML", reply_markup=tastatur
    )


async def typ_zeigen(update, context, code):
    query = update.callback_query
    sprache = sprache_von(context)
    await query.answer()
    if code == "alle":
        await text_statt_bild(update, context, texte.typen_uebersicht(sprache),
                              typen_tastatur("t"))
        return
    await text_statt_bild(
        update, context, texte.build_type_text(code, sprache),
        InlineKeyboardMarkup([[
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
    chat = update.effective_chat
    if chat is not None and getattr(chat, "type", "private") in ("group", "supergroup"):
        # Im Gruppenchat laeuft nichts, was Knoepfe haette.
        await query.answer()
        return
    daten = query.data or ""
    art, _, wert = daten.partition(":")

    if art == "s":
        await sprache_gewaehlt(update, context, wert)
    elif art == "l":
        await laenge_gewaehlt(update, context, wert)
    elif art == "h":
        if wert in sozionik.TYPES:
            context.user_data["mein_typ"] = wert
            await asyncio.to_thread(typ_speichern, update.effective_user.id, wert)
            await query.answer()
            await tageskarte_senden(update, context, wert)
        else:
            await query.answer()
    elif art == "ei":
        await einladung_senden(update, context, wert)
    elif art == "fb":
        teile = daten.split(":")
        if len(teile) == 3:
            await feedback(update, context, teile[1], teile[2])
        else:
            await query.answer()
    elif art == "kd":
        teile = daten.split(":")
        if len(teile) == 3:
            await dual_karte_senden(update, context, teile[1], teile[2])
        else:
            await query.answer()
    elif art == "n":
        await query.answer()
        await erneut(update, context)
    elif art == "z":
        await eine_zurueck(update, context)
    elif art == "a":
        await antwort(update, context)
    elif art == "g":
        if wert in sozionik.TYPES:
            await galerie_zeigen(update, context, wert)
        else:
            await query.answer()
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


FEHLER_PAUSE = {}


def _fehler_gebremst(schluessel, sekunden=60):
    """Denselben Fehler hoechstens einmal pro Minute ins Log schreiben."""
    jetzt = time.time()
    if jetzt - FEHLER_PAUSE.get(schluessel, 0) < sekunden:
        return False
    FEHLER_PAUSE[schluessel] = jetzt
    return True


def _fehler_stelle(fehler):
    """Datei, Zeile und Funktion aus dem eigenen Code, sonst 'unbekannt'."""
    stelle = "unbekannt"
    tb = getattr(fehler, "__traceback__", None)
    while tb is not None:
        datei = tb.tb_frame.f_code.co_filename
        if datei.endswith(("bot.py", "texte.py", "sozionik.py", "assets.py")):
            stelle = "%s:%d in %s" % (
                os.path.basename(datei), tb.tb_lineno, tb.tb_frame.f_code.co_name)
        tb = tb.tb_next
    return stelle


async def fehler_melden(update, context):
    """Fehler sammeln und lesbar ins Log schreiben statt als Traceback.

    Verbindungsaussetzer und der Conflict beim Deploy (zwei Instanzen kurz
    gleichzeitig) sind normal und heilen sich selbst: eine ruhige Zeile.
    Alles andere ist ein echter Fehler im Code und bekommt Typ und Stelle.
    """
    fehler = getattr(context, "error", None)
    if fehler is None:
        return
    art = type(fehler).__name__

    if isinstance(fehler, Conflict):
        if _fehler_gebremst("conflict"):
            log.warning("Telegram meldet eine zweite Bot-Instanz (Conflict). Beim Deploy "
                        "normal, der Bot pollt weiter.")
        return
    # Achtung: BadRequest ist in dieser Bibliothek eine Unterklasse von
    # NetworkError, darum muss die Ablehnung vor dem Netzfehler stehen.
    if isinstance(fehler, BadRequest):
        if _fehler_gebremst("bad:" + str(fehler)[:40]):
            log.warning("Telegram hat eine Anfrage abgelehnt: %s", fehler)
        return
    if isinstance(fehler, (NetworkError, TimedOut, RetryAfter)):
        if _fehler_gebremst("netz"):
            log.warning("Telegram war kurz nicht erreichbar (%s). Der Bot versucht es "
                        "weiter.", art)
        return

    ausloeser = ""
    if update is not None:
        if getattr(update, "callback_query", None) is not None:
            ausloeser = "Knopf %s" % update.callback_query.data
        elif getattr(update, "effective_message", None) is not None:
            ausloeser = "Nachricht %s" % (getattr(update.effective_message, "text", "") or "")[:60]
    log.error("Fehler im Bot (%s): %s | Stelle: %s | Ausloeser: %s",
              art, fehler, _fehler_stelle(fehler), ausloeser or "unbekannt")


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

    app = ApplicationBuilder().token(token).post_init(befehle_setzen).build()
    privat = filters.ChatType.PRIVATE
    app.add_handler(CommandHandler("start", start, filters=privat))
    app.add_handler(CommandHandler("erneut", erneut, filters=privat))
    app.add_handler(CommandHandler("abbrechen", abbrechen, filters=privat))
    app.add_handler(CommandHandler("hilfe", hilfe, filters=privat))
    app.add_handler(CommandHandler("typen", typen, filters=privat))
    app.add_handler(CommandHandler("dual", dual, filters=privat))
    app.add_handler(CommandHandler("stats", stats, filters=privat))
    app.add_handler(CommandHandler("sprache", sprache_befehl, filters=privat))
    app.add_handler(CommandHandler("vergessen", vergessen, filters=privat))
    app.add_handler(CommandHandler("heute", heute, filters=privat))
    app.add_handler(CallbackQueryHandler(callback))
    # Alles, was kein bekannter Befehl ist, bekommt eine Antwort statt Stille.
    app.add_handler(MessageHandler(privat & filters.TEXT & ~filters.COMMAND, freitext))
    app.add_handler(MessageHandler(privat & ~filters.COMMAND & ~filters.TEXT, freitext))
    app.add_handler(MessageHandler(privat & filters.COMMAND, freitext))
    # Im Gruppenchat einmal der Hinweis, danach nichts mehr.
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & ~filters.StatusUpdate.ALL,
                                   gruppen_hinweis))
    app.add_error_handler(fehler_melden)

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
