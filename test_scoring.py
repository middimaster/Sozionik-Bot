"""Selbsttest fuer sozionik.py - ohne Telegram, ohne Netz.

Aufruf:  python3 test_scoring.py
"""

import os

import sozionik as s

fehler = []


gepruefte = []


STRENG = os.environ.get("SOZIONIK_TEST_STRENG") == "1"


def pruefe(bedingung, text):
    """Eine Pruefung. Die Zahl am Ende zaehlt nur echte Pruefungen mit."""
    gepruefte.append(bedingung)
    if bedingung:
        print("ok   -", text)
    else:
        print("FEHL -", text)
        fehler.append(text)


def finde(teil):
    """Index der Frage, die diesen Textteil enthaelt."""
    for i, (text, _, _) in enumerate(s.QUESTIONS):
        if teil.lower() in text.lower():
            return i
    raise AssertionError("Frage nicht gefunden: %s" % teil)


# 1. Aufbau der Fragen
pro_achse = {}
polaritaet = {}
for text, achse, richtung in s.QUESTIONS:
    pro_achse[achse] = pro_achse.get(achse, 0) + 1
    polaritaet[(achse, richtung)] = polaritaet.get((achse, richtung), 0) + 1
    pruefe(achse in ("EI", "NS", "TF", "JP"), "Achse gueltig: %s" % achse)
    pruefe(richtung in (1, -1), "Richtung +1/-1 bei: %.40s" % text)

pruefe(len(s.QUESTIONS) >= 60, "Mindestens 60 Fragen im Pool (ist: %d)" % len(s.QUESTIONS))
pruefe(pro_achse == {"EI": 32, "NS": 32, "TF": 32, "JP": 32},
       "32 Fragen pro Achse (ist: %s)" % pro_achse)
for achse in ("EI", "NS", "TF", "JP"):
    pruefe(polaritaet[(achse, 1)] == 16 and polaritaet[(achse, -1)] == 16,
           "%s: 16 positiv und 16 negativ formuliert" % achse)

# 2. Polaritaet: Zustimmung muss auf die richtige Seite der Achse zaehlen.
alle_ok = True
for i, (text, achse, richtung) in enumerate(s.QUESTIONS):
    _, detail = s.evaluate({i: 2})
    erwartet = detail[achse]["erster"] if richtung == 1 else detail[achse]["zweiter"]
    if detail[achse]["buchstabe"] != erwartet:
        alle_ok = False
        print("   Fehler bei Frage %d (%s): %s" % (i + 1, achse, text))
pruefe(alle_ok, "Zustimmung zaehlt bei jeder Frage auf die richtige Seite")

# 3. Der alte Fehler aus bot.py: Rueckzugs-Fragen muessen fuer I zaehlen.
for teil in ("Gedanken zuerst allein", "regelmäßig Rückzug", "soziale Aktivitäten erschöpfen"):
    _, detail = s.evaluate({finde(teil): 2})
    pruefe(detail["EI"]["buchstabe"] == "I", "'%s' zaehlt fuer I, nicht fuer E" % teil)

for teil, achse, buchstabe in (
    ("Routinen und praktische Abläufe", "NS", "S"),
    ("entscheide oft nach Bauchgefühl", "TF", "F"),
    ("Zu viele Pläne engen mich ein", "JP", "P"),
):
    _, detail = s.evaluate({finde(teil): 2})
    pruefe(detail[achse]["buchstabe"] == buchstabe,
           "'%s' zaehlt fuer %s" % (teil, buchstabe))

# 4. Auswahl pro Lauf
lauf = s.waehle_fragen()
pruefe(len(lauf) == 24, "Ein Lauf stellt 24 Fragen (ist: %d)" % len(lauf))
pruefe(len(set(lauf)) == len(lauf), "Keine Frage doppelt im Lauf")
for achse in ("EI", "NS", "TF", "JP"):
    anzahl = sum(1 for i in lauf if s.QUESTIONS[i][1] == achse)
    plus = sum(1 for i in lauf if s.QUESTIONS[i][1] == achse and s.QUESTIONS[i][2] == 1)
    minus = sum(1 for i in lauf if s.QUESTIONS[i][1] == achse and s.QUESTIONS[i][2] == -1)
    pruefe(anzahl == 6 and plus == 3 and minus == 3,
           "%s: 6 Fragen im Lauf, 3 positiv und 3 negativ (ist: %d/%d/%d)" % (achse, anzahl, plus, minus))

zwei_laeufe = [set(s.waehle_fragen()), set(s.waehle_fragen()), set(s.waehle_fragen())]
pruefe(len(zwei_laeufe[0] & zwei_laeufe[1]) < 24, "Zwei Laeufe sind nicht identisch")

# 5. Auswertung: gleichmaessiges Zustimmen kippt nicht
alles_stimmt = {i: 2 for i in range(len(s.QUESTIONS))}
code, detail = s.evaluate(alles_stimmt)
pruefe(all(abs(detail[a]["mittel"]) < 0.01 for a in ("EI", "NS", "TF", "JP")),
       "Alles 'Stimmt' ergibt auf jeder Achse Mittelwert 0 (Polaritaet gleicht sich aus)")

# 6. Extremfaelle, einmal ueber alle Fragen und einmal ueber einen 24er-Lauf
alle_max = {i: (2 if r == 1 else -2) for i, (_, _, r) in enumerate(s.QUESTIONS)}
code, detail = s.evaluate(alle_max)
pruefe(code == "LIE", "Maximal in eine Richtung ergibt LIE (ist: %s)" % code)
pruefe(all(detail[a]["mittel"] == 2 for a in ("EI", "NS", "TF", "JP")),
       "Maximalfall: Mittelwert 2 auf jeder Achse")

alle_min = {i: (-2 if r == 1 else 2) for i, (_, _, r) in enumerate(s.QUESTIONS)}
pruefe(s.evaluate(alle_min)[0] == "SEI", "Gegenrichtung ergibt SEI")

lauf = s.waehle_fragen()
lauf_max = {pos: (2 if s.QUESTIONS[lauf[pos]][2] == 1 else -2) for pos in range(len(lauf))}
code_kurz, detail_kurz = s.evaluate(lauf_max, lauf)
pruefe(code_kurz == "LIE", "Gleiches Ergebnis mit 24 statt 64 Fragen (ist: %s)" % code_kurz)
pruefe(all(detail_kurz[a]["mittel"] == 2 for a in ("EI", "NS", "TF", "JP")),
       "Mittelwert ist auch bei 24 Fragen 2 (Normalisierung wirkt)")

# 7. Grenzfall-Regel
def baue(beitraege):
    """Sechs Fragen je Achse mit vorgegebenen Beitraegen (+1/-1) beantworten."""
    fragen, antworten = [], {}
    for achse in ("EI", "NS", "TF", "JP"):
        indizes = [i for i, frage in enumerate(s.QUESTIONS) if frage[1] == achse][:6]
        for index, beitrag in zip(indizes, beitraege):
            antworten[len(fragen)] = beitrag * s.QUESTIONS[index][2]
            fragen.append(index)
    return antworten, fragen

antworten, fragen = baue([1, 1, 1, -1, -1, -1])
code, detail = s.evaluate(antworten, fragen)
pruefe(all(abs(detail[a]["mittel"]) < 0.05 for a in ("EI", "NS", "TF", "JP")),
       "Mittelwert 0 heisst ausgeglichen")
pruefe(all(detail[a]["knapp"] for a in ("EI", "NS", "TF", "JP")),
       "Mittelwert 0 gilt als Grenzfall")

antworten, fragen = baue([1, 1, 1, 1, -1, -1])
code, detail = s.evaluate(antworten, fragen)
pruefe(all(abs(detail[a]["mittel"] - 0.333) < 0.01 for a in ("EI", "NS", "TF", "JP")),
       "Mittelwert 0,33 bei 6 Fragen")
pruefe(all(detail[a]["knapp"] for a in ("EI", "NS", "TF", "JP")),
       "Grenzfall-Grenze liegt bei 0,5")

antworten, fragen = baue([1, 1, 1, 1, 1, -1])
code, detail = s.evaluate(antworten, fragen)
pruefe(not any(detail[a]["knapp"] for a in ("EI", "NS", "TF", "JP")),
       "Mittelwert 0,67 ist kein Grenzfall mehr")

# 8. Typentabelle: Vollstaendigkeit, Symmetrie, Kuerzel
pruefe(len(s.TYPES) == 16, "16 Typen in der Tabelle")
pruefe(len({t["tier"] for t in s.TYPES.values()}) == 16, "16 verschiedene Tiere")
pruefe(len({t["quadra"] for t in s.TYPES.values()}) == 4, "4 Quadren")
for quadra in ("Alpha", "Beta", "Gamma", "Delta"):
    anzahl = sum(1 for t in s.TYPES.values() if t["quadra"] == quadra)
    pruefe(anzahl == 4, "Quadra %s hat 4 Typen (ist: %d)" % (quadra, anzahl))

for code, typ in s.TYPES.items():
    pruefe(typ["dual"] in s.TYPES, "%s: Dual %s existiert" % (code, typ["dual"]))
    pruefe(typ["konflikt"] in s.TYPES, "%s: Konflikt %s existiert" % (code, typ["konflikt"]))
    pruefe(s.TYPES[typ["dual"]]["dual"] == code, "%s: Dual ist gegenseitig" % code)
    pruefe(s.TYPES[typ["konflikt"]]["konflikt"] == code, "%s: Konflikt ist gegenseitig" % code)
    pruefe(s.TYPES[typ["dual"]]["quadra"] == typ["quadra"], "%s: Dual in derselben Quadra" % code)
    pruefe(s.TYPES[typ["konflikt"]]["quadra"] != typ["quadra"], "%s: Konflikt in anderer Quadra" % code)
    pruefe(s.TYP_NAMEN.get(typ["kurz"].upper()) == code,
           "%s: Schluessel %s passt zum Kuerzel %s" % (code, typ["kurz"].upper(), typ["kurz"]))

pruefe(sorted(s.TYP_NAMEN.values()) == sorted(s.TYPES), "TYP_NAMEN deckt genau die 16 Typen ab")

# 9. Ergebnis-Nachrichten
laengen = []
for code in s.TYPES:
    text = s.build_result_text(code, s.evaluate({})[1], anzahl=24)
    laengen.append(len(text))
    pruefe(len(text) < 4000, "%s: Ergebnis passt in eine Nachricht (%d Zeichen)" % (code, len(text)))
    pruefe(s.TYPES[code]["tier"] in text, "%s: Tier steht im Ergebnis" % code)
    pruefe(s.TYPES[code]["dual"] in text and s.TYPES[code]["konflikt"] in text,
           "%s: Dual und Konflikt stehen im Ergebnis" % code)
    pruefe(s.DISCLAIMER in text, "%s: Disclaimer steht im Ergebnis" % code)
    pruefe("Grundlage: 24 von" in text, "%s: Anzahl der Fragen steht im Ergebnis" % code)

# 10. Jeder Typ ist erreichbar
nicht_erreichbar = []
for code, typ in s.TYPES.items():
    ziel = typ["kurz"].upper()
    antworten = {}
    for i, (_, achse, richtung) in enumerate(s.QUESTIONS):
        position = {"EI": 0, "NS": 1, "TF": 2, "JP": 3}[achse]
        erster = {"EI": "E", "NS": "N", "TF": "T", "JP": "J"}[achse]
        passt = (richtung == 1) == (ziel[position] == erster)
        antworten[i] = 2 if passt else -2
    if s.evaluate(antworten)[0] != code:
        nicht_erreichbar.append(code)
pruefe(not nicht_erreichbar, "Alle 16 Typen sind erreichbar (%s)" % nicht_erreichbar)

# 11. Beziehungen (/dual)
pruefe(s.beziehung("IEI", "SLE")["dual"], "IEI und SLE sind Dual")
pruefe(s.beziehung("IEI", "LSE")["konflikt"], "IEI und LSE sind Konflikt")
pruefe(s.beziehung("IEI", "IEI")["gleich"], "IEI mit sich selbst ist derselbe Typ")
pruefe(s.beziehung("IEI", "SLE")["quadra_gleich"], "IEI und SLE sind in derselben Quadra")
pruefe(not s.beziehung("IEI", "LSE")["quadra_gleich"], "IEI und LSE sind in verschiedenen Quadras")
pruefe(s.beziehung("IEI", "SLE")["verschieden"] == ["EI", "NS", "TF"],
       "IEI und SLE unterscheiden sich in EI, NS, TF (ist: %s)" % s.beziehung("IEI", "SLE")["verschieden"])

for a in s.TYPES:
    for b in s.TYPES:
        text = s.build_dual_text(a, b)
        if not (len(text) < 4000 and s.DISCLAIMER in text and s.TYPES[b]["tier"] in text):
            pruefe(False, "Dual-Text %s/%s unvollstaendig" % (a, b))
            break
else:
    pruefe(True, "Alle 256 Beziehungs-Texte passen in eine Nachricht und nennen das Tier")

pruefe("Dual" in s.build_dual_text("IEI", "SLE"), "Dual-Text IEI/SLE nennt Dual")
pruefe("Konflikt" in s.build_dual_text("IEI", "LSE"), "Dual-Text IEI/LSE nennt Konflikt")
pruefe("Kein Dual, kein Konflikt" in s.build_dual_text("IEI", "SEI"),
       "Dual-Text IEI/SEI sagt, dass es keins von beidem ist")

# 12. /typen und Kartenangaben
uebersicht = s.typen_uebersicht()
pruefe(all(code in uebersicht for code in s.TYPES), "Typen-Uebersicht nennt alle 16 Codes")
pruefe(all(s.TYPES[c]["tier"] in uebersicht for c in s.TYPES), "Typen-Uebersicht nennt alle 16 Tiere")
for code in s.TYPES:
    text = s.build_type_text(code)
    pruefe(len(text) < 4000 and s.TYPES[code]["tier"] in text and s.DISCLAIMER in text,
           "%s: Typ-Text vollstaendig (%d Zeichen)" % (code, len(text)))
    info = s.kurzinfo(code)
    pruefe(info["code"] == code and info["staerken"] == s.TYPES[code]["staerken"],
           "%s: Kartenangaben vollstaendig" % code)

# 13. Bilder und Teilen-Karte (brauchen Pillow)
try:
    import io

    from PIL import Image

    import assets

    for code in s.TYPES:
        daten = assets.bild(code)
        bild = Image.open(io.BytesIO(daten))
        pruefe(bild.size == (512, 512) and len(daten) > 10000,
               "%s: Tierbild ist da (%d Bytes, %dx%d)" % (code, len(daten), bild.size[0], bild.size[1]))
except ImportError:
    pruefe(not STRENG, "Bilder geprueft (Pillow fehlt%s)"
           % ("" if not STRENG else " - mit SOZIONIK_TEST_STRENG=1 ein Fehler"))

try:
    import bot

    for code in ("IEI", "SLE"):
        karte = bot.baue_karte(code)
        pruefe(karte[:2] == b"\xff\xd8", "%s: Karte ist ein JPEG (%d Bytes)" % (code, len(karte)))
except ImportError:
    pruefe(not STRENG, "Karte geprueft (python-telegram-bot fehlt%s)"
           % ("" if not STRENG else " - mit SOZIONIK_TEST_STRENG=1 ein Fehler"))

# ---------------------------------------------------------------------------
# Mehrsprachigkeit: alle vier Sprachen, alle Texte
# ---------------------------------------------------------------------------

import re as _re
import texte as t

for sprache in ("ru", "uk", "en"):
    print()
    print("--- Sprache %s ---" % sprache)

    fragen = [t.frage(sprache, i) for i in range(s.question_count())]
    pruefe(len(fragen) == s.question_count(), "%s: alle Fragen da" % sprache)
    pruefe(all(f.strip() for f in fragen), "%s: keine leere Frage" % sprache)
    pruefe(len(set(fragen)) == len(fragen), "%s: alle Fragen verschieden" % sprache)
    pruefe(all("{" not in f and "}" not in f for f in fragen),
           "%s: keine Platzhalter in Fragen" % sprache)
    pruefe(all(t.frage(sprache, i) != s.QUESTIONS[i][0]
               for i in range(s.question_count())),
           "%s: jede Frage uebersetzt" % sprache)

    pruefe(len(t.antworten(sprache)) == 5 and all(t.antworten(sprache)),
           "%s: fuenf Antwortknoepfe" % sprache)

    for schluessel, vorlage in t.TEXTE["de"]["ui"].items():
        felder = {name: "X" for name in _re.findall(r"{(\w+)}", vorlage)}
        try:
            gefuellt = t.ui(sprache, schluessel, **felder)
            ok = bool(gefuellt.strip()) and "{" not in gefuellt
        except Exception:
            ok = False
        pruefe(ok, "%s: Text '%s' laesst sich fuellen" % (sprache, schluessel))

    leer = s.evaluate({})[1]
    for code in s.TYPES:
        ergebnis = t.build_result_text(code, leer, anzahl=24, sprache=sprache)
        pruefe("{" not in ergebnis and code in ergebnis,
               "%s: Ergebnis %s vollstaendig" % (sprache, code))
        pruefe(t.typ(sprache, code)["rolle"] in ergebnis,
               "%s: Ergebnis %s nennt die Rolle" % (sprache, code))
        pruefe(t.typ(sprache, code)["tier"] in ergebnis,
               "%s: Ergebnis %s nennt das Tier" % (sprache, code))
        pruefe(t.disclaimer(sprache) in ergebnis,
               "%s: Ergebnis %s hat den Disclaimer" % (sprache, code))

        portraet = t.build_type_text(code, sprache)
        pruefe("{" not in portraet and t.typ(sprache, code)["rolle"] in portraet,
               "%s: Portraet %s" % (sprache, code))

        karte = t.kurzinfo(code, sprache)
        pruefe(karte["code"] == code and karte["tier"] and karte["staerken"],
               "%s: Karteninfo %s" % (sprache, code))

    uebersicht = t.typen_uebersicht(sprache)
    pruefe(all(code in uebersicht for code in s.TYPES) and "{" not in uebersicht,
           "%s: Uebersicht zeigt alle 16 Typen" % sprache)

    for a in s.TYPES:
        for b in s.TYPES:
            text = t.build_dual_text(a, b, sprache)
            pruefe("{" not in text and len(text) > 200, "%s: Dual %s/%s" % (sprache, a, b))

    pruefe(t.build_dual_text("IEI", "SLE", sprache).find(t.TEXTE[sprache]["relation"]["dual"]) > 0,
           "%s: Dual-Text nennt den Dual" % sprache)
    pruefe(t.build_dual_text("IEI", "LSE", sprache).find(t.TEXTE[sprache]["relation"]["konflikt"]) > 0,
           "%s: Dual-Text nennt den Konflikt" % sprache)
    pruefe(t.build_dual_text("IEI", "IEI", sprache).find(t.TEXTE[sprache]["relation"]["gleich"]) > 0,
           "%s: Dual-Text nennt den gleichen Typ" % sprache)
    pruefe(t.build_dual_text("IEI", "SEI", sprache).find(t.ui(sprache, "kein_dual")) > 0,
           "%s: Dual-Text nennt 'kein Dual, kein Konflikt'" % sprache)

# ---------------------------------------------------------------------------
# Fragenpool 128 und Promi-Beispiele
# ---------------------------------------------------------------------------

from collections import Counter as _Counter

print()
print("--- Fragenpool ---")
pruefe(len(s.QUESTIONS) == 128, "128 Fragen im Pool")
verteilung = _Counter(a for _, a, _ in s.QUESTIONS)
pruefe(all(verteilung[a] == 32 for a in ("EI", "NS", "TF", "JP")), "32 Fragen pro Achse")
for achse in ("EI", "NS", "TF", "JP"):
    plus = sum(1 for _, a, r in s.QUESTIONS if a == achse and r == 1)
    minus = sum(1 for _, a, r in s.QUESTIONS if a == achse and r == -1)
    pruefe(plus == 16 and minus == 16, "%s: 16 positiv, 16 negativ" % achse)
pruefe(len({text for text, _, _ in s.QUESTIONS}) == 128, "keine Frage doppelt")

for sprache in ("ru", "uk", "en"):
    texte_der_sprache = [t.frage(sprache, i) for i in range(s.question_count())]
    pruefe(len(texte_der_sprache) == 128, "%s: 128 Fragen" % sprache)
    pruefe(len(set(texte_der_sprache)) == 128, "%s: keine Frage doppelt" % sprache)

print()
print("--- Promi-Beispiele ---")
for sprache in ("de", "ru", "uk", "en"):
    eintraege = t.TEXTE[sprache]["promis"]
    pruefe(set(eintraege) == set(s.TYPES), "%s: Promis fuer alle 16 Typen" % sprache)
    for code, personen in eintraege.items():
        pruefe(2 <= len(personen) <= 3, "%s: %s hat 2 bis 3 Beispiele" % (sprache, code))
        pruefe(all(name.strip() and grund.strip() for name, grund in personen),
               "%s: %s Beispiele sind vollstaendig" % (sprache, code))
        pruefe(all(len(grund) <= 90 for _, grund in personen),
               "%s: %s Begruendungen bleiben kurz" % (sprache, code))
    # Ein klarer Fall: alle vier Achsen deutlich auf einer Seite, keine offene
    # Achse, keine Enthaltungen. Nur dann kommen die Promi-Beispiele.
    echter_detail = {achse: {"mittel": 0.9, "buchstabe": erster}
                     for achse, erster, zweiter in s.AXES}
    echter_detail["neutral"] = 0
    echter_detail["anzahl"] = 24
    for code in s.TYPES:
        ergebnis = t.build_result_text(code, echter_detail, anzahl=24, sprache=sprache)
        name = eintraege[code][0][0]
        pruefe(name in ergebnis, "%s: Ergebnis %s nennt %s" % (sprache, code, name))
        pruefe(len(ergebnis.encode("utf-16-le")) // 2 <= 1024,
               "%s: Ergebnis %s passt als Bildunterschrift" % (sprache, code))

    # Grenzfall: eine Achse hebt sich genau auf. Dann nennt das Ergebnis beide
    # moeglichen Typen, keine Promi-Beispiele, und bleibt trotzdem kurz genug.
    grenzfall = {achse: {"mittel": 0.9, "buchstabe": erster}
                 for achse, erster, zweiter in s.AXES}
    grenzfall["EI"] = {"mittel": 0.0, "buchstabe": "I"}
    grenzfall["neutral"] = 0
    grenzfall["anzahl"] = 24
    for code in s.TYPES:
        anderer = s.kipptyp(code, "EI")
        text = t.build_result_text(code, grenzfall, anzahl=24, sprache=sprache)
        pruefe(anderer is not None and anderer in text,
               "%s: Grenzfall bei E/I nennt neben %s auch %s" % (sprache, code, anderer))
        pruefe(len(text.encode("utf-16-le")) // 2 <= 1024,
               "%s: Grenzfall-Ergebnis fuer %s passt als Bildunterschrift" % (sprache, code))
        pruefe(t.TEXTE[sprache]["promis"][code][0][0] not in text,
               "%s: Grenzfall fuer %s nennt keine Promi-Beispiele" % (sprache, code))

# ---------------------------------------------------------------------------
# Die acht Verbesserungen
# ---------------------------------------------------------------------------

print()
print("--- Nachbartypen ---")
for code in s.TYPES:
    nachbarn = s.nachbarn(code)
    pruefe(len(nachbarn) == 4, "%s hat vier Nachbartypen" % code)
    pruefe(code not in nachbarn, "%s ist nicht sein eigener Nachbar" % code)
    for nachbar in nachbarn:
        gleich = sum(1 for a, b in zip(s.achsen(code), s.achsen(nachbar)) if a == b)
        pruefe(gleich == 3, "%s und %s unterscheiden sich in genau einer Achse" % (code, nachbar))

print()
print("--- Achsen-Balken ---")
pruefe(len(t.balken(0)) == 10, "Balken ist zehn Zeichen breit")
pruefe(t.balken(2).index("\u2593") == 0, "Ganz links bei +2")
pruefe(t.balken(-2).index("\u2593") == 9, "Ganz rechts bei -2")
pruefe(t.balken(0).index("\u2593") in (4, 5), "Mitte bei 0")
pruefe(t.balken(2).count("\u2593") == 1 and t.balken(-1.5).count("\u2593") == 1,
       "Genau eine Markierung")

print()
print("--- Weiss nicht zaehlt als Mitte ---")
antworten = {i: 0 for i in range(len(s.QUESTIONS))}
code, detail = s.evaluate(antworten, list(range(len(s.QUESTIONS))))
pruefe(all(abs(detail[a]["mittel"]) < 0.001 for a in ("EI", "NS", "TF", "JP")),
       "Alles 'Weiss nicht' ergibt vier ausgeglichene Achsen")

print()
print("--- Kurz und genau ---")
kurz = s.waehle_fragen(6)
lang = s.waehle_fragen(12)
pruefe(len(kurz) == 24, "Kurz sind 24 Fragen")
pruefe(len(lang) == 48, "Genau sind 48 Fragen")
for lauf, name in ((kurz, "kurz"), (lang, "genau")):
    for achse in ("EI", "NS", "TF", "JP"):
        im_lauf = [i for i in lauf if s.QUESTIONS[i][1] == achse]
        pruefe(len(im_lauf) == len(lauf) // 4, "%s: gleich viele Fragen je Achse" % name)
        plus = sum(1 for i in im_lauf if s.QUESTIONS[i][2] == 1)
        pruefe(plus * 2 == len(im_lauf), "%s: halbe/halbe Polaritaet" % name)

print()
print("--- Tiefen-Portraets ---")
for sprache in ("de", "ru", "uk", "en"):
    portraets = t.TEXTE[sprache]["portraet"]
    pruefe(set(portraets) == set(s.TYPES), "%s: Portraet fuer alle 16 Typen" % sprache)
    for code, absaetze in portraets.items():
        pruefe(len(absaetze) == 3, "%s: %s hat drei Absaetze" % (sprache, code))
        pruefe(all(len(a) >= 30 for a in absaetze),
               "%s: %s Absaetze haben Substanz" % (sprache, code))
        pruefe(all("{" not in a for a in absaetze),
               "%s: %s ohne Platzhalter" % (sprache, code))
    for code in s.TYPES:
        text = t.build_type_text(code, sprache)
        pruefe(portraets[code][0] in text, "%s: Portraet %s steht im Text" % (sprache, code))
        pruefe(len(text) < 4000, "%s: Portraet %s passt in eine Nachricht" % (sprache, code))

print()
print("--- Tagesimpuls ---")
import datetime as _dt
for sprache in ("de", "ru", "uk", "en"):
    pool = t.TEXTE[sprache]["impulse"]
    pruefe(len(pool) >= 6, "%s: genug Impulse" % sprache)
    pruefe(len(set(pool)) == len(pool), "%s: Impulse sind verschieden" % sprache)
    heute = _dt.date.today()
    erste_woche = [t.tagesimpuls(sprache, heute + _dt.timedelta(days=i)) for i in range(len(pool))]
    pruefe(len(set(erste_woche)) == len(pool), "%s: jeden Tag ein anderer Satz" % sprache)
    pruefe(all(satz.strip() for satz in erste_woche), "%s: kein leerer Impuls" % sprache)

print()
print("--- Uebersicht nach Quadra ---")
uebersicht = t.typen_uebersicht("de")
for quadra in ("Alpha", "Beta", "Gamma", "Delta"):
    pruefe(quadra in uebersicht, "Quadra %s steht in der Uebersicht" % quadra)
pruefe(all(code in uebersicht for code in s.TYPES), "Alle 16 Typen stehen drin")

print()
print("Sprachen: %s" % ", ".join("%s (%s)" % (t.SPRACHEN[k], k) for k in t.SPRACHEN))


print()
print("--- Tiere stimmen in allen Sprachen ---")
# Diese drei waren in ru/uk/en vertauscht (Ameise/Hirsch/Affe).
erwartet = {
    "LSE": {"de": "Ameise", "ru": "Муравей", "uk": "Мураха", "en": "Ant"},
    "EII": {"de": "Hirsch", "ru": "Олень", "uk": "Олень", "en": "Deer"},
    "IEE": {"de": "Affe", "ru": "Обезьяна", "uk": "Мавпа", "en": "Monkey"},
}
for code, sprachen in erwartet.items():
    for sprache, tier in sprachen.items():
        pruefe(t.typ(sprache, code)["tier"] == tier,
               "%s: %s heisst %s" % (sprache, code, tier))
for sprache in ("de", "ru", "uk", "en"):
    tiere = [t.typ(sprache, code)["tier"] for code in s.TYPES]
    pruefe(len(set(tiere)) == 16, "%s: 16 verschiedene Tiere" % sprache)

print()
print("--- Drei Laengen: 12, 24 und 48 Fragen ---")
for pro_achse, erwartet in ((4, 16), (6, 24), (12, 48)):
    fragen = s.waehle_fragen(pro_achse)
    pruefe(len(fragen) == erwartet, "%d pro Achse ergeben %d Fragen" % (pro_achse, erwartet))
    achsen = set(s.QUESTIONS[i][1] for i in fragen)
    pruefe(len(achsen) == 4, "%d pro Achse decken alle vier Achsen ab" % pro_achse)
    pruefe(len(set(fragen)) == erwartet, "%d pro Achse ohne Doppelte" % pro_achse)

print()
print("--- Zurueck-Knopf ---")
try:
    import bot as b
except ImportError:
    # Ohne installierte Telegram-Bibliothek laesst sich bot.py nicht laden.
    # Dann entfallen nur diese Knoepfe-Pruefungen, alles andere laeuft weiter.
    b = None
    pruefe(not STRENG, "Knoepfe geprueft (Telegram-Bibliothek fehlt%s)"
           % ("" if not STRENG else " - mit SOZIONIK_TEST_STRENG=1 ein Fehler"))
if b is not None:
    k1 = b.antwort_tastatur(0, "de")
    pruefe(len(k1.inline_keyboard) == 5, "Frage 1 hat fuenf Antworten und keinen Zurueck-Knopf")
    k2 = b.antwort_tastatur(1, "de")
    pruefe(len(k2.inline_keyboard) == 6, "Frage 2 hat den Zurueck-Knopf")
    pruefe(k2.inline_keyboard[-1][0].callback_data.startswith("z:"),
           "Zurueck-Knopf traegt eine Lauf-Kennung")
    k_lauf = b.antwort_tastatur(3, "de", "ab12")
    pruefe(k_lauf.inline_keyboard[0][0].callback_data == "a:ab12:3:0",
           "Antwort-Knopf traegt die Lauf-Kennung")
    pruefe(k_lauf.inline_keyboard[-1][0].callback_data == "z:ab12",
           "Zurueck-Knopf traegt dieselbe Lauf-Kennung")
    for sprache in ("de", "ru", "uk", "en"):
        k = b.antwort_tastatur(2, sprache)
        pruefe(k.inline_keyboard[-1][0].text == t.ui(sprache, "zurueck_frage"),
               "%s: Zurueck-Knopf ist beschriftet" % sprache)
        pruefe(len(b.antwort_tastatur(0, sprache).inline_keyboard) == 5,
               "%s: Frage 1 ohne Zurueck-Knopf" % sprache)


print()
print("--- Dual-Check: Text und Karte ---")
try:
    import bot as botmod
except ImportError:
    botmod = None
for sprache in ("de", "ru", "uk", "en"):
    for x, y in (("SEI", "ILE"), ("IEI", "SLE"), ("LII", "SEE"), ("EII", "SLI"), ("SEI", "SEI")):
        text = t.build_dual_text(x, y, sprache)
        pruefe(x in text and y in text, "%s: Dual-Text %s/%s nennt beide Codes" % (sprache, x, y))
        pruefe(t.typ(sprache, x)["tier"] in text, "%s: Dual-Text %s/%s nennt das Tier" % (sprache, x, y))
        pruefe(len(text) <= 4000, "%s: Dual-Text %s/%s passt in eine Nachricht" % (sprache, x, y))
        if botmod is not None:
            caption = botmod.dual_karte_caption(x, y, sprache)
            pruefe(x in caption and y in caption,
                   "%s: Karten-Unterschrift %s/%s nennt beide" % (sprache, x, y))
            pruefe(len(caption) <= 200,
                   "%s: Karten-Unterschrift %s/%s ist kurz" % (sprache, x, y))

if botmod is not None:
    for sprache in ("de", "ru", "uk", "en"):
        daten = botmod.baue_dual_karte("SEI", "SLE", sprache)
        pruefe(daten[:2] == b"\xff\xd8", "%s: Dual-Karte ist ein JPEG" % sprache)
        pruefe(len(daten) > 20000, "%s: Dual-Karte hat Inhalt" % sprache)
else:
    print("hinweis - Telegram-Bibliothek fehlt, Karte wird nicht geprueft")

print()
print("--- Gleichstand und Ausgewogenheit ---")
leer = s.evaluate({}, [])
pruefe(all(abs(leer[1][achse]["mittel"]) < 0.05 for achse, _, _ in s.AXES),
       "Ohne Antworten sind alle vier Achsen ausgeglichen")
fragen24 = s.waehle_fragen(6)
alles_stimmt = s.evaluate({i: 2 for i in range(len(fragen24))}, fragen24)
pruefe(all(abs(alles_stimmt[1][achse]["mittel"]) < 0.05 for achse, _, _ in s.AXES),
       "Alles 'Stimmt' hebt sich bei ausgewogenen Fragen auf")
alles_nein = s.evaluate({i: -2 for i in range(len(fragen24))}, fragen24)
pruefe(all(abs(alles_nein[1][achse]["mittel"]) < 0.05 for achse, _, _ in s.AXES),
       "Alles 'Stimmt nicht' hebt sich ebenso auf")
for sprache in ("de", "ru", "uk", "en"):
    text = t.build_unklar_text(sprache)
    pruefe("Keine Diagnose" in text or "Не диагноз" in text or "Не діагноз" in text
           or "Not a diagnosis" in text,
           "%s: Text fuer das unklare Ergebnis nennt den Hinweis" % sprache)

for pro_achse in (4, 6, 12):
    fragen = s.waehle_fragen(pro_achse)
    for achse, _, _ in s.AXES:
        positiv = sum(1 for i in fragen if s.QUESTIONS[i][1] == achse and s.QUESTIONS[i][2] == 1)
        negativ = sum(1 for i in fragen if s.QUESTIONS[i][1] == achse and s.QUESTIONS[i][2] == -1)
        pruefe(positiv == negativ,
               "%d pro Achse: Achse %s hat gleich viele positive und negative Fragen (%d/%d)"
               % (pro_achse, achse, positiv, negativ))

# 9. Neue Texte: Datenschutz, Laengenwechsel, Hinweis auf die lange Version
for sprache in ("de", "ru", "uk", "en"):
    for schluessel in ("datenschutz", "laenger_genauer", "laenge_frage", "laenge_mini",
                       "laenge_kurz", "laenge_lang", "hilfe", "einladung_hinweis"):
        pruefe(bool(t.ui(sprache, schluessel)),
               "%s: Text '%s' ist vorhanden" % (sprache, schluessel))
    pruefe("/vergessen" in t.ui(sprache, "datenschutz"),
           "%s: /datenschutz nennt /vergessen" % sprache)
    pruefe("/laenge" in t.ui(sprache, "hilfe"), "%s: /hilfe nennt /laenge" % sprache)
    pruefe("/datenschutz" in t.ui(sprache, "hilfe"),
           "%s: /hilfe nennt /datenschutz" % sprache)
    pruefe("laenge" in [befehl for befehl, _ in t.BEFEHLE[sprache]],
           "%s: /laenge steht im Befehlsmenue" % sprache)
    pruefe("datenschutz" in [befehl for befehl, _ in t.BEFEHLE[sprache]],
           "%s: /datenschutz steht im Befehlsmenue" % sprache)

for wort in ("Du kommst", "\u0422\u044b \u043f\u0440\u0438\u0448\u0451\u043b",
             "\u0422\u0438 \u043f\u0440\u0438\u0439\u0448\u043e\u0432",
             "You came"):
    pruefe(wort in t.TEXTE["einladung_kontext"],
           "Einladungshinweis vor der Sprachwahl enthaelt '%s'" % wort)

# Unsicheres Ergebnis: nennt die lange Version, bleibt aber unter der
# Telegram-Grenze von 1024 UTF-16-Einheiten (Emoji zaehlen doppelt).
detail = {achse: {"mittel": 0.3} for achse, _, _ in s.AXES}
detail["neutral"] = 12
detail["anzahl"] = 24
zu_lang = []
for code in s.TYPES:
    for sprache in ("de", "ru", "uk", "en"):
        text = t.build_result_text(code, detail, anzahl=24, sprache=sprache)
        if len(text.encode("utf-16-le")) // 2 > 1024:
            zu_lang.append((code, sprache))
        if code == "ILE":
            pruefe("/laenge" in text,
                   "%s: unsicheres Ergebnis mit 24 Fragen nennt /laenge" % sprache)
pruefe(not zu_lang,
       "Unsicheres Ergebnis mit Hinweis passt in die Bildunterschrift (%d Faelle geprueft)"
       % (len(s.TYPES) * 4))
detail["neutral"] = 30
detail["anzahl"] = 48
pruefe("/laenge" not in t.build_result_text("ILE", detail, anzahl=48, sprache="de"),
       "Bei 48 Fragen kommt kein Hinweis auf die lange Version")

# 10. Typischer Satz je Typ und anonyme Zaehler
for sprache in ("de", "ru", "uk", "en"):
    for code in s.TYPES:
        satz = t.satz(sprache, code)
        pruefe(bool(satz), "%s: %s hat einen typischen Satz" % (sprache, code))
        pruefe(len(satz) <= 110, "%s: Satz fuer %s bleibt kurz (%d Zeichen)"
               % (sprache, code, len(satz)))
    pruefe(len(set(t.satz(sprache, c) for c in s.TYPES)) == 16,
           "%s: alle 16 Saetze sind verschieden" % sprache)
    for schluessel in ("stats_gestartet", "stats_abgeschlossen", "stats_einladungen",
                       "stats_bewertungen", "datenschutz_kontakt",
                       "stats_ohne_typ", "vergessen_fehler"):
        pruefe(bool(t.ui(sprache, schluessel)),
               "%s: Text '%s' ist vorhanden" % (sprache, schluessel))
    pruefe("{quote}" in t.ui(sprache, "stats_abgeschlossen"),
           "%s: Abschluss-Zeile hat ein Feld fuer die Quote" % sprache)
    pruefe("{anzahl}" in t.ui(sprache, "stats_ohne_typ"),
           "%s: Zeile ohne Typ hat ein Feld fuer die Zahl" % sprache)
    pruefe("/vergessen" in t.ui(sprache, "vergessen_fehler"),
           "%s: Fehlermeldung beim Loeschen nennt /vergessen" % sprache)
    pruefe("{mail}" in t.ui(sprache, "datenschutz_kontakt"),
           "%s: Kontaktzeile hat ein Feld fuer die Adresse" % sprache)
    info = t.kurzinfo("ILE", sprache)
    pruefe(info.get("satz") == t.satz(sprache, "ILE"),
           "%s: die Teilen-Karte bekommt den typischen Satz" % sprache)

# 11. Zwei bis drei offene Achsen: kein Typ, aber die Achsen genannt
for sprache in ("de", "ru", "uk", "en"):
    for offene in (["EI"], ["EI", "TF"], ["EI", "TF", "JP"]):
        text = t.build_unklar_teil(sprache, offene)
        for achse in offene:
            buchstaben = {"EI": "E/I", "TF": "T/F", "JP": "J/P"}[achse]
            pruefe(buchstaben in text, "%s: Text nennt die offene Achse %s" % (sprache, buchstaben))
        pruefe("Kein eindeutiges" in text or "Однознач" in text or "No clear" in text,
               "%s: Text sagt, dass es kein eindeutiges Ergebnis ist" % sprache)
        pruefe(len(text.encode("utf-16-le")) // 2 <= 4096,
               "%s: Text fuer offene Achsen bleibt eine Nachricht" % sprache)

# 12. Startbildschirm: Flaggen, getrennte Bloecke, Beschreibungen
for sprache in ("de", "ru", "uk", "en"):
    pruefe(sprache in t.FLAGGEN and t.FLAGGEN[sprache].strip(),
           "%s: hat eine Flagge fuer den Sprachknopf" % sprache)
    pruefe(len(t.KURZBESCHREIBUNG[sprache]) <= 120,
           "%s: Kurzbeschreibung passt in 120 Zeichen (%d)"
           % (sprache, len(t.KURZBESCHREIBUNG[sprache])))
    pruefe(len(t.BESCHREIBUNG[sprache]) <= 512,
           "%s: Beschreibung passt in 512 Zeichen (%d)"
           % (sprache, len(t.BESCHREIBUNG[sprache])))
    pruefe("/start" in t.BESCHREIBUNG[sprache],
           "%s: Beschreibung nennt /start" % sprache)

kontext = t.TEXTE["start_kontext"]
pruefe(kontext.count("\n\n") >= 3, "Starttext trennt die vier Bloecke mit Leerzeilen")
for flagge in ("🇩🇪", "🇷🇺", "🇺🇦", "🇬🇧"):
    pruefe(flagge in kontext, "Starttext zeigt die Flagge %s" % flagge)
pruefe(len(kontext.encode("utf-16-le")) // 2 <= 1000,
       "Starttext bleibt kurz genug (%d Zeichen)" % (len(kontext.encode("utf-16-le")) // 2))

# 13. /ueber: was Sozionik ist
for sprache in ("de", "ru", "uk", "en"):
    text = t.ui(sprache, "ueber")
    pruefe(bool(text), "%s: /ueber hat einen Text" % sprache)
    pruefe(len(text) <= 1024, "%s: /ueber bleibt kurz (%d Zeichen)" % (sprache, len(text)))
    pruefe("ueber" in [befehl for befehl, _ in t.BEFEHLE[sprache]],
           "%s: /ueber steht im Befehlsmenue" % sprache)
    pruefe("/ueber" in t.ui(sprache, "hilfe"), "%s: /hilfe nennt /ueber" % sprache)
    klein = text.lower()
    pruefe(("nicht" in klein) or ("не " in klein) or ("not " in klein),
           "%s: /ueber sagt, dass es wissenschaftlich nicht anerkannt ist" % sprache)

# 14. Grenzfall-Regel: genau dann, wenn sich die Antworten aufheben
for anzahl in (4, 6, 12):
    schritt = 1.0 / anzahl
    pruefe(s.ist_grenzfall(0.0, anzahl), "%d Fragen je Achse: Null ist ein Grenzfall" % anzahl)
    pruefe(not s.ist_grenzfall(schritt, anzahl),
           "%d Fragen je Achse: ein Schritt (%.3f) ist kein Grenzfall" % (anzahl, schritt))
    pruefe(not s.ist_grenzfall(-schritt, anzahl),
           "%d Fragen je Achse: ein Schritt im Minus ist kein Grenzfall" % anzahl)
pruefe(s.ist_grenzfall(0.0), "Ohne Anzahl gilt nur die exakte Null als Grenzfall")
pruefe(not s.ist_grenzfall(0.03), "Ohne Anzahl ist 0,03 kein Grenzfall")

# 15. Polaritaet: zustimmend auf eine negativ formulierte Frage wirkt zum zweiten Pol
ei_fragen = [i for i, frage in enumerate(s.QUESTIONS) if frage[1] == "EI"]
ei_positiv = [i for i in ei_fragen if s.QUESTIONS[i][2] == 1][:1]
ei_negativ = [i for i in ei_fragen if s.QUESTIONS[i][2] == -1][:1]
_, detail_pos = s.evaluate({0: 2}, ei_positiv)
pruefe(detail_pos["EI"]["buchstabe"] == "E",
       "Stimmt auf eine positiv formulierte EI-Frage ergibt E")
_, detail_neg = s.evaluate({0: 2}, ei_negativ)
pruefe(detail_neg["EI"]["buchstabe"] == "I",
       "Stimmt auf eine negativ formulierte EI-Frage ergibt I")
_, detail_beide = s.evaluate({0: 2, 1: 2}, ei_positiv + ei_negativ)
pruefe(detail_beide["EI"]["summe"] == 0,
       "Zustimmung auf beide Formulierungen hebt sich auf (Summe 0)")

# 16. Gleichstand: keine geratene Richtung, Achse gilt als offen
_, gleich = s.evaluate({0: 2, 1: -1, 2: 1}, ei_positiv + ei_positiv + ei_negativ)
pruefe(gleich["EI"]["summe"] == 0, "Gleichstand ergibt Summe 0")
pruefe(s.ist_grenzfall(gleich["EI"]["mittel"], gleich["EI"]["anzahl"]),
       "Gleichstand wird als Grenzfall erkannt")
pruefe("EI" in s.offene_achsen(gleich), "Gleichstand steht in den offenen Achsen")

# 17. Ausgeglichen ist nicht gleich ausgeglichen: ruhig, zerrissen, keine Angabe
ei_pos = [i for i, f in enumerate(s.QUESTIONS) if f[1] == "EI" and f[2] == 1][:2]
ei_neg = [i for i, f in enumerate(s.QUESTIONS) if f[1] == "EI" and f[2] == -1][:2]
_, d_ruhig = s.evaluate({0: 1, 1: -1, 2: 1, 3: -1}, ei_pos + ei_neg)
pruefe(s.ist_grenzfall(d_ruhig["EI"]["mittel"], d_ruhig["EI"]["anzahl"]),
       "Ruhiger Gleichstand (+1/-1) ist ein Grenzfall")
pruefe(s.ausgleichsart(d_ruhig["EI"]) == "ausgeglichen",
       "Ruhiger Gleichstand heisst ausgeglichen")

_, d_zerrissen = s.evaluate({0: 2, 1: -2, 2: 2, 3: -2}, ei_pos + ei_neg)
pruefe(s.ist_grenzfall(d_zerrissen["EI"]["mittel"], d_zerrissen["EI"]["anzahl"]),
       "Zerrissener Gleichstand (+2/-2) ist ein Grenzfall")
pruefe(s.ausgleichsart(d_zerrissen["EI"]) == "zerrissen",
       "Zerrissener Gleichstand heisst zerrissen")
pruefe(d_zerrissen["EI"]["varianz"] >= s.ZERRISSEN_AB,
       "Varianz bei +2/-2 liegt ueber der Schwelle (%.2f)" % d_zerrissen["EI"]["varianz"])

_, d_leer = s.evaluate({0: 0, 1: 0, 2: 0, 3: 0}, ei_pos + ei_neg)
pruefe(s.ausgleichsart(d_leer["EI"]) == "keine_angabe",
       "Nur Weiss nicht heisst keine Angabe")

_, d_klar = s.evaluate({0: 2, 1: 2, 2: -2, 3: -2}, ei_pos + ei_neg)
pruefe(not s.ist_grenzfall(d_klar["EI"]["mittel"], d_klar["EI"]["anzahl"]),
       "Klare Richtung ist kein Grenzfall")

for sprache in ("de", "ru", "uk", "en"):
    for art in ("ausgeglichen", "zerrissen", "keine_angabe"):
        pruefe(bool(t.ui(sprache, "staerke_" + art)),
               "%s: Wort fuer %s vorhanden" % (sprache, art))
pruefe(t.intensitaet_wort("de", d_zerrissen["EI"]) == "hin- und hergerissen",
       "Karte zeigt bei zerrissenem Gleichstand das richtige Wort")
pruefe(t.intensitaet_wort("de", d_leer["EI"]) == "keine Angabe",
       "Karte zeigt bei lauter Weiss-nicht das richtige Wort")

print()
if fehler:
    print("%d Pruefungen fehlgeschlagen." % len(fehler))
    raise SystemExit(1)
print("Alle Pruefungen bestanden: %d Pruefungen. Ergebnislaenge %d bis %d Zeichen."
      % (len(gepruefte), min(laengen), max(laengen)))
