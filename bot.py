"""Sozionik-Test als Telegram-Bot.

Starten:
    TELEGRAM_BOT_TOKEN=123456:ABC... python3 bot.py

Der Token steht NUR in der Umgebungsvariable, nie im Code.
Antworten liegen nur im Arbeitsspeicher der laufenden Sitzung und sind nach
einem Neustart weg. Freiwillig (wenn UPSTASH_REDIS_REST_URL und
UPSTASH_REDIS_REST_TOKEN gesetzt sind) merkt sich der Bot in einer kleinen
Redis-Datenbank bei Upstash: den eigenen Typ, die Sprache, die Laenge, die
Einladungs-Codes und anonyme Zaehler. Ohne diese Variablen laeuft alles
andere genauso, nur ohne Erinnerung.
"""

import asyncio
import datetime
import functools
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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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
    TypeHandler,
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


# Bei concurrent_updates(4) koennen zwei Klicks desselben Nutzers gleichzeitig
# ankommen. Ein Schloss pro Nutzer haelt sie in der Reihenfolge, in der sie
# kamen, damit sich Antwort, Frage und /erneut nicht in die Quere kommen.
_SPERREN = {}


def _nutzer_sperre(kennung):
    schloss = _SPERREN.get(kennung)
    if schloss is None:
        if len(_SPERREN) > 5000:
            # Nur freie Schloesser wegwerfen: ein gerade benutztes Schloss
            # wuerde sonst ersetzt und die Reihenfolge pro Nutzer waere weg.
            for alt in [k for k, wert in _SPERREN.items() if not wert.locked()]:
                del _SPERREN[alt]
        schloss = asyncio.Lock()
        _SPERREN[kennung] = schloss
    return schloss


def mit_sperre(funktion):
    """Handler nacheinander pro Nutzer ausfuehren."""
    @functools.wraps(funktion)
    async def huelle(update, context):
        nutzer = getattr(update, "effective_user", None)
        kennung = getattr(nutzer, "id", None)
        if kennung is None:
            return await funktion(update, context)
        async with _nutzer_sperre(kennung):
            return await funktion(update, context)
    return huelle


def sprache_von(context):
    """Gewaehlte Sprache der Sitzung, sonst Deutsch."""
    return context.user_data.get("sprache") or "de"


def sprache_tastatur():
    """Vier Sprachen als Knoepfe mit Flagge, zwei pro Reihe."""
    eintraege = list(texte.SPRACHEN.items())
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("%s %s" % (texte.FLAGGEN.get(code, ""), name),
                              callback_data="s:%s" % code)
         for code, name in eintraege[i:i + 2]]
        for i in range(0, len(eintraege), 2)
    ])


# ---------------------------------------------------------------------------
# Statistik: nur Zählung, keine Namen, keine Antworten, keine User-IDs
# ---------------------------------------------------------------------------

# Render rechnet in UTC, der Betreiber in Berlin. Ohne feste Zeitzone wuerde
# die Kalenderwoche und die Tageskarte bis zu zwei Stunden zu spaet umspringen.
try:
    from zoneinfo import ZoneInfo
    ZEITZONE = ZoneInfo("Europe/Berlin")
except Exception:  # fehlende Zeitzonendaten: dann wenigstens MEZ
    ZEITZONE = datetime.timezone(datetime.timedelta(hours=1))


def heute_lokal():
    """Das Datum beim Betreiber, nicht das des Servers."""
    return datetime.datetime.now(ZEITZONE).date()


def kalenderwoche():
    jahr, woche, _ = heute_lokal().isocalendar()
    return "%d-W%02d" % (jahr, woche)


def statistik_eingerichtet():
    return bool(os.environ.get("UPSTASH_REDIS_REST_URL", "").strip()
                and os.environ.get("UPSTASH_REDIS_REST_TOKEN", "").strip())


# Nach einem Fehler wird Upstash fuer eine Minute nicht mehr gefragt. Sonst
# haengt jede Nachricht erneut acht Sekunden am Timeout, und der Test steht
# fuer den Nutzer, obwohl er ohne Datenbank genauso funktioniert.
_PAUSE_BIS = 0.0
PAUSE_SEKUNDEN = 60


def upstash(befehle):
    """Schickt eine Liste Redis-Befehle an Upstash und gibt die Ergebnisse zurück."""
    global _PAUSE_BIS
    if time.time() < _PAUSE_BIS:
        raise RuntimeError("Upstash ist nach einem Fehler kurz pausiert")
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
    try:
        with urllib.request.urlopen(anfrage, timeout=8) as antwort:
            inhalt = json.loads(antwort.read().decode("utf-8"))
    except Exception as fehler:
        _PAUSE_BIS = time.time() + PAUSE_SEKUNDEN
        log.warning("Upstash antwortet nicht (%s). Der Bot laeuft %d Sekunden ohne "
                    "Datenbank weiter, der Test funktioniert normal.", fehler, PAUSE_SEKUNDEN)
        raise
    # Upstash kann pro Befehl ein Fehlerobjekt liefern ({"error": "..."}).
    # Das darf nicht als Ergebnis durchgehen, sonst haelt der Bot einen
    # fehlgeschlagenen Schreibvorgang fuer erledigt.
    if not isinstance(inhalt, list):
        raise RuntimeError("Upstash antwortet unerwartet: %r" % (inhalt,))
    for eintrag in inhalt:
        if isinstance(eintrag, dict) and eintrag.get("error"):
            log.warning("Upstash meldet einen Fehler: %s", eintrag.get("error"))
            raise RuntimeError("Upstash-Fehler: %s" % eintrag.get("error"))
    return [eintrag.get("result") if isinstance(eintrag, dict) else None for eintrag in inhalt]


def zaehlen(schluessel):
    """Einen anonymen Zaehler um eins erhoehen. Keine Namen, keine Nummern."""
    if not statistik_eingerichtet():
        return
    try:
        upstash([["INCR", schluessel]])
    except Exception as fehler:
        log.warning("Zaehler %s nicht geschrieben: %s", schluessel, fehler)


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


def zaehler_null():
    """Die Trichter-Zaehler auf null setzen. Bewertungen bleiben."""
    if not statistik_eingerichtet():
        return False
    try:
        upstash([
            ["DEL", "sozionik:gesamt"],
            ["DEL", "sozionik:starts"],
            ["DEL", "sozionik:einladungen_gesamt"],
            ["DEL", "sozionik:woche:" + kalenderwoche()],
            ["DEL", "sozionik:typen"],
            ["DEL", "sozionik:ohne_typ"],
        ])
        return True
    except Exception as fehler:
        log.warning("Zaehler nicht zurueckgesetzt: %s", fehler)
        return False


def statistik_lesen():
    gesamt, woche, typen, starts, einladungen, ohne_typ = upstash([
        ["GET", "sozionik:gesamt"],
        ["GET", "sozionik:woche:" + kalenderwoche()],
        ["HGETALL", "sozionik:typen"],
        ["GET", "sozionik:starts"],
        ["GET", "sozionik:einladungen_gesamt"],
        ["GET", "sozionik:ohne_typ"],
    ])
    verteilung = {}
    if isinstance(typen, dict):
        verteilung = {str(schluessel): int(wert) for schluessel, wert in typen.items()}
    elif isinstance(typen, list):
        for i in range(0, len(typen) - 1, 2):
            verteilung[str(typen[i])] = int(typen[i + 1])
    return (int(gesamt or 0), int(woche or 0), verteilung,
            int(starts or 0), int(einladungen or 0), int(ohne_typ or 0))


BOT_LINK = "https://t.me/SozionikBot?start="


def einladung_anlegen(user_id, typ, sprache):
    """Kurzen Code erzeugen, der auf diesen Nutzer und seinen Typ zeigt.

    Ein Nutzer behaelt denselben Link: der vorhandene Code wird
    wiederverwendet und nur aufgefrischt, statt bei jedem Tippen einen neuen
    Schluessel anzulegen. Weniger Schluessel bei Upstash, und der Link, den
    jemand schon weitergegeben hat, bleibt gueltig.
    """
    if not statistik_eingerichtet():
        return None
    aktuell = "sozionik:einladung_aktuell:%s" % user_id
    try:
        vorhanden = upstash([["GET", aktuell]])[0]
    except Exception as fehler:
        log.warning("Einladung nicht gelesen: %s", fehler)
        vorhanden = None
    code = None
    if isinstance(vorhanden, str) and re.fullmatch(r"[A-Za-z0-9_-]{4,32}", vorhanden):
        code = vorhanden
    neu = not code
    if not code:
        code = secrets.token_urlsafe(6).replace("=", "").replace("/", "_")[:10]
    sammlung = "sozionik:einladungen:%s" % user_id
    try:
        upstash([["SET", "sozionik:einladung:" + code,
                  "%s|%s|%s" % (user_id, typ, sprache), "EX", str(30 * 24 * 3600)],
                 ["SADD", sammlung, code],
                 ["EXPIRE", sammlung, str(30 * 24 * 3600)],
                 ["SET", aktuell, code, "EX", str(30 * 24 * 3600)]])
        if neu:
            # Anonymer Zaehler: wie viele Einladungslinks erzeugt werden.
            zaehlen("sozionik:einladungen_gesamt")
        return code
    except Exception as fehler:
        log.warning("Einladung nicht gespeichert: %s", fehler)
        return None


def einladungen_loeschen(user_id):
    """Alle Einladungs-Codes eines Nutzers entfernen (fuer /vergessen).

    Rueckgabe: Anzahl der geloeschten Codes, oder None, wenn die Datenbank
    nicht geantwortet hat. /vergessen muss diesen Unterschied kennen, sonst
    meldet der Bot "Geloescht", obwohl noch alles da ist.
    """
    if not statistik_eingerichtet():
        return 0
    sammlung = "sozionik:einladungen:%s" % user_id
    try:
        antwort = upstash([["SMEMBERS", sammlung]])
    except Exception as fehler:
        log.warning("Einladungen nicht gelesen: %s", fehler)
        return None
    codes = antwort[0] if antwort else []
    if not isinstance(codes, list):
        codes = []
    befehle = [["DEL", "sozionik:einladung:%s" % code] for code in codes]
    befehle.append(["DEL", "sozionik:einladung_aktuell:%s" % user_id])
    befehle.append(["DEL", sammlung])
    try:
        upstash(befehle)
    except Exception as fehler:
        log.warning("Einladungen nicht geloescht: %s", fehler)
        return None
    return len(codes)


def einladung_lesen(code):
    """(user_id, typ, sprache) zu einem Einladungs-Code, oder None.

    None heisst: den Code gibt es nicht (oder es ist keine Datenbank
    eingerichtet). Antwortet die Datenbank nicht, wird der Fehler
    weitergereicht: sonst waere "gerade nicht erreichbar" nicht von
    "Code unbekannt" zu unterscheiden, und eine echte Einladung ginge
    beim Klick stillschweigend verloren.
    """
    if not statistik_eingerichtet() or not code:
        return None
    try:
        antwort = upstash([["GET", "sozionik:einladung:" + code]])
    except Exception as fehler:
        log.warning("Einladung nicht gelesen: %s", fehler)
        raise
    wert = antwort[0] if antwort else None
    if not wert or "|" not in str(wert):
        return None
    teile = str(wert).split("|")
    if len(teile) != 3 or teile[1] not in sozionik.TYPES:
        return None
    return teile[0], teile[1], teile[2]


def einladung_lesen_mit_status(code):
    """Wie einladung_lesen, aber (daten, db_fehler).

    Der Unterschied zaehlt: "Code gibt es nicht" darf die Einladung
    verwerfen, ein Datenbankausfall nicht - sonst geht sie still verloren.
    """
    if not statistik_eingerichtet() or not code:
        return None, False
    try:
        antwort = upstash([["GET", "sozionik:einladung:" + code]])
    except Exception as fehler:
        log.warning("Einladung nicht gelesen: %s", fehler)
        return None, True
    wert = antwort[0] if antwort else None
    if not wert or "|" not in str(wert):
        return None, False
    teile = str(wert).split("|")
    if len(teile) != 3 or teile[1] not in sozionik.TYPES:
        return None, False
    return (teile[0], teile[1], teile[2]), False


def _feedback_feld(passt):
    return "sozionik:feedback:ja" if passt else "sozionik:feedback:nein"


def feedback_schreiben(code, passt):
    """Nur zaehlen, wie oft ein Typ als passend oder nicht bewertet wurde."""
    if not statistik_eingerichtet():
        return False
    try:
        upstash([["HINCRBY", _feedback_feld(passt), code, 1]])
        return True
    except Exception as fehler:
        log.warning("Feedback nicht gezaehlt: %s", fehler)
        return False


def feedback_aendern(code, alt_passt, neu_passt):
    """Eine schon abgegebene Bewertung umhaengen, statt beide zu zaehlen."""
    if not statistik_eingerichtet():
        return False
    try:
        upstash([["HINCRBY", _feedback_feld(alt_passt), code, -1],
                 ["HINCRBY", _feedback_feld(neu_passt), code, 1]])
        return True
    except Exception as fehler:
        log.warning("Feedback nicht geaendert: %s", fehler)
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
        if laenge in (4, 6, 12):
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


def _bremse_ok(context, schluessel, sekunden=5):
    """Einfache Bremse gegen Knopf-Spam (Bildbau, Einladung, Galerie)."""
    jetzt = time.time()
    merkliste = context.bot_data.setdefault("bremsen", {})
    if jetzt - merkliste.get(schluessel, 0) < sekunden:
        return False
    merkliste[schluessel] = jetzt
    if len(merkliste) > 5000:
        for alt in [k for k, v in merkliste.items() if jetzt - v > 3600]:
            merkliste.pop(alt, None)
    return True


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
        gesamt, woche, verteilung, starts, einladungen, ohne_typ = await asyncio.to_thread(
            statistik_lesen)
    except Exception as fehler:
        log.warning("Statistik nicht gelesen: %s", fehler)
        await update.effective_message.reply_text(texte.ui(sprache, "stats_fehler"))
        return

    quote = ""
    if starts:
        # Abgeschlossen sind auch die Laeufe ohne eindeutigen Typ: der Nutzer
        # hat den Test beendet, nur eben ohne Ergebnis-Typ. Beides zusammen
        # gegen die gestarteten. Bei einem Reset mitten im Test oder einem
        # fehlgeschlagenen Zaehler kann der Abschluss ohne Start dastehen;
        # dann nicht ueber 100% luegen.
        quote = " (%d %%)" % min(100, int(round(100.0 * (gesamt + ohne_typ) / starts)))
    zeilen = [
        "<b>%s</b>" % texte.ui(sprache, "stats_titel"),
        texte.ui(sprache, "stats_gestartet", anzahl=starts),
        texte.ui(sprache, "stats_abgeschlossen", anzahl=gesamt, quote=quote),
        texte.ui(sprache, "stats_ohne_typ", anzahl=ohne_typ),
        texte.ui(sprache, "stats_einladungen", anzahl=einladungen),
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
        ja_gesamt = sum(paar[0] for paar in rueckmeldungen.values())
        nein_gesamt = sum(paar[1] for paar in rueckmeldungen.values())
        zeilen.append(texte.ui(sprache, "stats_bewertungen", ja=ja_gesamt, nein=nein_gesamt))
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
    "Delta": (126, 90, 17),   # gold; dunkler als #8C6414, damit der Kontrast
                              # auf dem getoenten Grund ueber 4,5:1 bleibt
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
    farbe = quadra_farbe(code)
    grund = grund_flaeche(farbe)

    tier = Image.open(io.BytesIO(assets.bild(code))).convert("RGB")
    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), grund)
    karte.paste(tier.resize((KARTE_BREITE, KARTE_FOTO), Image.LANCZOS), (0, 0))
    farbbalken(karte, KARTE_FOTO, farbe)

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    y = KARTE_FOTO + 32
    zeichner.text((KARTE_RAND, y), "SOZIONIK", font=assets.schrift(26, fett=True), fill=farbe)

    y += 40
    rollenzeile = "%s · %s" % (info["code"], info["rolle"])
    rollenschrift = passende_schrift(zeichner, rollenzeile, 70, innen, fett=True)
    zeichner.text((KARTE_RAND, y), rollenzeile, font=rollenschrift, fill=INK)

    y += int(rollenschrift.size * 1.25)
    tier_schrift = passende_schrift(zeichner, info["tier"], 56, innen)
    zeichner.text((KARTE_RAND, y), info["tier"], font=tier_schrift, fill=INK)

    y += int(tier_schrift.size * 1.3)
    infozeile = texte.ui(sprache, "karte_info", quadra=info["quadra"],
                         dual=info["dual"], konflikt=info["konflikt"])
    zeichner.text((KARTE_RAND, y), infozeile,
                  font=passende_schrift(zeichner, infozeile, 28, innen), fill=GRAU)

    y += 52
    zeichner.line([(KARTE_RAND, y), (KARTE_BREITE - KARTE_RAND, y)], fill=LINIE, width=2)

    y += 16
    zeichner.text((KARTE_RAND, y), texte.ui(sprache, "karte_staerken"),
                  font=assets.schrift(21, fett=True), fill=TEAL)
    y += 32
    staerken_schrift = assets.schrift(32)
    for zeile in umbrechen(zeichner, info["staerken"], staerken_schrift, innen)[:2]:
        zeichner.text((KARTE_RAND, y), zeile, font=staerken_schrift, fill=INK)
        y += 42

    y += 14
    zeichner.text((KARTE_RAND, y), texte.ui(sprache, "karte_schwaechen"),
                  font=assets.schrift(21, fett=True), fill=TEAL)
    y += 32
    schwaechen_schrift = assets.schrift(28)
    for zeile in umbrechen(zeichner, info["schwaechen"], schwaechen_schrift, innen)[:3]:
        zeichner.text((KARTE_RAND, y), zeile, font=schwaechen_schrift, fill=INK)
        y += 36

    # Der typische Satz des Typs, wenn noch Platz ist.
    y += 12
    if y < 1230:
        satz_schrift = assets.schrift(25)
        typischer = info.get("satz") or texte.quadra(sprache, info["quadra"])
        for zeile in umbrechen(zeichner, typischer, satz_schrift, innen)[:2]:
            zeichner.text((KARTE_RAND, y), zeile, font=satz_schrift, fill=INK)
            y += 34

    zeichner.line([(KARTE_RAND, 1300), (KARTE_BREITE - KARTE_RAND, 1300)], fill=LINIE, width=2)
    hinweis = texte.disclaimer_kurz(sprache)
    zeichner.text((KARTE_RAND, 1312), hinweis,
                  font=passende_schrift(zeichner, hinweis, 21, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1358), "t.me/SozionikBot",
                  font=assets.schrift(26, fett=True), fill=TEAL)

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


def grund_flaeche(farbe, anteil=0.07):
    """Kartenhintergrund: Sand, leicht in der Quadra-Farbe getoent."""
    return tuple(int(rund + (ziel - rund) * anteil) for rund, ziel in zip(SAND, farbe))


def achsen_balken(zeichner, y, achse, erster, zweiter, mittel, wort, farbe, innen,
                  sprache="de"):
    """Eine Achse als Balken, mit beiden Polen als Wort beschriftet.

    Oben links und rechts ueber dem Balken steht, wofuer die Seiten stehen
    (z.B. Extravertiert / Introvertiert), rechts daneben das Ergebnis.
    """
    spur_anfang, spur_ende = KARTE_RAND, KARTE_RAND + 540
    links_wort, rechts_wort = texte.pole(sprache, achse)
    klein = assets.schrift(23)
    zeichner.text((spur_anfang, y), links_wort, font=klein, fill=GRAU)
    breite = zeichner.textlength(rechts_wort, font=klein)
    zeichner.text((spur_ende - breite, y), rechts_wort, font=klein, fill=GRAU)

    balken = y + 36
    zeichner.rounded_rectangle([spur_anfang, balken, spur_ende, balken + 16],
                               radius=8, fill=TRACK)
    mitte = (spur_anfang + spur_ende) / 2.0
    anteil = max(-1.0, min(1.0, -mittel / 2.0))
    ende = mitte + anteil * (spur_ende - spur_anfang) / 2.0
    x0, x1 = sorted((mitte, ende))
    if x1 - x0 > 6:
        zeichner.rounded_rectangle([x0, balken - 3, x1, balken + 19], radius=10, fill=farbe)
    else:
        zeichner.ellipse([mitte - 11, balken - 4, mitte + 11, balken + 20], fill=farbe)
    zeichner.text((spur_ende + 26, balken - 9), wort,
                  font=passende_schrift(zeichner, wort, 27,
                                        KARTE_BREITE - KARTE_RAND - spur_ende - 26),
                  fill=GRAU)


def baue_ergebnis_karte(code, detail, sprache="de"):
    """Das Ergebnis als gestaltete Karte: Typ, Tier, Quadra, Achsen, Schwaechen."""
    info = texte.kurzinfo(code, sprache)
    farbe = quadra_farbe(code)
    grund = grund_flaeche(farbe)
    tier = Image.open(io.BytesIO(assets.bild(code))).convert("RGB")

    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), grund)
    karte.paste(tier.resize((KARTE_BREITE, 500), Image.LANCZOS), (0, 0))
    farbbalken(karte, 500, farbe)

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 530), "SOZIONIK", font=assets.schrift(26, fett=True), fill=farbe)

    rollenzeile = "%s · %s" % (info["code"], info["rolle"])
    rollenschrift = passende_schrift(zeichner, rollenzeile, 72, innen, fett=True)
    zeichner.text((KARTE_RAND, 566), rollenzeile, font=rollenschrift, fill=INK)

    tier_schrift = passende_schrift(zeichner, info["tier"], 52, innen)
    zeichner.text((KARTE_RAND, 660), info["tier"], font=tier_schrift, fill=INK)

    infozeile = texte.ui(sprache, "karte_info", quadra=info["quadra"],
                         dual=info["dual"], konflikt=info["konflikt"])
    zeichner.text((KARTE_RAND, 726), infozeile,
                  font=passende_schrift(zeichner, infozeile, 27, innen), fill=GRAU)

    zeichner.line([(KARTE_RAND, 772), (KARTE_BREITE - KARTE_RAND, 772)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 788), texte.ui(sprache, "achsen").upper(),
                  font=assets.schrift(21, fett=True), fill=TEAL)

    y = 820
    for achse, erster, zweiter in sozionik.AXES:
        mittel = detail.get(achse, {}).get("mittel", 0)
        wort = texte.intensitaet_wort(sprache, detail.get(achse, {}))
        achsen_balken(zeichner, y, achse, erster, zweiter, mittel, wort, farbe, innen,
                      sprache=sprache)
        y += 88

    zeichner.line([(KARTE_RAND, y + 6), (KARTE_BREITE - KARTE_RAND, y + 6)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, y + 22), texte.ui(sprache, "karte_schwaechen"),
                  font=assets.schrift(21, fett=True), fill=TEAL)
    schwaechen_schrift = assets.schrift(27)
    y += 52
    for zeile in umbrechen(zeichner, info["schwaechen"], schwaechen_schrift, innen)[:2]:
        zeichner.text((KARTE_RAND, y), zeile, font=schwaechen_schrift, fill=INK)
        y += 34

    zeichner.line([(KARTE_RAND, 1300), (KARTE_BREITE - KARTE_RAND, 1300)], fill=LINIE, width=2)
    hinweis = texte.disclaimer_kurz(sprache)
    zeichner.text((KARTE_RAND, 1312), hinweis,
                  font=passende_schrift(zeichner, hinweis, 21, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1358), "t.me/SozionikBot",
                  font=assets.schrift(26, fett=True), fill=TEAL)

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()


def dual_karte_caption(a, b, sprache="de"):
    """Kurze Bildunterschrift: Paar und Beziehung."""
    info = sozionik.beziehung(a, b)
    if info["dual"]:
        etikett = texte.ui(sprache, "relation_dual")
    elif info["konflikt"]:
        etikett = texte.ui(sprache, "relation_konflikt")
    elif info["gleich"]:
        etikett = texte.ui(sprache, "relation_gleich")
    else:
        etikett = texte.ui(sprache, "kein_dual_kurz")
    return "<b>%s + %s</b> \u00b7 %s" % (a, b, etikett)


def baue_dual_karte(a, b, sprache="de"):
    """Dual-Check als Bild: beide Tiere, die Beziehung und die vier Achsen."""
    info = sozionik.beziehung(a, b)
    typ_a = texte.typ(sprache, a)
    typ_b = texte.typ(sprache, b)
    farbe_a = quadra_farbe(a)
    farbe_b = quadra_farbe(b)

    links = Image.open(io.BytesIO(assets.bild(a))).convert("RGB")
    rechts = Image.open(io.BytesIO(assets.bild(b))).convert("RGB")
    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), SAND)
    halb = KARTE_BREITE // 2
    karte.paste(links.resize((halb, 560), Image.LANCZOS), (0, 0))
    karte.paste(rechts.resize((halb, 560), Image.LANCZOS), (halb, 0))
    farbbalken(karte, 560, farbe_a)

    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 606), "SOZIONIK", font=assets.schrift(26, fett=True),
                  fill=farbe_a)

    namenszeile = "%s %s + %s %s" % (a, typ_a["tier"], b, typ_b["tier"])
    zeichner.text((KARTE_RAND, 646), namenszeile,
                  font=passende_schrift(zeichner, namenszeile, 46, innen, fett=True), fill=INK)

    if info["dual"]:
        etikett = texte.ui(sprache, "relation_dual")
    elif info["konflikt"]:
        etikett = texte.ui(sprache, "relation_konflikt")
    elif info["gleich"]:
        etikett = texte.ui(sprache, "relation_gleich")
    else:
        etikett = ""
    if not etikett:
        # Auch ohne besondere Beziehung steht hier etwas, sonst wirkt die Karte leer.
        etikett = texte.ui(sprache, "kein_dual_kurz")
        zeichner.text((KARTE_RAND, 732), etikett,
                      font=passende_schrift(zeichner, etikett, 44, innen, fett=True), fill=TEAL)
    else:
        zeichner.text((KARTE_RAND, 726), etikett,
                      font=passende_schrift(zeichner, etikett, 56, innen, fett=True), fill=TEAL)

    rollenzeile = "%s - %s" % (typ_a["rolle"], typ_b["rolle"])
    zeichner.text((KARTE_RAND, 802), rollenzeile,
                  font=passende_schrift(zeichner, rollenzeile, 30, innen), fill=GRAU)

    zeichner.line([(KARTE_RAND, 852), (KARTE_BREITE - KARTE_RAND, 852)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 872), texte.ui(sprache, "achsen_paar").upper(),
                  font=assets.schrift(22, fett=True), fill=TEAL)

    # Legende rechts: ein Punkt je Person in ihrer Quadra-Farbe.
    legende_y = 878
    x = KARTE_BREITE - KARTE_RAND
    # Wie auf den Achsen: erste Person voller Punkt, zweite als Ring.
    for code, farbe, gefuellt in ((b, farbe_b, False), (a, farbe_a, True)):
        breite = zeichner.textlength(code, font=assets.schrift(24, fett=True))
        x -= breite
        zeichner.text((x, legende_y), code, font=assets.schrift(24, fett=True), fill=farbe)
        x -= 30
        if gefuellt:
            zeichner.ellipse([x, legende_y + 4, x + 16, legende_y + 20], fill=farbe)
        else:
            zeichner.ellipse([x, legende_y + 4, x + 16, legende_y + 20],
                             fill=SAND, outline=farbe, width=3)
        x -= 24

    spur_anfang, spur_ende = KARTE_RAND + 110, KARTE_RAND + 700
    breite_spur = spur_ende - spur_anfang
    buchstaben_a = sozionik.achsen(a)
    buchstaben_b = sozionik.achsen(b)

    y = 922
    for achse, erster, zweiter in sozionik.AXES:
        zeichner.text((KARTE_RAND, y - 12), "%s/%s" % (erster, zweiter),
                      font=assets.schrift(30, fett=True), fill=INK)
        zeichner.rounded_rectangle([spur_anfang, y, spur_ende, y + 16], radius=8, fill=TRACK)
        stelle_a = buchstaben_a[[name for name, _, _ in sozionik.AXES].index(achse)]
        stelle_b = buchstaben_b[[name for name, _, _ in sozionik.AXES].index(achse)]
        # Erste Person: voller Punkt. Zweite Person: Ring. So bleibt es auch
        # bei zwei gleichen Quadra-Farben unterscheidbar.
        for buchstabe, farbe, versatz, gefuellt in ((stelle_a, farbe_a, 2, True),
                                                    (stelle_b, farbe_b, 14, False)):
            anteil = 0.12 if buchstabe == erster else 0.88
            mx = spur_anfang + anteil * breite_spur
            my = y + versatz
            zeichner.ellipse([mx - 13, my - 13, mx + 13, my + 13], fill=SAND)
            if gefuellt:
                zeichner.ellipse([mx - 10, my - 10, mx + 10, my + 10], fill=farbe)
            else:
                zeichner.ellipse([mx - 10, my - 10, mx + 10, my + 10], fill=SAND, outline=farbe, width=4)
        y += 68

    zeichner.line([(KARTE_RAND, 1200), (KARTE_BREITE - KARTE_RAND, 1200)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 1218), texte.ui(sprache, "karte_disclaimer_1"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_1"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1260), texte.ui(sprache, "karte_disclaimer_2"),
                  font=passende_schrift(zeichner, texte.ui(sprache, "karte_disclaimer_2"),
                                        32, innen), fill=GRAU)
    zeichner.text((KARTE_RAND, 1320), "t.me/SozionikBot",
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

    satz = texte.tagesimpuls(sprache, heute_lokal())
    satz_schrift = assets.schrift(40)
    y = 1024
    for zeile in umbrechen(zeichner, satz, satz_schrift, innen)[:4]:
        zeichner.text((KARTE_RAND, y), zeile, font=satz_schrift, fill=INK)
        y += 52

    heute = heute_lokal().strftime("%d.%m.%Y")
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
    """Titelbild fuer den ersten Start: Wortmarke, Versprechen, alle 16 Tiere.

    Die Tiere stehen als 4x4-Raster da: so sind sie doppelt so gross wie in
    zwei Reihen zu acht, und die Leerflaechen verschwinden.
    """
    karte = Image.new("RGB", (KARTE_BREITE, KARTE_HOEHE), SAND)
    zeichner = ImageDraw.Draw(karte)
    innen = KARTE_BREITE - 2 * KARTE_RAND

    zeichner.text((KARTE_RAND, 62), "SOZIONIK", font=assets.schrift(28, fett=True), fill=TEAL)
    zeichner.line([(KARTE_RAND, 108), (KARTE_BREITE - KARTE_RAND, 108)], fill=LINIE, width=2)

    titel = texte.ui(sprache, "cover_titel")
    for groesse in (68, 60, 52, 46):
        titelschrift = assets.schrift(groesse, fett=True)
        zeilen = umbrechen(zeichner, titel, titelschrift, innen)
        if len(zeilen) <= 2:
            break
    y = 130
    for zeile in zeilen:
        zeichner.text((KARTE_RAND, y), zeile, font=titelschrift, fill=INK)
        y += int(titelschrift.size * 1.12)

    unter = texte.ui(sprache, "cover_untertitel")
    zeichner.text((KARTE_RAND, y + 14), unter,
                  font=passende_schrift(zeichner, unter, 30, innen), fill=GRAU)

    schritte = texte.ui(sprache, "cover_schritte")
    zeichner.text((KARTE_RAND, y + 60), schritte,
                  font=passende_schrift(zeichner, schritte, 24, innen), fill=GRAU)

    luecke = 14
    kante = (innen - 3 * luecke) // 4
    start_y = y + 104
    for i, code in enumerate(sozionik.TYPES):
        reihe, spalte = divmod(i, 4)
        bild = Image.open(io.BytesIO(assets.bild(code))).convert("RGB")
        bild = bild.resize((kante, kante), Image.LANCZOS)
        x = KARTE_RAND + spalte * (kante + luecke)
        yy = start_y + reihe * (kante + luecke)
        karte.paste(bild, (x, yy))

    zeichner.line([(KARTE_RAND, 1310), (KARTE_BREITE - KARTE_RAND, 1310)], fill=LINIE, width=2)
    zeichner.text((KARTE_RAND, 1322), "t.me/SozionikBot",
                  font=assets.schrift(26, fett=True), fill=TEAL)
    hinweis = texte.disclaimer_kurz(sprache)
    zeichner.text((KARTE_RAND, 1368), hinweis,
                  font=passende_schrift(zeichner, hinweis, 20, innen), fill=GRAU)

    puffer = io.BytesIO()
    karte.save(puffer, "JPEG", quality=90, optimize=True)
    return puffer.getvalue()



def antwort_tastatur(index, sprache="de", lauf=""):
    """Fuenf Antworten untereinander, ab der zweiten Frage mit Zurueck-Knopf.

    Die Lauf-Kennung steckt in jedem Knopf. Damit sind Knoepfe aus einem alten
    Durchlauf wertlos, statt heimlich eine neue Frage zu beantworten.
    """
    reihen = [
        [InlineKeyboardButton(label, callback_data="a:%s:%d:%d" % (lauf, index, position))]
        for position, label in enumerate(texte.antworten(sprache))
    ]
    if index > 0:
        reihen.append([InlineKeyboardButton(texte.ui(sprache, "zurueck_frage"),
                                            callback_data="z:%s" % lauf)])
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


async def senden_mit_geduld(funktion, *args, **kwargs):
    """Senden und bei Telegrams Ratenlimit einmal kurz warten.

    Telegram erlaubt pro Chat etwa eine Nachricht pro Sekunde. Wer sehr
    schnell antwortet, kann das Limit treffen; dann nicht die Frage verlieren,
    sondern nach der von Telegram genannten Pause noch einmal senden.
    """
    try:
        return await funktion(*args, **kwargs)
    except RetryAfter as fehler:
        warte = getattr(fehler, "retry_after", 2)
        sekunden = warte.total_seconds() if hasattr(warte, "total_seconds") else float(warte or 2)
        sekunden = max(1.0, min(sekunden, 10.0))
        log.warning("Telegram bittet um %.0f Sekunden Pause, Nachricht wird wiederholt.", sekunden)
        await asyncio.sleep(sekunden)
        return await funktion(*args, **kwargs)


async def frage_schicken(update, context, position, kopf="", neu=False):
    """Eine Frage zeigen.

    neu=True schickt sie als neue Nachricht, statt eine aeltere zu ersetzen.
    Das braucht der Testbeginn: Titelbild und Erklaerung kommen als neue
    Nachrichten, und die Frage muss danach die juengste im Chat sein. Wuerde
    sie stattdessen eine aeltere Nachricht ersetzen, stuende sie ueber dem
    Titelbild und man muesste hochscrollen.
    """
    fragen = context.user_data.get("fragen") or []
    sprache = sprache_von(context)
    text = frage_text(position, fragen, sprache)
    if kopf:
        # Steht im selben Feld ueber der Frage, damit die Reihenfolge im Chat
        # stimmt (ein spaeter geschickter Hinweis landete unter der Frage).
        text = kopf + "\n\n" + text
    tastatur = antwort_tastatur(position, sprache, context.user_data.get("lauf", ""))
    if neu or update.callback_query is None:
        await senden_mit_geduld(
            context.bot.send_message,
            chat_id=update.effective_chat.id, text=text, reply_markup=tastatur,
        )
        context.user_data["frage_gezeigt"] = position
        return
    try:
        await senden_mit_geduld(
            update.callback_query.edit_message_text, text, reply_markup=tastatur
        )
    except Exception as fehler:
        # Zwei Klicks gleichzeitig oder eine Bildnachricht: dann lieber neu
        # schicken, als die Frage zu verlieren.
        log.info("Frage nicht ersetzt, neu geschickt: %s", fehler)
        await context.bot.send_message(
            chat_id=update.effective_chat.id, text=text, reply_markup=tastatur
        )
    context.user_data["frage_gezeigt"] = position


def laenge_tastatur(sprache):
    """Die drei Laengen als Knoepfe."""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(texte.ui(sprache, "laenge_mini"), callback_data="l:4")],
        [InlineKeyboardButton(texte.ui(sprache, "laenge_kurz"), callback_data="l:6")],
        [InlineKeyboardButton(texte.ui(sprache, "laenge_lang"), callback_data="l:12")],
    ])


async def laenge_fragen(update, context):
    """Kurz (24 Fragen) oder genau (48) fragen."""
    sprache = sprache_von(context)
    tastatur = laenge_tastatur(sprache)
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
    context.user_data["lauf"] = secrets.token_hex(2)
    context.user_data["fragen"] = sozionik.waehle_fragen(pro_achse)
    context.user_data["nachfragen"] = 0
    context.user_data.pop("nachgefragt", None)
    # Titelbild und der ganze Erklaertext in einer Nachricht, damit am Anfang
    # alles steht: was das ist, wie lange es dauert und was danach kommt.
    try:
        await context.bot.send_photo(
            chat_id=update.effective_chat.id,
            photo=io.BytesIO(await asyncio.to_thread(cover_bild, sprache)),
            caption=begruessung(sprache, pro_achse),
        )
    except Exception as fehler:
        log.warning("Titelbild nicht gesendet: %s", fehler)
        await context.bot.send_message(
            chat_id=update.effective_chat.id, text=begruessung(sprache, pro_achse)
        )
    # Wichtig: als neue Nachricht, damit die Frage unter dem Titelbild steht.
    await frage_schicken(update, context, 0, neu=True)


async def laenge_gewaehlt(update, context, wert):
    query = update.callback_query
    sprache = sprache_von(context)
    try:
        pro_achse = int(wert)
    except (TypeError, ValueError):
        await query.answer()
        return
    if pro_achse not in (4, 6, 12):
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


def _sitzungen_aufraeumen(context):
    """Sitzungen, die seit 30 Tagen nichts getan haben, aus dem Speicher
    werfen. Typ und Profil stehen in der Datenbank und kommen bei Bedarf
    zurueck; sonst waechst user_data mit jedem Nutzer fuer immer.
    Laeuft hoechstens einmal pro Stunde, angestossen vom naechsten Update.
    """
    jetzt = time.time()
    if jetzt - context.bot_data.get("sitzungen_aufgeraeumt", 0) < 3600:
        return
    context.bot_data["sitzungen_aufgeraeumt"] = jetzt
    anwendung = getattr(context, "application", None)
    sitzungen = getattr(anwendung, "user_data", None)
    if not isinstance(sitzungen, dict):
        return
    for kennung in list(sitzungen):
        daten = sitzungen.get(kennung) or {}
        if jetzt - daten.get("zuletzt", jetzt) > 30 * 24 * 3600:
            sitzungen.pop(kennung, None)


async def profil_vorladen(update, context):
    """Gespeicherte Sprache und Laenge holen, bevor ein Befehl antwortet.

    Nach einem Neustart ist die Sitzung leer. Ohne diesen Schritt antworten
    /hilfe und die anderen Befehle dann auf Deutsch, auch wenn jemand vorher
    Russisch gewaehlt hat. Laeuft als Vorstufe vor allen anderen Handlern.
    """
    context.user_data["zuletzt"] = time.time()
    _sitzungen_aufraeumen(context)
    if context.user_data.get("vergessen_am"):
        # Nach /vergessen nichts aus der Datenbank zurueckholen, auch wenn
        # ein paralleler Aufruf das Profil noch gelesen hatte.
        return
    if context.user_data.get("sprache") and context.user_data.get("pro_achse"):
        return
    user = update.effective_user
    chat = update.effective_chat
    if not user or (chat is not None and getattr(chat, "type", "private") != "private"):
        return
    if not statistik_eingerichtet():
        return
    profil = await asyncio.to_thread(profil_lesen, user.id)
    for schluessel in ("sprache", "pro_achse"):
        if profil.get(schluessel) and not context.user_data.get(schluessel):
            context.user_data[schluessel] = profil[schluessel]


async def start(update, context):
    # /start ist ein bewusster Neustart: ab hier duerfen Knoepfe und Profil
    # wieder gelten. Alte Knoepfe vor dem /start bleiben gesperrt.
    context.user_data.pop("vergessen_am", None)
    # Deep-Link: t.me/SozionikBot?start=<code> kommt als erstes Argument an.
    eingeladen = False
    if context.args:
        code = str(context.args[0]).strip()
        if re.fullmatch(r"[A-Za-z0-9_-]{4,32}", code or ""):
            # Nicht jeder Startparameter ist eine Einladung: ein Werbelink wie
            # ?start=tiktok wuerde sonst behaupten, jemand habe eingeladen.
            # Nur ein Code, den die Datenbank kennt, zaehlt.
            daten, db_fehler = await asyncio.to_thread(
                einladung_lesen_mit_status, code)
            if daten and update.effective_user \
                    and str(daten[0]) == str(update.effective_user.id):
                # Eigener Link: kein Vergleich mit sich selbst, kein Hinweis.
                daten = None
            if daten or db_fehler:
                # db_fehler heisst: gerade nicht pruefbar. Code trotzdem
                # merken und am Testende erneut pruefen, statt die Einladung
                # still zu verlieren. Der Hinweis an den Gast muss vor dem
                # Test stehen, sonst erfaehrt er nicht, dass sein Typ
                # weitergegeben wird.
                context.user_data["einladung_von"] = code
                context.user_data["einladung_bis"] = time.time() + 24 * 3600
                context.user_data.pop("einladung_hingewiesen", None)
                eingeladen = True
    if (not context.user_data.get("sprache") or not context.user_data.get("pro_achse")) \
            and update.effective_user:
        profil = await asyncio.to_thread(profil_lesen, update.effective_user.id)
        for schluessel in ("sprache", "pro_achse"):
            if profil.get(schluessel) and not context.user_data.get(schluessel):
                context.user_data[schluessel] = profil[schluessel]

    if not context.user_data.get("sprache"):
        # Noch keine Sprache gewaehlt: der Einladungshinweis steht deshalb in
        # allen vier Sprachen da, nicht nur auf Deutsch.
        kopf = texte.TEXTE["einladung_kontext"] + "\n\n" if eingeladen else ""
        await update.effective_message.reply_text(
            kopf + texte.TEXTE["start_kontext"] + "\n\n" + SPRACHWAHL,
            reply_markup=sprache_tastatur(),
        )
        return
    if eingeladen:
        context.user_data["einladung_hingewiesen"] = True
        await update.effective_message.reply_text(
            texte.ui(sprache_von(context), "einladung_hinweis")
        )
    if not context.user_data.get("pro_achse"):
        await laenge_fragen(update, context)
        return
    await test_starten(update, context)


async def sprache_befehl(update, context):
    """/sprache: Sprache jederzeit neu waehlen."""
    await update.effective_message.reply_text(
        SPRACHWAHL, reply_markup=sprache_tastatur()
    )


async def laenge_befehl(update, context):
    """/laenge: Laenge des Tests jederzeit neu waehlen."""
    sprache = sprache_von(context)
    await update.effective_message.reply_text(
        texte.ui(sprache, "laenge_frage"), reply_markup=laenge_tastatur(sprache)
    )


async def ueber(update, context):
    """/ueber: was Sozionik ist, kurz und ehrlich eingeordnet."""
    await update.effective_message.reply_text(
        texte.ui(sprache_von(context), "ueber")
    )


async def datenschutz(update, context):
    """/datenschutz: was gespeichert wird und was nicht.

    Die Kontaktzeile erscheint nur, wenn in Render KONTAKT_MAIL gesetzt ist.
    So laesst sich die Adresse spaeter nachtragen, ohne Code zu aendern.
    """
    sprache = sprache_von(context)
    text = texte.ui(sprache, "datenschutz")
    kontakt = os.environ.get("KONTAKT_MAIL", "").strip()
    if kontakt:
        text += "\n" + texte.ui(sprache, "datenschutz_kontakt", mail=kontakt)
    await update.effective_message.reply_text(text)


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
    if context.user_data.get("einladung_von") and not context.user_data.get("einladung_hingewiesen"):
        # Vor der Sprachwahl stand der Hinweis sprachneutral da; jetzt in der
        # gewaehlten Sprache, damit er nicht nur ueberflogen wird.
        context.user_data["einladung_hingewiesen"] = True
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=texte.ui(sprache, "einladung_hinweis"),
        )
    if context.user_data.get("fragen"):
        # Mitten im Test: nur die Sprache wechseln. Frueher wurde hier wieder
        # nach der Laenge gefragt, und die Antwort darauf hat den laufenden
        # Test verworfen. Jetzt kommt die naechste Frage in der neuen Sprache.
        # Geprueft wird "fragen", nicht "answers": direkt nach dem Start gibt
        # es noch keine Antwort, aber der Test laeuft schon.
        offen = naechste_frage(context.user_data.get("answers") or {})
        if offen is not None:
            await frage_schicken(update, context, offen)
            return
    await laenge_fragen(update, context)


async def erneut(update, context):
    sprache = sprache_von(context)
    if not context.user_data.get("pro_achse"):
        await laenge_fragen(update, context)
        return
    pro_achse = context.user_data["pro_achse"]
    context.user_data["answers"] = {}
    context.user_data["lauf"] = secrets.token_hex(2)
    context.user_data["fragen"] = sozionik.waehle_fragen(pro_achse)
    context.user_data["nachfragen"] = 0
    context.user_data.pop("nachgefragt", None)
    hinweis = texte.ui(sprache, "erneut")
    if update.effective_message is not None:
        await update.effective_message.reply_text(hinweis)
    else:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=hinweis)
    await frage_schicken(update, context, 0, neu=True)


async def freitext(update, context):
    """Alles, was kein Befehl ist.

    Eine normale Nachricht soll den Einstieg ausloesen, nicht eine Belehrung:
    dann muss niemand /start tippen, ein "Hallo" reicht. Wer schon mittendrin
    ist oder sein Ergebnis hat, bekommt weiter den kurzen Hinweis, damit ein
    "Danke" nicht ungefragt einen neuen Test startet.
    """
    sprache = sprache_von(context)
    nachricht = getattr(update.effective_message, "text", "") or ""
    if nachricht.startswith("/"):
        # Ein unbekannter Befehl ist kein "Hallo": kurzer Hinweis statt
        # Teststart, sonst startet ein Tippfehler wie /stat einen Test.
        await update.effective_message.reply_text(
            texte.ui(sprache, "freitext"),
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(texte.ui(sprache, "nochmal_knopf"), callback_data="n:0")
            ]]),
        )
        return
    laeuft = bool(context.user_data.get("lauf"))
    eigene = context.user_data.get("mein_typ")
    if not laeuft and not eigene and update.effective_user:
        # Schon mal getestet, aber in dieser Sitzung noch nicht? Dann nicht
        # ungefragt neu starten.
        eigene = await asyncio.to_thread(typ_lesen, update.effective_user.id)
        if eigene:
            context.user_data["mein_typ"] = eigene
    if not laeuft and not eigene:
        # Gleicher Weg wie /start: Sprachwahl, Laengenfrage oder direkt der Test.
        await start(update, context)
        return
    # Wer schon ein Ergebnis hat: kein ungefragter Neustart, aber ein Knopf,
    # damit "Hallo" trotzdem weiterhilft.
    await update.effective_message.reply_text(
        texte.ui(sprache, "freitext"),
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(texte.ui(sprache, "nochmal_knopf"), callback_data="n:0")
        ]]),
    )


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
    _BOT_BEREIT["seit"] = time.time()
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
    # Text auf dem Startbildschirm, bevor jemand /start tippt.
    for sprache in texte.SPRACHEN:
        try:
            await app.bot.set_my_description(
                texte.BESCHREIBUNG.get(sprache, texte.BESCHREIBUNG["de"]),
                language_code=sprache,
            )
            await app.bot.set_my_short_description(
                texte.KURZBESCHREIBUNG.get(sprache, texte.KURZBESCHREIBUNG["de"]),
                language_code=sprache,
            )
        except Exception as fehler:
            log.info("Beschreibung (%s) nicht gesetzt: %s", sprache, fehler)


async def abbrechen(update, context):
    sprache = sprache_von(context)
    context.user_data.pop("answers", None)
    context.user_data.pop("fragen", None)
    context.user_data.pop("nachfragen", None)
    context.user_data.pop("nachgefragt", None)
    # Auch die Lauf-Kennung: sonst haelt der Bot den Test fuer laufend und
    # eine normale Nachricht startet danach keinen neuen Einstieg.
    context.user_data.pop("lauf", None)
    # Eine gemerkte Einladung gehoert zu diesem Lauf: /abbrechen verwirft sie,
    # sonst schickt ein spaeterer Lauf irgendwann einen Typ an den Einlader.
    context.user_data.pop("einladung_von", None)
    context.user_data.pop("einladung_bis", None)
    context.user_data.pop("einladung_hingewiesen", None)
    context.user_data.pop("frage_gezeigt", None)
    await update.effective_message.reply_text(texte.ui(sprache, "abgebrochen"))


async def zaehler(update, context):
    """/zaehler: die Trichter-Zaehler vor einem neuen Test auf null setzen."""
    sprache = sprache_von(context)
    if not ist_admin(update):
        await update.effective_message.reply_text(texte.ui(sprache, "stats_verboten"))
        return
    if not statistik_eingerichtet():
        await update.effective_message.reply_text(
            texte.ui(sprache, "stats_nicht_eingerichtet"))
        return
    try:
        gesamt, woche, verteilung, starts, einladungen, ohne_typ = await asyncio.to_thread(
            statistik_lesen)
    except Exception as fehler:
        log.warning("Zaehler nicht gelesen: %s", fehler)
        await update.effective_message.reply_text(texte.ui(sprache, "stats_fehler"))
        return
    tastatur = InlineKeyboardMarkup([[
        InlineKeyboardButton(texte.ui(sprache, "zaehler_ja"), callback_data="zz:0"),
        InlineKeyboardButton(texte.ui(sprache, "zaehler_nein"), callback_data="zz:1"),
    ]])
    await update.effective_message.reply_text(
        texte.ui(sprache, "zaehler_text", starts=starts, gesamt=gesamt,
                 einladungen=einladungen),
        reply_markup=tastatur,
    )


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
    daten = await asyncio.to_thread(baue_tageskarte, code, sprache)
    await context.bot.send_photo(
        chat_id=update.effective_chat.id,
        photo=io.BytesIO(daten),
        caption="%s \u00b7 %s \u2013 %s" % (
            texte.ui(sprache, "tageskarte_titel"), code,
            texte.typ(sprache, code)["rolle"]),
    )


async def vergessen(update, context):
    """/vergessen: alles vergessen, was der Bot ueber diesen Nutzer weiss.

    Wichtig: nicht nur der Typ in der Datenbank, sondern auch alles in der
    laufenden Sitzung. Sonst merkt sich der Bot die gewaehlte Sprache weiter
    und /start fragt danach keine Sprache mehr - der Bot wirkt dann wie neu,
    verhaelt sich aber nicht so.
    """
    sprache = sprache_von(context)
    for schluessel in ("mein_typ", "sprache", "pro_achse", "answers", "fragen",
                       "lauf", "nachfragen", "nachgefragt", "start_gezaehlt",
                       "einladung_von", "einladung_hingewiesen", "partner",
                       "feedback", "einladung_bis", "frage_gezeigt"):
        context.user_data.pop(schluessel, None)
    # Grabstein: alte Knoepfe duerfen nichts neu anlegen, und das Profil
    # wird nicht zurueckgeladen. /start hebt ihn bewusst wieder auf.
    context.user_data["vergessen_am"] = time.time()
    geklappt = True
    if update.effective_user and statistik_eingerichtet():
        # Jede Loeschung einzeln pruefen. "Geloescht" darf nur dastehen, wenn
        # die Datenbank wirklich geantwortet hat - beim Datenschutz ist eine
        # falsche Erfolgsmeldung schlimmer als eine Fehlermeldung.
        if not await asyncio.to_thread(typ_loeschen, update.effective_user.id):
            geklappt = False
        if not await asyncio.to_thread(profil_loeschen, update.effective_user.id):
            geklappt = False
        # Auch die Einladungs-Codes dieses Nutzers, sonst blieben dort
        # Telegram-Nummer und Typ bis zu 30 Tage liegen.
        if await asyncio.to_thread(einladungen_loeschen, update.effective_user.id) is None:
            geklappt = False
    if geklappt:
        await update.effective_message.reply_text(texte.ui(sprache, "vergessen_weg"))
    else:
        await update.effective_message.reply_text(texte.ui(sprache, "vergessen_fehler"))


async def galerie_zeigen(update, context, code):
    """Eine Typkarte als Bild, mit Pfeilen zum Durchblaettern."""
    query = update.callback_query
    sprache = sprache_von(context)
    if query is not None:
        await query.answer()
    eintrag = texte.typ(sprache, code)
    caption = "<b>%s \u2013 %s</b> \u00b7 %s" % (code, eintrag["rolle"], eintrag["tier"])
    daten = await asyncio.to_thread(baue_karte, code, sprache)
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
    if len(teile) != 4:
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return
    if teile[1] != context.user_data.get("lauf"):
        # Knopf aus einem alten Durchlauf: nicht auf die neue Frage anwenden.
        await query.answer(texte.ui(sprache, "alter_lauf"), show_alert=True)
        return
    try:
        position, antwort_index = int(teile[2]), int(teile[3])
    except ValueError:
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return

    if not (0 <= position < len(fragen)) or not (
        0 <= antwort_index < len(sozionik.ANSWER_VALUES)
    ):
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return

    if position in answers:
        # Ging die naechste Frage verloren (Sendefehler, abgelaufener
        # Callback), zeigt ein erneuter Tipp sie wieder, statt die Sitzung
        # mit "schon beantwortet" haengen zu lassen.
        offen = naechste_frage(answers)
        if offen is not None and context.user_data.get("frage_gezeigt") != offen:
            await query.answer()
            await frage_schicken(update, context, offen)
            return
        if offen is None and len(answers) >= len(fragen):
            await query.answer()
            await ergebnis(update, context)
            return
        await query.answer(texte.ui(sprache, "schon_beantwortet"))
        return

    answers[position] = sozionik.ANSWER_VALUES[antwort_index]
    # Erst den Callback bestaetigen, dann die Datenbank: ein langsamer
    # Zaehler darf den Knopf nicht ablaufen lassen.
    await query.answer()
    # Anonymer Zaehler: ein Durchlauf zaehlt als begonnen, sobald die erste
    # Antwort da ist. Wer den Test nur aufschlaegt oder zweimal "Nochmal"
    # drueckt, verzerrt die Quote damit nicht.
    if context.user_data.get("start_gezaehlt") != context.user_data.get("lauf"):
        context.user_data["start_gezaehlt"] = context.user_data.get("lauf")
        await asyncio.to_thread(zaehlen, "sozionik:starts")

    if len(answers) >= len(fragen):
        await ergebnis(update, context)
    else:
        await frage_schicken(update, context, naechste_frage(answers))


async def eine_zurueck(update, context, lauf=""):
    """Eine Frage zurueck: die letzte Antwort verwerfen und neu zeigen."""
    query = update.callback_query
    sprache = sprache_von(context)
    if lauf != context.user_data.get("lauf"):
        await query.answer(texte.ui(sprache, "alter_lauf"), show_alert=True)
        return
    answers = context.user_data.get("answers")
    if not answers:
        await query.answer(texte.ui(sprache, "bitte_start"), show_alert=True)
        return
    letzte = max(answers)
    answers.pop(letzte)
    await query.answer()
    await frage_schicken(update, context, letzte)


async def unklar_senden(update, context, offene):
    """Kein Typ nennen: alle vier Achsen offen (offene leer) oder zwei bis drei."""
    sprache = sprache_von(context)
    # Auch ein Lauf ohne eindeutigen Typ ist abgeschlossen. Eigener Zaehler,
    # damit die Quote in /stats nicht so aussieht, als waeren diese Laeufe
    # haengen geblieben.
    await asyncio.to_thread(zaehlen, "sozionik:ohne_typ")
    if len(offene) >= 4:
        # Alle vier Achsen offen: dafuer gibt es den ausfuehrlichen Text.
        text = texte.build_unklar_text(sprache)
    elif offene:
        text = texte.build_unklar_teil(sprache, offene)
    else:
        text = texte.build_unklar_text(sprache)
    try:
        await update.callback_query.edit_message_text(
            texte.ui(sprache, "fertig", anzahl=len(context.user_data.get("fragen") or []))
        )
    except Exception:
        pass
    # Zustand vor dem Senden raeumen: scheitert das Senden, haengt die
    # Sitzung nicht in einem fertigen Lauf fest.
    context.user_data.pop("answers", None)
    context.user_data.pop("fragen", None)
    context.user_data.pop("nachfragen", None)
    context.user_data.pop("frage_gezeigt", None)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=text,
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(texte.ui(sprache, "nochmal_knopf"), callback_data="n:0")
        ]]),
    )


async def ergebnis(update, context):
    sprache = sprache_von(context)
    answers = context.user_data.get("answers", {})
    fragen = context.user_data.get("fragen") or []
    code, detail = sozionik.evaluate(answers, fragen)

    # Hebt sich eine Achse genau auf, waere der Buchstabe geraten (es gewinnt
    # sonst immer der zweite). Statt zu raten, wird nachgefragt: bis zu zwei
    # Zusatzfragen, je eine pro offener Achse.
    offene = sozionik.offene_achsen(detail)
    nachfragen = context.user_data.get("nachfragen", 0)
    if offene and nachfragen < 2:
        # Jede offene Achse hoechstens einmal nachfragen. Vorher lief ein
        # Zaehler ueber die Liste; schrumpfte sie zwischendurch, wurde eine
        # Achse uebersprungen. Bleibt nur eine Achse offen, gehen beide
        # Zusatzfragen dorthin.
        gefragt = context.user_data.setdefault("nachgefragt", [])
        kandidaten = [a for a in offene if a not in gefragt] or offene
        achse = kandidaten[0]
        index = sozionik.zusatzfrage(fragen, achse)
        if index is not None:
            gefragt.append(achse)
            context.user_data["nachfragen"] = nachfragen + 1
            fragen.append(index)
            await frage_schicken(update, context, len(fragen) - 1,
                                 kopf=texte.ui(sprache, "nachfrage"))
            return

    # Zwei oder mehr offene Achsen: daraus wuerden mehrere Typen folgen, also
    # nennt der Bot keinen (auch nicht auf der teilbaren Karte).
    if len(offene) >= 2:
        await unklar_senden(update, context, offene)
        return

    text = texte.build_result_text(code, detail, anzahl=len(fragen), sprache=sprache)

    try:
        await update.callback_query.edit_message_text(
            texte.ui(sprache, "fertig", anzahl=len(fragen))
        )
    except Exception:  # Nachricht zu alt oder unveraendert: nicht schlimm
        pass

    # Heben sich alle vier Achsen auf, waere jeder Typ geraten. Dann sagt der
    # Bot das, statt einen Typ zu nennen (bei Gleichstand gewinnt sonst immer
    # der zweite Buchstabe, also I, S, F, P - und damit immer SEI).
    ausgeglichen = all(sozionik.ist_grenzfall(detail[achse]["mittel"],
                                              detail[achse].get("anzahl"))
                       for achse, _, _ in sozionik.AXES)
    if ausgeglichen:
        await unklar_senden(update, context, [])
        return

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

    # Zustand vor dem Senden festhalten und raeumen: scheitert das Foto,
    # haengt die Sitzung nicht, und das Ergebnis kommt als Text.
    context.user_data["mein_typ"] = code
    context.user_data.pop("answers", None)
    context.user_data.pop("fragen", None)
    context.user_data.pop("nachfragen", None)
    context.user_data.pop("frage_gezeigt", None)
    try:
        if caption_laenge(text) <= 1024:  # 1024 UTF-16-Einheiten erlaubt Telegram
            await context.bot.send_photo(
                chat_id=chat,
                photo=io.BytesIO(await asyncio.to_thread(
                    baue_ergebnis_karte, code, detail, sprache)),
                caption=text,
                parse_mode="HTML",
                reply_markup=knopf,
            )
        else:
            await context.bot.send_photo(
                chat_id=chat,
                photo=io.BytesIO(await asyncio.to_thread(
                    baue_ergebnis_karte, code, detail, sprache)),
                caption="<b>%s – %s</b> · %s" % (
                    code, texte.typ(sprache, code)["rolle"],
                    texte.typ(sprache, code)["tier"]),
                parse_mode="HTML",
            )
            await context.bot.send_message(
                chat_id=chat, text=text, parse_mode="HTML", reply_markup=knopf
            )
    except Exception as fehler:
        log.warning("Ergebnis-Karte nicht gesendet, Text stattdessen: %s", fehler)
        await context.bot.send_message(
            chat_id=chat, text=text, parse_mode="HTML", reply_markup=knopf
        )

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
    code = context.user_data.get("einladung_von")
    if not code:
        return
    if time.time() > context.user_data.get("einladung_bis", 0):
        # Eine Einladung von vor Wochen darf nicht ploetzlich einen Typ an
        # den Einlader schicken.
        context.user_data.pop("einladung_von", None)
        context.user_data.pop("einladung_bis", None)
        return
    daten, db_fehler = await asyncio.to_thread(einladung_lesen_mit_status, code)
    if db_fehler:
        # Einladung behalten: beim naechsten Ergebnis noch einmal versuchen,
        # statt sie bei einem DB-Aussetzer still zu verlieren.
        log.warning("Einladung wegen DB-Fehler aufgeschoben")
        return
    context.user_data.pop("einladung_von", None)
    context.user_data.pop("einladung_bis", None)
    if not daten:
        return
    einlader_id, einlader_typ, einlader_sprache = daten
    if update.effective_user and str(einlader_id) == str(update.effective_user.id):
        # Wer den eigenen Link oeffnet, bekommt keinen Vergleich mit sich selbst.
        return
    sprache = sprache_von(context)

    # Der neue Nutzer sieht den ganzen Vergleich, nicht nur drei Zeilen.
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=texte.ui(sprache, "einladung_paar") + "\n\n"
             + texte.build_dual_text(eigener_typ, einlader_typ, sprache),
        parse_mode="HTML",
    )
    try:
        await context.bot.send_photo(
            chat_id=update.effective_chat.id,
            photo=io.BytesIO(await asyncio.to_thread(
                baue_dual_karte, eigener_typ, einlader_typ, sprache)),
            caption=dual_karte_caption(eigener_typ, einlader_typ, sprache),
            parse_mode="HTML",
        )
    except Exception as fehler:
        log.warning("Dual-Karte nicht gesendet: %s", fehler)

    # Die Person, die eingeladen hat, erfaehrt dasselbe, aus ihrer Sicht.
    try:
        await context.bot.send_message(
            chat_id=int(einlader_id),
            text=texte.ui(einlader_sprache, "einladung_ergebnis",
                          code=eigener_typ,
                          rolle=texte.typ(einlader_sprache, eigener_typ)["rolle"],
                          tier=texte.typ(einlader_sprache, eigener_typ)["tier"])
                 + "\n\n"
                 + texte.build_dual_text(einlader_typ, eigener_typ, einlader_sprache),
            parse_mode="HTML",
        )
        await context.bot.send_photo(
            chat_id=int(einlader_id),
            photo=io.BytesIO(await asyncio.to_thread(
                baue_dual_karte, einlader_typ, eigener_typ, einlader_sprache)),
            caption=dual_karte_caption(einlader_typ, eigener_typ, einlader_sprache),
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
    # Eine Bewertung pro Typ. Wer seine Meinung aendert, haengt sie um, statt
    # beide Knoepfe zu zaehlen (sonst waeren "Passt" und "Passt nicht" beide
    # erhoeht und die Zaehler wuerden sich gegenseitig aufheben).
    gemerkt = context.user_data.setdefault("feedback", {})
    vorher = gemerkt.get(code)
    if vorher == wert:
        await query.answer(texte.ui(sprache, "feedback_schon"))
        return
    if vorher is None:
        erfolg = await asyncio.to_thread(feedback_schreiben, code, wert == "1")
    else:
        erfolg = await asyncio.to_thread(feedback_aendern, code, vorher == "1", wert == "1")
    await query.answer(texte.ui(sprache, "feedback_danke"))
    if erfolg:
        gemerkt[code] = wert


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
    daten = await asyncio.to_thread(baue_dual_karte, a, b, sprache)
    await context.bot.send_photo(
        chat_id=update.effective_chat.id,
        photo=io.BytesIO(daten),
        caption=dual_karte_caption(a, b, sprache),
        parse_mode="HTML",
    )


async def karte_senden(update, context, code):
    query = update.callback_query
    sprache = sprache_von(context)
    await query.answer(texte.ui(sprache, "karte_bauen"))
    daten = await asyncio.to_thread(baue_karte, code, sprache)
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

    if context.user_data.get("vergessen_am") and art in (
            "s", "l", "h", "ei", "fb", "n", "d1"):
        # Alter Knopf nach /vergessen: legt nichts neu an. /start hebt
        # die Sperre bewusst auf.
        await query.answer(texte.ui(sprache_von(context), "vergessen_knopf"),
                           show_alert=True)
        return
    # Bremse fuer teure Knoepfe (Bildbau, Einladung): ein paar Nutzer mit
    # Dauerfeuer sollen weder Kontingent noch Update-Plaetze blockieren.
    bremsen = {"ei": 10, "k": 3, "kd": 3, "g": 1, "t": 2}
    if art in bremsen and update.effective_user:
        if not _bremse_ok(
                context, "knopf:%s:%s" % (art, update.effective_user.id),
                sekunden=bremsen[art]):
            await query.answer()
            return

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
        await eine_zurueck(update, context, wert)
    elif art == "zz":
        if not ist_admin(update):
            # Alte oder fremde Knoepfe duerfen die Zaehler nicht loeschen.
            await query.answer(texte.ui(sprache_von(context), "stats_verboten"),
                               show_alert=True)
            return
        await query.answer()
        if wert == "0":
            erfolg = await asyncio.to_thread(zaehler_null)
            if erfolg:
                await query.edit_message_text(
                    texte.ui(sprache_von(context), "zaehler_fertig"))
            else:
                # Kein stiller Erfolg: bei einem Ausfall bleibt alles stehen.
                await query.edit_message_text(
                    texte.ui(sprache_von(context), "stats_fehler"))
        else:
            await query.edit_message_text(texte.ui(sprache_von(context), "zaehler_abgebrochen"))
    elif art == "a":
        await antwort(update, context)
    elif art == "g":
        if wert in sozionik.TYPES:
            await galerie_zeigen(update, context, wert)
        else:
            await query.answer()
    elif art == "t":
        if wert == "alle" or wert in sozionik.TYPES:
            await typ_zeigen(update, context, wert)
        else:
            await query.answer()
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
    if len(FEHLER_PAUSE) > 200:
        # Sonst waechst die Merkliste mit jedem neuen Fehlertext weiter.
        for alt in [k for k, zeit in FEHLER_PAUSE.items() if jetzt - zeit > 3600]:
            del FEHLER_PAUSE[alt]
        if len(FEHLER_PAUSE) > 200:
            FEHLER_PAUSE.clear()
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
            # Nur die Knopf-Art, nicht die Daten (enthalten Typ-Codes).
            ausloeser = "Knopf %s" % str(update.callback_query.data or "").split(":")[0]
        elif getattr(update, "effective_message", None) is not None:
            # Kein Nachrichtentext im Log: Chats werden nicht gespeichert,
            # auch nicht in Stuecken im Fehlerlog.
            ausloeser = "Nachricht (Text nicht geloggt)"
    log.error("Fehler im Bot (%s): %s | Stelle: %s | Ausloeser: %s",
              art, fehler, _fehler_stelle(fehler), ausloeser or "unbekannt")


def meldung(text):
    """Meldung ins Log, sofort sichtbar (Render zeigt stdout/stderr im Log)."""
    print(text, flush=True)


# Wird von befehle_setzen (post_init) gesetzt, sobald der Bot wirklich
# laeuft. /bereit antwortet vorher mit 503, / mit "ok" fuer Render.
_BOT_BEREIT = {"seit": None}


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
            if self.path.startswith("/bereit") and not _BOT_BEREIT["seit"]:
                body = b"startet noch"
                self.send_response(503)
            else:
                body = b"ok"
                self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_HEAD(self):
            self.send_response(
                503 if self.path.startswith("/bereit")
                and not _BOT_BEREIT["seit"] else 200)
            self.end_headers()

        def log_message(self, format, *args):
            pass

    try:
        server = ThreadingHTTPServer(("0.0.0.0", int(port)), Handler)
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
    meldung("Token gefunden: %d Zeichen" % len(token))
    if len(token) < 20 or ":" not in token:
        meldung("WARNUNG: Der Token sieht nicht aus wie ein BotFather-Token "
                "(Form: 1234567890:AAE...). Bitte pruefen.")

    health_server_starten()

    # Bis zu vier Updates gleichzeitig, damit ein Bildbau nicht alle anderen
    # blockiert. Die Antwortlogik selbst bleibt je Nutzer eindeutig.
    app = (ApplicationBuilder().token(token)
           .post_init(befehle_setzen)
           .concurrent_updates(4)
           .build())
    privat = filters.ChatType.PRIVATE
    # Vorstufe: gespeicherte Sprache und Laenge vor jedem Befehl laden. Gruppe -1
    # laeuft vor allen anderen Handlern.
    app.add_handler(TypeHandler(Update, mit_sperre(profil_vorladen)), group=-1)
    app.add_handler(CommandHandler("start", mit_sperre(start), filters=privat))
    app.add_handler(CommandHandler("erneut", mit_sperre(erneut), filters=privat))
    app.add_handler(CommandHandler("abbrechen", mit_sperre(abbrechen), filters=privat))
    app.add_handler(CommandHandler("hilfe", mit_sperre(hilfe), filters=privat))
    app.add_handler(CommandHandler("zaehler", mit_sperre(zaehler), filters=privat))
    app.add_handler(CommandHandler("typen", mit_sperre(typen), filters=privat))
    app.add_handler(CommandHandler("dual", mit_sperre(dual), filters=privat))
    app.add_handler(CommandHandler("stats", mit_sperre(stats), filters=privat))
    app.add_handler(CommandHandler("sprache", mit_sperre(sprache_befehl), filters=privat))
    app.add_handler(CommandHandler("laenge", mit_sperre(laenge_befehl), filters=privat))
    app.add_handler(CommandHandler("datenschutz", mit_sperre(datenschutz), filters=privat))
    app.add_handler(CommandHandler("ueber", mit_sperre(ueber), filters=privat))
    app.add_handler(CommandHandler("vergessen", mit_sperre(vergessen), filters=privat))
    app.add_handler(CommandHandler("heute", mit_sperre(heute), filters=privat))
    app.add_handler(CallbackQueryHandler(mit_sperre(callback)))
    # Alles, was kein bekannter Befehl ist, bekommt eine Antwort statt Stille.
    # Auch hier die Sperre pro Nutzer: sonst koennte eine Nachricht mitten in
    # eine laufende Antwort fallen und den Test neu starten.
    app.add_handler(MessageHandler(privat & filters.TEXT & ~filters.COMMAND,
                                   mit_sperre(freitext)))
    app.add_handler(MessageHandler(privat & ~filters.COMMAND & ~filters.TEXT,
                                   mit_sperre(freitext)))
    app.add_handler(MessageHandler(privat & filters.COMMAND, mit_sperre(freitext)))
    # Im Gruppenchat einmal der Hinweis, danach nichts mehr.
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & ~filters.StatusUpdate.ALL,
                                   gruppen_hinweis))
    app.add_error_handler(fehler_melden)

    meldung("Bot laeuft. Beenden mit Strg+C.")
    try:
        app.run_polling(timeout=30, poll_interval=1.0,
                        allowed_updates=["message", "callback_query",
                                         "my_chat_member"])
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
