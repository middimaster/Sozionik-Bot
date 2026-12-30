"""Ablauf-Pruefungen fuer bot.py ohne echtes Telegram und ohne Datenbank.

Aufruf:  python3 test_fixes.py
Braucht python-telegram-bot (sonst laesst sich bot.py nicht laden), aber
keinen Token und kein Netz: die Aufrufe gehen an Attrappen.

Geprueft werden die Punkte, die in den Review-Runden am 30. Dezember 2026
gefunden und behoben wurden: /vergessen bei Datenbankausfall, Sprache nach
einem Neustart, Einladungen (echte Codes, eigener Link, Ausfall), Sprache
mitten im Test, Laeufe ohne Typ, Quote in /stats, alte Knoepfe nach
/vergessen, Knopf-Bremse, Text-Ersatz bei kaputtem Foto, Sitzungsaufraeumen.
"""
import asyncio
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)

import bot
import texte

BESTANDEN = []
FEHLER = []


def pruefe(bedingung, text):
    if bedingung:
        BESTANDEN.append(text)
        print("ok   -", text)
    else:
        FEHLER.append(text)
        print("FEHLER -", text)


class Msg:
    def __init__(self, log):
        self.log = log

    async def reply_text(self, text, **kw):
        self.log.append(("text", text, kw))

    async def edit_text(self, text, **kw):
        self.log.append(("edit", text, kw))


class Query:
    def __init__(self, log, data=""):
        self.log = log
        self.data = data
        self.message = Msg(log)

    async def answer(self, text="", **kw):
        if text:
            self.log.append(("answer", text, kw))

    async def edit_message_text(self, text, **kw):
        self.log.append(("edit", text, kw))

    async def edit_message_media(self, **kw):
        self.log.append(("media", "", kw))


class FakeBot:
    def __init__(self, log):
        self.log = log

    async def send_message(self, chat_id=None, text=None, **kw):
        self.log.append(("send", text, kw))

    async def send_photo(self, chat_id=None, photo=None, caption=None, **kw):
        self.log.append(("photo", caption, kw))


class Ctx:
    def __init__(self, log, user_data=None, args=None):
        self.log = log
        self.user_data = user_data if user_data is not None else {}
        self.args = args or []
        self.bot = FakeBot(log)
        self.bot_data = {}
        self.application = type("A", (), {"user_data": {}})()


class Upd:
    def __init__(self, log, user_id=111, chat_type="private", query=None):
        self.log = log
        self.effective_user = type("U", (), {"id": user_id})()
        self.effective_chat = type("C", (), {"id": 1, "type": chat_type})()
        self.effective_message = Msg(log)
        self.callback_query = query


def texte_in(log, schluessel, sprache="de"):
    return any(text == texte.ui(sprache, schluessel) for _, text, _ in log)


async def main():
    os.environ["ADMIN_ID"] = "111"

    # 1) /vergessen bei Datenbankfehler meldet den Fehler
    log = []
    upd, ctx = Upd(log), Ctx(log)
    bot.statistik_eingerichtet = lambda: True
    bot.typ_loeschen = lambda uid: False
    bot.profil_loeschen = lambda uid: True
    bot.einladungen_loeschen = lambda uid: None
    await bot.vergessen(upd, ctx)
    pruefe(texte_in(log, "vergessen_fehler"),
           "/vergessen sagt bei Datenbankfehler die Wahrheit")
    pruefe(not texte_in(log, "vergessen_weg"),
           "/vergessen meldet dann NICHT 'Geloescht'")

    # 2) /vergessen bei Erfolg meldet Erfolg
    log = []
    upd, ctx = Upd(log), Ctx(log)
    bot.typ_loeschen = lambda uid: True
    bot.profil_loeschen = lambda uid: True
    bot.einladungen_loeschen = lambda uid: 2
    await bot.vergessen(upd, ctx)
    pruefe(texte_in(log, "vergessen_weg"), "/vergessen meldet Erfolg, wenn alles geklappt hat")

    # 3) Zaehler-Reset mit Fehler meldet keinen Erfolg
    log = []
    query = Query(log, "zz:0")
    upd, ctx = Upd(log, query=query), Ctx(log)
    bot.zaehler_null = lambda: False
    await bot.callback(upd, ctx)
    pruefe(texte_in(log, "stats_fehler"), "Zaehler-Reset meldet den Fehler")
    pruefe(not texte_in(log, "zaehler_fertig"), "Zaehler-Reset behauptet nicht 'stehen auf null'")

    # 4) Einladungshinweis nur bei einem Code, den es gibt
    bot.einladung_lesen_mit_status = (
        lambda code: (("222", "LII", "de"), False) if code == "echt1234"
        else (None, False))
    log = []
    upd, ctx = Upd(log), Ctx(log, args=["tiktok1234"])
    await bot.start(upd, ctx)
    pruefe("Du kommst über eine Einladung" not in "".join(t for _, t, _ in log if t),
           "Werbelink ?start=tiktok1234 behauptet keine Einladung")
    log = []
    upd, ctx = Upd(log), Ctx(log, args=["echt1234"])
    await bot.start(upd, ctx)
    pruefe("Du kommst über eine Einladung" in "".join(t for _, t, _ in log if t),
           "echter Code zeigt den Einladungshinweis weiter")

    # 5) Eigener Link: kein Vergleich mit sich selbst
    log = []
    upd, ctx = Upd(log, user_id=222), Ctx(log, user_data={"einladung_von": "echt1234",
                                                         "sprache": "de"})
    await bot.einladung_auswerten(upd, ctx, "LII")
    pruefe(not log, "eigener Einladungslink schickt keine Nachrichten")

    # 6) Sprache nach Neustart aus der Datenbank
    bot.profil_lesen = lambda uid: {"sprache": "ru", "pro_achse": 6}
    log = []
    upd, ctx = Upd(log), Ctx(log)
    await bot.profil_vorladen(upd, ctx)
    pruefe(ctx.user_data.get("sprache") == "ru", "Sprache wird nach dem Neustart geladen")
    pruefe(ctx.user_data.get("pro_achse") == 6, "Laenge wird nach dem Neustart geladen")
    log = []
    upd, ctx = Upd(log, chat_type="group"), Ctx(log)
    await bot.profil_vorladen(upd, ctx)
    pruefe("sprache" not in ctx.user_data and "pro_achse" not in ctx.user_data,
           "in Gruppen wird nichts nachgeladen")

    # 7) /sprache mitten im Test verliert den Fortschritt nicht
    log = []
    query = Query(log, "s:en")
    upd = Upd(log, query=query)
    ctx = Ctx(log, user_data={"sprache": "de", "answers": {0: 1},
                              "fragen": [0, 1, 2, 3], "lauf": "abc"})
    await bot.sprache_gewaehlt(upd, ctx, "en")
    pruefe(ctx.user_data.get("answers") == {0: 1}, "Antworten bleiben beim Sprachwechsel erhalten")
    pruefe(any(k in ("send", "edit") for k, _, _ in log), "die naechste Frage kommt in der neuen Sprache")
    pruefe(not any(k == "text" and "laenge" in str(t).lower() for k, t, _ in log),
           "es wird nicht wieder nach der Laenge gefragt")

    # 8) Lauf ohne Typ zaehlt als abgeschlossen
    gezaehlt = []
    bot.zaehlen = lambda schluessel: gezaehlt.append(schluessel)
    log = []
    query = Query(log, "x")
    upd, ctx = Upd(log, query=query), Ctx(log, user_data={"fragen": [0, 1], "sprache": "de"})
    await bot.unklar_senden(upd, ctx, ["EI", "NS"])
    pruefe("sozionik:ohne_typ" in gezaehlt, "Lauf ohne Typ wird als abgeschlossen gezaehlt")

    # 9) /stats zeigt die Laeufe ohne Typ
    bot.statistik_lesen = lambda: (10, 3, {"LII": 4}, 12, 2, 2)
    log = []
    upd, ctx = Upd(log), Ctx(log, user_data={"sprache": "de"})
    await bot.stats(upd, ctx)
    zusammen = "".join(t for _, t, _ in log if t)
    pruefe("ohne eindeutigen Typ: 2" in zusammen, "/stats nennt die Laeufe ohne Typ")

    # 10) /sprache direkt nach dem Start (noch keine Antwort): kein Laengen-Dialog
    log = []
    query = Query(log, "s:ru")
    upd = Upd(log, query=query)
    ctx = Ctx(log, user_data={"sprache": "de", "fragen": [0, 1, 2, 3], "lauf": "abc"})
    await bot.sprache_gewaehlt(upd, ctx, "ru")
    pruefe(ctx.user_data.get("fragen") == [0, 1, 2, 3],
           "Sprachwechsel bei Frage 1 laesst den Lauf stehen")
    pruefe(any(k in ("send", "edit") for k, _, _ in log),
           "Sprachwechsel bei Frage 1 zeigt die Frage in der neuen Sprache")
    pruefe(not any(k == "text" and "laenge" in str(t).lower() for k, t, _ in log),
           "Sprachwechsel bei Frage 1 fragt nicht nach der Laenge")

    # 11) Eigener Einladungslink zeigt schon beim Start keinen Hinweis
    bot.einladung_lesen_mit_status = lambda code: (("111", "LII", "de"), False)
    log = []
    upd, ctx = Upd(log, user_id=111), Ctx(log, args=["eigener1234"])
    await bot.start(upd, ctx)
    pruefe("Du kommst über eine Einladung" not in "".join(t for _, t, _ in log if t),
           "eigener Link zeigt beim Start keinen Einladungshinweis")
    pruefe("einladung_von" not in ctx.user_data, "eigener Link wird gar nicht erst gemerkt")

    # 12) Datenbank beim Klick nicht erreichbar: Code merken, Hinweis zeigen
    bot.profil_lesen = lambda uid: {}   # ohne gespeichertes Profil: deutscher Kontext
    bot.einladung_lesen_mit_status = lambda code: (None, True)
    log = []
    upd, ctx = Upd(log, user_id=111), Ctx(log, args=["echt5678"])
    await bot.start(upd, ctx)
    pruefe(ctx.user_data.get("einladung_von") == "echt5678",
           "bei Datenbankausfall wird der Einladungscode gemerkt")
    pruefe("Du kommst über eine Einladung" in "".join(t for _, t, _ in log if t),
           "der Gast wird trotzdem vor dem Test informiert")

    # 13) Auswertung bei Datenbankausfall stuerzt nicht ab
    log = []
    upd, ctx = Upd(log, user_id=111), Ctx(log, user_data={"einladung_von": "echt5678",
                                                         "sprache": "de"})
    try:
        await bot.einladung_auswerten(upd, ctx, "LII")
        ok = not log
    except Exception:
        ok = False
    pruefe(ok, "Auswertung bei Datenbankausfall bleibt still statt abzustuerzen")

    # 14) /vergessen bittet um ein paar Minuten, nicht um sofort
    pruefe("Minuten" in texte.ui("de", "vergessen_fehler"),
           "/vergessen bittet um ein paar Minuten (Datenbank pausiert 60 s)")

    # 15) /stats: Laeufe ohne Typ zaehlen in die Quote
    bot.statistik_lesen = lambda: (4, 1, {"LII": 4}, 12, 0, 2)
    log = []
    upd, ctx = Upd(log), Ctx(log, user_data={"sprache": "de"})
    await bot.stats(upd, ctx)
    zusammen = "".join(t for _, t, _ in log if t)
    pruefe("(50 %)" in zusammen, "Quote rechnet die Laeufe ohne Typ mit (4+2 von 12)")

    # 16) Alter Knopf nach /vergessen legt nichts an
    log = []
    query = Query(log, "s:ru")
    ctx = Ctx(log, user_data={"vergessen_am": 1.0})
    await bot.callback(Upd(log, query=query), ctx)
    pruefe(ctx.user_data.get("sprache") is None,
           "alter Sprachknopf nach /vergessen aendert nichts")
    pruefe(any(k == "answer" and "vergessen" in str(t).lower() for k, t, _ in log),
           "der Nutzer bekommt einen Hinweis statt Stille")

    # 17) Knopf-Bremse: zwei Einladungsklicks kurz hintereinander
    log = []
    ctx = Ctx(log)
    async def _sofort(context):
        context.bot.log.append(("send", "Einladung", {}))

    bot.einladung_senden = lambda update, context, typ: _sofort(context)
    await bot.callback(Upd(log, query=Query(log, "ei:LII")), ctx)
    erster = len(log)
    await bot.callback(Upd(log, query=Query(log, "ei:LII")), ctx)
    pruefe(len(log) == erster, "zweiter Einladungsklick in der Sperrzeit wird gebremst")

    # 18) Ergebnis kommt als Text, wenn das Foto scheitert
    log = []
    ctx = Ctx(log, user_data={"answers": {}, "fragen": [0, 1, 2, 3],
                              "sprache": "de", "lauf": "x"})

    class KaputtesFoto(FakeBot):
        async def send_photo(self, **kw):
            raise RuntimeError("Telegram mag das Bild nicht")

    ctx.bot = KaputtesFoto(log)
    import random as _random
    import sozionik as s
    fragen = s.waehle_fragen(4, zufall=_random.Random(1))
    antworten = {i: 2 * s.QUESTIONS[fragen[i]][2] for i in range(len(fragen))}
    typ, detail = s.evaluate(antworten, fragen)
    ctx.user_data["fragen"] = fragen
    ctx.user_data["answers"] = dict(antworten)
    upd = Upd(log, query=Query(log, "a:x:0:0"))
    await bot.ergebnis(upd, ctx)
    pruefe(any(k == "send" and t for k, t, _ in log),
           "scheitert das Foto, kommt das Ergebnis als Text")
    pruefe(ctx.user_data.get("mein_typ") == typ, "der Typ ist trotzdem gemerkt")

    # 19) Sitzungsaufraeumen wirft alte Sitzungen raus
    import time as _time
    ctx = Ctx(log)
    ctx.application.user_data = {1: {"zuletzt": _time.time() - 40 * 24 * 3600},
                                 2: {"zuletzt": _time.time()}}
    bot._sitzungen_aufraeumen(ctx)
    pruefe(1 not in ctx.application.user_data and 2 in ctx.application.user_data,
           "Sitzungen aelter als 30 Tage werden entfernt, aktive bleiben")

    print()
    print("Bestanden:", len(BESTANDEN), "Fehler:", len(FEHLER))
    if FEHLER:
        raise SystemExit(1)


asyncio.run(main())
