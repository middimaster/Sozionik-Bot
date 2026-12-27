"""Sozionik-Test: Fragen, Typen und Auswertung.

Reine Python-Logik ohne Telegram-Bibliothek, damit sie sich einzeln testen laesst.
Typen, Tiere, Duale und Konflikte stammen aus Sozionik_Master (Blatt "Typen",
Tier-Zuordnung nach Blatt "Korrekturen" = Katalog).
"""

# Antworten von links nach rechts, mit ihren Punktwerten.
ANSWER_LABELS = ["Stimmt", "Eher ja", "Eher nein", "Stimmt nicht"]
ANSWER_VALUES = [2, 1, -1, -2]

# Achsen: (Name, erster Buchstabe, zweiter Buchstabe)
AXES = [
    ("EI", "E", "I"),
    ("NS", "N", "S"),
    ("TF", "T", "F"),
    ("JP", "J", "P"),
]

# Fragen als (Text, Achse, Richtung).
# Richtung +1: Zustimmung zaehlt fuer den ersten Buchstaben der Achse (E, N, T, J).
# Richtung -1: Zustimmung zaehlt fuer den Gegenpol (I, S, F, P).
# Also: negativ formulierte Fragen zaehlen umgekehrt. Genau das war der Fehler
# in der alten bot.py, wo jede Zustimmung pauschal fuer den ersten Buchstaben zaehlte.
QUESTIONS = [
    # --- E / I ---
    ("Ich fühle mich wohl in großen Gruppen und rede gerne mit vielen Menschen.", "EI", 1),
    ("Ich ziehe es vor, meine Gedanken zuerst allein zu sortieren.", "EI", -1),
    ("Interaktion mit Menschen gibt mir Energie.", "EI", 1),
    ("Ich brauche regelmäßig Rückzug, um wieder Energie zu bekommen.", "EI", -1),
    ("Spontane soziale Treffen gefallen mir besser als feste Pläne zu Hause.", "EI", 1),
    ("Lange soziale Aktivitäten erschöpfen mich.", "EI", -1),
    ("Ich mag es, neue Menschen kennenzulernen.", "EI", 1),
    ("Ich bevorzuge tiefe Gespräche mit wenigen Menschen statt oberflächlichem Austausch.", "EI", -1),
    # --- N / S ---
    ("Ich denke oft über zukünftige Möglichkeiten nach.", "NS", 1),
    ("Ich interessiere mich für große Ideen und abstrakte Themen.", "NS", 1),
    ("Ich achte stark auf Details und konkrete Fakten.", "NS", -1),
    ("Routinen und praktische Abläufe sind mir wichtig.", "NS", -1),
    ("Ich verliere mich leicht in Gedanken über das, was sein könnte.", "NS", 1),
    ("Ich bevorzuge praktische Arbeiten mit greifbaren Ergebnissen.", "NS", -1),
    ("Ich analysiere gern langfristige Konsequenzen.", "NS", 1),
    ("Ich vertraue mehr auf direkte Wahrnehmung als auf Intuition.", "NS", -1),
    ("Ich erkenne oft symbolische Bedeutungen im Alltag.", "NS", 1),
    ("Ich verstehe Dinge am besten durch praktische Erfahrung.", "NS", -1),
    # --- T / F ---
    ("Ich treffe Entscheidungen eher logisch als emotional.", "TF", 1),
    ("Gerechtigkeit ist mir wichtiger als Harmonie.", "TF", 1),
    ("Ich analysiere Konflikte zuerst rational.", "TF", 1),
    ("Ich äußere meine Gefühle offen.", "TF", -1),
    ("Man hält mich eher für rational und distanziert.", "TF", 1),
    ("Harmonie in Beziehungen ist mir sehr wichtig.", "TF", -1),
    ("Ich glaube, emotionale Faktoren sind genauso wichtig wie Logik.", "TF", -1),
    ("Ich habe kein Problem damit, schwierige Wahrheiten auszusprechen.", "TF", 1),
    ("Ich setze klare Ziele und verfolge sie rational.", "TF", 1),
    ("Ich entscheide oft nach Bauchgefühl.", "TF", -1),
    # --- J / P ---
    ("Ich plane meinen Alltag gerne im Voraus.", "JP", 1),
    ("Ich ändere meine Pläne spontan, wenn es besser erscheint.", "JP", -1),
    ("Ich fühle mich wohl, wenn mein Umfeld strukturiert ist.", "JP", 1),
    ("Ich mag Flexibilität und Freiheit im Alltag.", "JP", -1),
    ("Ich plane gerne Termine, um Überraschungen zu vermeiden.", "JP", 1),
    ("Ich fühle mich wohl beim Improvisieren.", "JP", -1),
    ("Ich verfolge langfristige Ziele strukturiert.", "JP", 1),
    ("Zu viele Pläne engen mich ein.", "JP", -1),
    ("Ich mache Dinge gerne gründlich und vollständig.", "JP", 1),
    ("Unter Zeitdruck arbeite ich oft kreativer.", "JP", -1),
]

# Vier Buchstaben (E/I, N/S, T/F, J/P) -> Sozionik-Code.
# J = rational, P = irrational. Die Sozionik-Kuerzel stellen die Hauptfunktion
# voran (rationale Typen L/E, irrationale I/S), darum ist die Reihenfolge anders.
TYP_NAMEN = {
    "ENTP": "ILE", "ISFP": "SEI", "ESFJ": "ESE", "INTJ": "LII",
    "ENFJ": "EIE", "ISTJ": "LSI", "ESTP": "SLE", "INFP": "IEI",
    "ESFP": "SEE", "INTP": "ILI", "ENTJ": "LIE", "ISFJ": "ESI",
    "ESTJ": "LSE", "INFJ": "EII", "ENFP": "IEE", "ISTP": "SLI",
}

QUADRA = {
    "Alpha": "Neugier, Offenheit, Freude am Erkunden. Man diskutiert gern und lässt jedem seinen Weg.",
    "Beta": "Kraft, Disziplin, klare Führung. Man will Ziele erreichen und zusammengehören.",
    "Gamma": "Pragmatismus, Unabhängigkeit, Ergebnisse zählen. Man denkt in langen Linien.",
    "Delta": "Persönliche Entwicklung, Lebensqualität, Nähe zur Natur. Man verbessert, was schon gut ist.",
}

TYPES = {
    "ILE": dict(kurz="ENTp", rolle="Entdecker", tier="Otter", emoji="🦦", quadra="Alpha", dual="SEI", konflikt="ESI",
                staerken="Kreativ, erfinderisch, flexibel", schwaechen="Unruhig, leicht abgelenkt"),
    "SEI": dict(kurz="ISFp", rolle="Vermittler", tier="Panda", emoji="🐼", quadra="Alpha", dual="ILE", konflikt="LIE",
                staerken="Ruhe, Harmonie, Sinnlichkeit", schwaechen="Bequem, passiv"),
    "ESE": dict(kurz="ESFj", rolle="Enthusiast", tier="Schwan", emoji="🦢", quadra="Alpha", dual="LII", konflikt="ILI",
                staerken="Wärme, Offenheit, Schönheit, macht andere glücklich", schwaechen="Stimmungsschwankungen, oberflächlich"),
    "LII": dict(kurz="INTj", rolle="Analytiker", tier="Eule", emoji="🦉", quadra="Alpha", dual="ESE", konflikt="SEE",
                staerken="Logisch, erkennt Muster, baut Systeme", schwaechen="Kalt, verliert sich in Theorien"),
    "EIE": dict(kurz="ENFj", rolle="Mentor", tier="Hahn", emoji="🐓", quadra="Beta", dual="LSI", konflikt="SLI",
                staerken="Motivator, Charisma, bringt Bewegung", schwaechen="Drama, übertreibend"),
    "LSI": dict(kurz="ISTj", rolle="Inspektor", tier="Bison", emoji="🦬", quadra="Beta", dual="EIE", konflikt="IEE",
                staerken="Diszipliniert, zuverlässig, schützt Ordnung", schwaechen="Starr, wenig flexibel"),
    "SLE": dict(kurz="ESTp", rolle="Marschall", tier="Wildschwein", emoji="🐗", quadra="Beta", dual="IEI", konflikt="EII",
                staerken="Mutig, direkt, kraftvoll", schwaechen="Rücksichtslos, aggressiv"),
    "IEI": dict(kurz="INFp", rolle="Lyriker", tier="Schmetterling", emoji="🦋", quadra="Beta", dual="SLE", konflikt="LSE",
                staerken="Intuitiv, fantasievoll, sanft", schwaechen="Launenhaft, weltfremd"),
    "SEE": dict(kurz="ESFp", rolle="Politiker", tier="Tiger", emoji="🐯", quadra="Gamma", dual="ILI", konflikt="LII",
                staerken="Charismatisch, kraftvoll, mutig", schwaechen="Machtgierig, manipulierend"),
    "ILI": dict(kurz="INTp", rolle="Kritiker", tier="Fuchs", emoji="🦊", quadra="Gamma", dual="SEE", konflikt="ESE",
                staerken="Strategisch, erkennt Entwicklungen früh, umgeht Gefahren", schwaechen="Rückzug, Sarkasmus, misstrauisch"),
    "LIE": dict(kurz="ENTj", rolle="Unternehmer", tier="Adler", emoji="🦅", quadra="Gamma", dual="ESI", konflikt="SEI",
                staerken="Visionär, energisch, durchsetzungsstark", schwaechen="Ungeduldig, dominant"),
    "ESI": dict(kurz="ISFj", rolle="Bewahrer", tier="Hund", emoji="🐕", quadra="Gamma", dual="LIE", konflikt="ILE",
                staerken="Treue, Loyalität, klare Werte", schwaechen="Streng, starr im Urteil"),
    "LSE": dict(kurz="ESTj", rolle="Verwalter", tier="Ameise", emoji="🐜", quadra="Delta", dual="EII", konflikt="IEI",
                staerken="Fleißig, organisiert, diszipliniert", schwaechen="Starr, überarbeitet"),
    "EII": dict(kurz="INFj", rolle="Humanist", tier="Hirsch", emoji="🦌", quadra="Delta", dual="LSE", konflikt="SLE",
                staerken="Empathisch, moralisch, schützend", schwaechen="Naiv, konfliktscheu"),
    "IEE": dict(kurz="ENFp", rolle="Ratgeber", tier="Affe", emoji="🐒", quadra="Delta", dual="SLI", konflikt="LSI",
                staerken="Neugierig, verspielt, kontaktfreudig", schwaechen="Sprunghaft, unverbindlich"),
    "SLI": dict(kurz="ISTp", rolle="Meister", tier="Bär", emoji="🐻", quadra="Delta", dual="IEE", konflikt="EIE",
                staerken="Stark, zuverlässig, bodenständig", schwaechen="Schweigsam, grob"),
}

DISCLAIMER = "Nur zur Unterhaltung und Selbstreflexion. Keine Diagnose."


def question_count():
    return len(QUESTIONS)


def evaluate(answers):
    """answers: dict {Frage-Index: Punktwert aus ANSWER_VALUES}.

    Gibt zurueck: Typ-Code, pro Achse die Summe und ob es ein Grenzfall ist.
    """
    sums = {}
    votes = {}
    for axis, first, second in AXES:
        sums[axis] = 0
        votes[axis] = 0

    for index, value in answers.items():
        if index < 0 or index >= len(QUESTIONS):
            continue
        _, axis, richtung = QUESTIONS[index]
        sums[axis] += value * richtung
        if value * richtung > 0:
            votes[axis] += 1
        elif value * richtung < 0:
            votes[axis] -= 1

    letters = []
    detail = {}
    for axis, first, second in AXES:
        total = sums[axis]
        if total > 0:
            letter = first
        elif total < 0:
            letter = second
        elif votes[axis] > 0:
            letter = first
        else:
            # Alles widerspruchsfrei ausgeglichen: Grenzfall, zweiter Buchstabe.
            letter = second
        letters.append(letter)
        detail[axis] = {
            "summe": total,
            "buchstabe": letter,
            "knapp": abs(total) <= 2,
            "erster": first,
            "zweiter": second,
        }

    schluessel = "".join(letters)
    detail["schluessel"] = schluessel
    return TYP_NAMEN[schluessel], detail


def build_result_text(code, detail):
    """Baut die Ergebnis-Nachricht als HTML (parse_mode=HTML)."""
    typ = TYPES[code]
    dual = TYPES[typ["dual"]]
    konflikt = TYPES[typ["konflikt"]]

    zeilen = [
        f"<b>Dein Sozionik-Typ: {code} – {typ['rolle']}</b>",
        f"{typ['emoji']} Dein Tier: <b>{typ['tier']}</b>",
        "",
        f"<b>Quadra: {typ['quadra']}</b>",
        QUADRA[typ["quadra"]],
        "",
        "<b>Stärken</b>",
        typ["staerken"],
        "",
        "<b>Schwächen</b>",
        typ["schwaechen"],
        "",
        f"<b>Dual: {typ['dual']} – {dual['rolle']} ({dual['tier']})</b>",
        "Der Typ, der dich am besten ergänzt. Mit ihm fühlt es sich leicht an.",
        "",
        f"<b>Konflikt: {typ['konflikt']} – {konflikt['rolle']} ({konflikt['tier']})</b>",
        "Der Typ, an dem du dich am meisten reibst. Kostet Kraft, erklärt aber viel.",
        "",
        "<b>Deine Achsen</b>",
    ]

    for axis, first, second in AXES:
        info = detail[axis]
        summe = info["summe"]
        if summe > 0:
            verhaeltnis = f"{first} +{summe}"
        elif summe < 0:
            verhaeltnis = f"{second} +{abs(summe)}"
        else:
            verhaeltnis = "ausgeglichen"
        marke = " (Grenzfall)" if info["knapp"] else ""
        zeilen.append(f"{first}/{second}: {verhaeltnis}{marke}")

    zeilen += ["", f"<i>{DISCLAIMER}</i>", "", "Nochmal? /erneut"]
    return "\n".join(zeilen)


# ---------------------------------------------------------------------------
# Beziehungen, Typen-Uebersicht, Karten
# ---------------------------------------------------------------------------

# Beschriftung der vier Achsen fuer Texte in normaler Sprache
ACHSEN_TEXT = {
    ("EI", "E"): "extravertiert",
    ("EI", "I"): "introvertiert",
    ("NS", "N"): "intuitiv",
    ("NS", "S"): "sinnlich-praktisch",
    ("TF", "T"): "logisch",
    ("TF", "F"): "emotional",
    ("JP", "J"): "planend",
    ("JP", "P"): "spontan",
}

GEMEINSAM = {
    ("EI", "E"): "Ihr geht beide gern auf Menschen zu und redet viel.",
    ("EI", "I"): "Ihr braucht beide Rückzug und lasst einander Luft.",
    ("NS", "N"): "Ihr denkt beide in Bildern und Möglichkeiten, ihr kommt schnell ins Erzählen.",
    ("NS", "S"): "Ihr bleibt beide beim Konkreten, das macht Absprachen einfach.",
    ("TF", "T"): "Ihr bleibt beide bei der Sache, ohne dass einer das als Kälte nimmt.",
    ("TF", "F"): "Ihr achtet beide auf die Stimmung, keiner muss sich erklären.",
    ("JP", "J"): "Ihr mögt beide Klarheit, Termine stehen bei euch.",
    ("JP", "P"): "Ihr lasst beide laufen, keiner macht dem anderen Druck.",
}

UNTERSCHIEDLICH = {
    "EI": "Der eine lädt sich bei Menschen auf, der andere braucht danach Ruhe. "
          "Sprecht ab, wer wann seine Ruhe bekommt, sonst nimmt einer das persönlich.",
    "NS": "Der eine redet in Möglichkeiten, der andere in Fakten. Beides wird gebraucht, "
          "aber man redet leicht aneinander vorbei.",
    "TF": "Der eine entscheidet nach Logik, der andere nach Gefühl. Keiner hat unrecht, "
          "sie sprechen nur verschiedene Sprachen.",
    "JP": "Der eine will den Plan, der andere die Freiheit. Ohne Absprache fühlt sich "
          "einer gegängelt und der andere im Stich gelassen.",
}

FRAGEN = {
    "EI": "Wann brauchst du Menschen, wann Ruhe? Erzählt euch je eine Situation.",
    "NS": "Was war dein letzter Plan, der nur in deinem Kopf existiert hat?",
    "TF": "Erzähl eine Entscheidung, bei der Logik und Gefühl auseinandergingen.",
    "JP": "Wie sieht dein Sonntag aus, wenn nichts geplant ist?",
}

RELATIONSTEXT = {
    "dual": "Der Typ, der dich am besten ergänzt. Mit ihm fühlt es sich leicht an.",
    "konflikt": "Der Typ, an dem du dich am meisten reibst. Kostet Kraft, erklärt aber viel.",
    "gleich": "Derselbe Typ. Ihr versteht euch ohne Erklärung, dafür fehlt die Reibung, "
              "die einen weiterbringt.",
}


def achsen(code):
    """Vier Buchstaben zu einem Typ-Code, z.B. IEI -> ['I','N','F','P']."""
    return list(TYPES[code]["kurz"].upper())


def beziehung(a, b):
    """Was zwischen zwei Typen feststeht, ohne zu raten."""
    gleich = a == b
    dual = TYPES[a]["dual"] == b
    konflikt = TYPES[a]["konflikt"] == b
    gemeinsam = []
    verschieden = []
    for achse, erster, zweiter in AXES:
        position = [x[0] for x in AXES].index(achse)
        if achsen(a)[position] == achsen(b)[position]:
            gemeinsam.append(achse)
        else:
            verschieden.append(achse)
    return {
        "gleich": gleich,
        "dual": dual,
        "konflikt": konflikt,
        "quadra_gleich": TYPES[a]["quadra"] == TYPES[b]["quadra"],
        "gemeinsam": gemeinsam,
        "verschieden": verschieden,
    }


def build_dual_text(a, b):
    """Beziehungsauswertung in Saetzen: Harmonien, Reibungen, Gespraechsanregung."""
    info = beziehung(a, b)
    typ_a, typ_b = TYPES[a], TYPES[b]

    zeilen = [
        "<b>Dein Typ: %s – %s</b> (%s)" % (a, typ_a["rolle"], typ_a["tier"]),
        "<b>Sein Typ: %s – %s</b> (%s)" % (b, typ_b["rolle"], typ_b["tier"]),
        "",
    ]

    if info["dual"]:
        zeilen += ["<b>Dual</b>", RELATIONSTEXT["dual"], ""]
    elif info["konflikt"]:
        zeilen += ["<b>Konflikt</b>", RELATIONSTEXT["konflikt"], ""]
    elif info["gleich"]:
        zeilen += ["<b>Gleicher Typ</b>", RELATIONSTEXT["gleich"], ""]
    else:
        zeilen += [
            "Kein Dual, kein Konflikt. Das heißt nichts Schlechtes: die meisten Paare "
            "sind weder das eine noch das andere.",
            "",
        ]

    if info["quadra_gleich"]:
        zeilen += [
            "<b>Gleiche Quadra: %s</b>" % typ_a["quadra"],
            QUADRA[typ_a["quadra"]],
            "",
        ]
    else:
        zeilen += [
            "<b>Verschiedene Quadras: %s und %s</b>" % (typ_a["quadra"], typ_b["quadra"]),
            "Was der einen Quadra wichtig ist, zählt für die andere wenig. Das ist "
            "meist der tiefere Unterschied, tiefer als die vier Buchstaben.",
            "",
        ]

    harmonien = [GEMEINSAM[(achse, achsen(a)[[x[0] for x in AXES].index(achse)])]
                 for achse in info["gemeinsam"]]
    if info["quadra_gleich"]:
        harmonien.append("Ihr teilt die Werte eurer Quadra, das trägt im Alltag mehr als einzelne Vorlieben.")

    reibungen = [UNTERSCHIEDLICH[achse] for achse in info["verschieden"]]
    if not info["quadra_gleich"]:
        reibungen.append("Eure Quadren passen nicht zusammen. Das merkt man nicht an einem Streit, "
                         "sondern daran, was einem im Zusammenleben wichtig ist.")

    if harmonien:
        zeilen.append("<b>Was zusammengeht</b>")
        zeilen += ["• " + text for text in harmonien]
        zeilen.append("")
    if reibungen:
        zeilen.append("<b>Was reibt</b>")
        zeilen += ["• " + text for text in reibungen]
        zeilen.append("")

    fragen = [FRAGEN[achse] for achse in info["verschieden"]][:2]
    if not fragen:
        fragen = ["Was war der Moment, in dem du gemerkt hast, dass ihr gleich tickt?"]
    zeilen.append("<b>Zum Reden</b>")
    zeilen += ["• " + text for text in fragen]
    zeilen += [
        "",
        "Das ist eine Gesprächsanregung, kein Urteil über euch.",
        "",
        "<i>%s</i>" % DISCLAIMER,
    ]
    return "\n".join(zeilen)


def build_type_text(code):
    """Kurzporträt eines Typs fuer /typen."""
    typ = TYPES[code]
    dual = TYPES[typ["dual"]]
    konflikt = TYPES[typ["konflikt"]]
    return "\n".join([
        "<b>%s – %s</b>" % (code, typ["rolle"]),
        "%s %s · Quadra %s" % (typ["emoji"], typ["tier"], typ["quadra"]),
        "",
        "<b>Stärken</b>",
        typ["staerken"],
        "",
        "<b>Schwächen</b>",
        typ["schwaechen"],
        "",
        "<b>Dual</b> %s – %s (%s)" % (typ["dual"], dual["rolle"], dual["tier"]),
        "<b>Konflikt</b> %s – %s (%s)" % (typ["konflikt"], konflikt["rolle"], konflikt["tier"]),
        "",
        "<i>%s</i>" % DISCLAIMER,
    ])


def typen_uebersicht():
    """Alle 16 Typen als Liste, fuer /typen."""
    zeilen = ["<b>Die 16 Typen</b>", "Tipp einen an, dann siehst du mehr.", ""]
    for code in TYPES:
        typ = TYPES[code]
        zeilen.append("%s %s · %s – %s" % (typ["emoji"], code, typ["rolle"], typ["tier"]))
    return "\n".join(zeilen)


def kurzinfo(code):
    """Die Zeilen fuer die Teilen-Karte."""
    typ = TYPES[code]
    return {
        "code": code,
        "rolle": typ["rolle"],
        "tier": typ["tier"],
        "quadra": typ["quadra"],
        "dual": "%s %s" % (typ["dual"], TYPES[typ["dual"]]["tier"]),
        "konflikt": "%s %s" % (typ["konflikt"], TYPES[typ["konflikt"]]["tier"]),
        "staerken": typ["staerken"],
    }
