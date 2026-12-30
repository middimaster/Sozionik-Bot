"""Sozionik-Test: Fragen, Typen und Auswertung.

Reine Python-Logik ohne Telegram-Bibliothek, damit sie sich einzeln testen laesst.
Typen, Tiere, Duale und Konflikte stammen aus Sozionik_Master (Blatt "Typen",
Tier-Zuordnung nach Blatt "Korrekturen" = Katalog).
"""

import random

# Antworten von links nach rechts, mit ihren Punktwerten.
ANSWER_LABELS = ["Stimmt", "Eher ja", "Weiß nicht", "Eher nein", "Stimmt nicht"]
ANSWER_VALUES = [2, 1, 0, -1, -2]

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
    ("Ich ergreife in einer Gruppe meistens zuerst das Wort.", "EI", 1),
    ("Ich denke laut, während ich mit anderen rede.", "EI", 1),
    ("Ich lerne am liebsten im Gespräch mit anderen.", "EI", 1),
    ("Ein Tag mit vielen Menschen macht mich lebendig.", "EI", 1),
    ("Telefonate mit Fremden schiebe ich lieber auf.", "EI", -1),
    ("Nach einem langen Tag mit vielen Menschen brauche ich Stille.", "EI", -1),
    ("Bei Treffen bleibe ich lieber im Hintergrund.", "EI", -1),
    ("Ich brauche Tage ganz für mich, sonst werde ich unruhig.", "EI", -1),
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
    ("Ich stelle mir gern vor, wie die Dinge in zehn Jahren aussehen könnten.", "NS", 1),
    ("Ich mag Bücher und Filme, die mich zum Nachdenken bringen.", "NS", 1),
    ("Ich erkläre Dinge gern mit Bildern und Vergleichen.", "NS", 1),
    ("Ich merke sofort, wenn in einem Raum etwas nicht an seinem Platz ist.", "NS", -1),
    ("Ich arbeite am liebsten mit Dingen, die ich anfassen kann.", "NS", -1),
    ("Ich halte mich lieber an das, was sich bewährt hat.", "NS", -1),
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
    ("Ich prüfe eine Behauptung lieber nach, als sie einfach zu glauben.", "TF", 1),
    ("In einer Diskussion zählt das bessere Argument, nicht wer es sagt.", "TF", 1),
    ("Ich sehe einem Menschen an, wie es ihm geht.", "TF", -1),
    ("Ich richte mich lieber danach, was der Gruppe guttut, als nach der Regel.", "TF", -1),
    ("Ein Streit liegt mir noch lange im Magen, auch wenn er sachlich war.", "TF", -1),
    ("Ich tröste andere oft, bevor ich nach einer Lösung suche.", "TF", -1),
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
    ("Ich schreibe mir auf, was ich diese Woche erledigen will.", "JP", 1),
    ("Ich erledige Dinge lieber sofort als später.", "JP", 1),
    ("Ich fühle mich besser, wenn eine Entscheidung gefallen ist.", "JP", 1),
    ("Ich entscheide mich gern erst im letzten Moment.", "JP", -1),
    ("Ich fange mehrere Dinge an und sehe dann, was daraus wird.", "JP", -1),
    ("Feste Pläne fürs Wochenende mag ich nicht.", "JP", -1),
    # --- Zweite Haelfte: 64 weitere Fragen, je Achse 8 positiv, 8 negativ ---
    ("Auf einer Feier komme ich leicht mit Fremden ins Gespräch.", "EI", 1),
    ("Wenn ich allein zu Hause bin, suche ich das Gespräch.", "EI", 1),
    ("Ich arbeite lieber in einem Raum, in dem noch andere sind.", "EI", 1),
    ("Wenn mich etwas freut, rufe ich gleich jemanden an.", "EI", 1),
    ("Ich habe gern viele Bekannte um mich.", "EI", 1),
    ("Ich denke besser, wenn ich mit jemandem rede.", "EI", 1),
    ("Auf neue Kollegen gehe ich von selbst zu.", "EI", 1),
    ("Nach einer Woche ohne Menschen werde ich unruhig.", "EI", 1),
    ("Ein Wochenende allein erholt mich mehr als eine Party.", "EI", -1),
    ("Ich antworte auf Nachrichten lieber später und schriftlich.", "EI", -1),
    ("In vollen Räumen verliere ich schnell die Kraft.", "EI", -1),
    ("Ich überlege lange, bevor ich jemanden anspreche.", "EI", -1),
    ("Ich arbeite am liebsten mit geschlossener Tür.", "EI", -1),
    ("Gruppenarbeit strengt mich mehr an, als sie mir gibt.", "EI", -1),
    ("Nach einem Telefonat brauche ich erst mal Ruhe.", "EI", -1),
    ("Fremde anzusprechen kostet mich Überwindung.", "EI", -1),
    ("Ich frage mich oft, wie die Dinge anders laufen könnten.", "NS", 1),
    ("In einer neuen Idee sehe ich sofort mehrere Möglichkeiten.", "NS", 1),
    ("Ich lese lieber über Theorien als über Anleitungen.", "NS", 1),
    ("Ich merke mir Muster besser als einzelne Zahlen.", "NS", 1),
    ("Ich denke gern über Dinge nach, die es noch nicht gibt.", "NS", 1),
    ("Im Gespräch springe ich gern zu den großen Zusammenhängen.", "NS", 1),
    ("Zukunftsfragen interessieren mich mehr als die Nachrichten von heute.", "NS", 1),
    ("In einer Geschichte ahne ich früh, worauf sie hinausläuft.", "NS", 1),
    ("Ich merke mir Preise, Termine und Zahlen genau.", "NS", -1),
    ("Ich lese lieber die Anleitung, als zu raten.", "NS", -1),
    ("Ich beschreibe Dinge gern so genau, wie sie sind.", "NS", -1),
    ("Ich verlasse mich auf das, was ich sehe und anfasse.", "NS", -1),
    ("Ich koche lieber nach Rezept als frei.", "NS", -1),
    ("Ich brauche Beispiele, nicht nur Erklärungen.", "NS", -1),
    ("Ich merke sofort, wenn eine Rechnung nicht stimmt.", "NS", -1),
    ("Ich arbeite gern mit klaren, überprüfbaren Angaben.", "NS", -1),
    ("Lieber eine unangenehme Wahrheit als eine freundliche Unwahrheit.", "TF", 1),
    ("Wenn jemand weint, überlege ich erst, was jetzt zu tun ist.", "TF", 1),
    ("Ich bewerte eine Idee nach ihrem Nutzen, nicht nach ihrer Herkunft.", "TF", 1),
    ("In einer Gruppe übernehme ich die sachliche Rolle.", "TF", 1),
    ("Ich kann eine Entscheidung gegen die Stimmung im Raum treffen.", "TF", 1),
    ("Ich nenne Fehler direkt, damit sie behoben werden.", "TF", 1),
    ("Mich überzeugt ein Argument, nicht der Ton.", "TF", 1),
    ("Wichtiger als allen zu gefallen ist, dass es funktioniert.", "TF", 1),
    ("An einem Menschen merke ich zuerst, wie es ihm geht, dann was er sagt.", "TF", -1),
    ("Ich kann nicht entscheiden, wenn sich alle unwohl fühlen.", "TF", -1),
    ("Ich sage lieber nichts Kritisches, um niemanden zu verletzen.", "TF", -1),
    ("Ich entscheide danach, was sich für die Menschen um mich richtig anfühlt.", "TF", -1),
    ("Eine Kränkung bleibt mir länger als ein Argument.", "TF", -1),
    ("Ich ändere meine Meinung, wenn ich merke, dass sie verletzt.", "TF", -1),
    ("Ich achte mehr auf den Ton als auf den Inhalt.", "TF", -1),
    ("Ich suche zuerst das Gespräch, dann die Lösung.", "TF", -1),
    ("Ich mache mir morgens einen Plan für den Tag.", "JP", 1),
    ("Ich mag es nicht, wenn eine Verabredung kurzfristig verschoben wird.", "JP", 1),
    ("Ich räume auf, bevor ich anfange zu arbeiten.", "JP", 1),
    ("Unangenehme Dinge erledige ich zuerst.", "JP", 1),
    ("Ich mag Listen, auf denen ich abhaken kann.", "JP", 1),
    ("Ich weiß gern früh, wie der Tag läuft.", "JP", 1),
    ("Ich fühle mich unwohl, solange eine Sache offen ist.", "JP", 1),
    ("Ich bin lieber zu früh da als zu spät.", "JP", 1),
    ("Ich lasse den Tag lieber auf mich zukommen.", "JP", -1),
    ("Ich entscheide schnell und ändere es später.", "JP", -1),
    ("Ich habe mehrere Dinge gleichzeitig offen und mag das.", "JP", -1),
    ("Ich räume erst auf, wenn es mich stört.", "JP", -1),
    ("Ich mag es, wenn sich Pläne noch ändern können.", "JP", -1),
    ("Ich fange mit dem an, was mir gerade Spaß macht.", "JP", -1),
    ("Ich brauche keine Liste, ich merke mir das.", "JP", -1),
    ("Ein freier Tag ohne Vorhaben ist für mich der beste.", "JP", -1),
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


# So viele Fragen pro Achse stellt ein Durchlauf (Haelfte positiv, Haelfte negativ).
PRO_ACHSE = 6


def fragen_pro_lauf(anzahl_pro_achse=None):
    """Wie viele Fragen ein Durchlauf stellt (Vorgabe: PRO_ACHSE je Achse)."""
    return (anzahl_pro_achse or PRO_ACHSE) * len(AXES)


def question_count():
    return len(QUESTIONS)


def waehle_fragen(anzahl_pro_achse=None, zufall=None):
    """Waehlt zufaellig eine ausgewogene Teilmenge der Fragen.

    Pro Achse kommt die Haelfte aus den positiv formulierten und die Haelfte
    aus den negativ formulierten Fragen. So kippt die Auswertung nicht, wenn
    jemand zu allem "Stimmt" sagt.
    """
    zufall = zufall or random
    anzahl_pro_achse = anzahl_pro_achse or PRO_ACHSE
    auswahl = []
    for achse, _, _ in AXES:
        positiv = [i for i, frage in enumerate(QUESTIONS) if frage[1] == achse and frage[2] == 1]
        negativ = [i for i, frage in enumerate(QUESTIONS) if frage[1] == achse and frage[2] == -1]
        haelfte = anzahl_pro_achse // 2
        auswahl += zufall.sample(positiv, haelfte)
        auswahl += zufall.sample(negativ, anzahl_pro_achse - haelfte)
    zufall.shuffle(auswahl)
    return auswahl


def evaluate(answers, fragen=None):
    """answers: {Position im Lauf: Punktwert aus ANSWER_VALUES}.

    fragen: die Liste der gestellten Fragen-Indizes (aus waehle_fragen).
    Ohne fragen wird der ganze Fragenkatalog angenommen.

    Gerechnet wird pro Achse der Mittelwert, also Summe geteilt durch die Zahl
    der gestellten Fragen dieser Achse. Dadurch sind Laeufe mit unterschiedlich
    vielen Fragen vergleichbar. Der Mittelwert liegt zwischen -2 und +2.
    """
    if fragen is None:
        fragen = list(range(len(QUESTIONS)))

    summen = {}
    zahlen = {}
    stimmen = {}
    quadrate = {}
    neutrale = {}
    for achse, _, _ in AXES:
        summen[achse] = 0
        zahlen[achse] = 0
        stimmen[achse] = 0
        quadrate[achse] = 0
        neutrale[achse] = 0

    for position, wert in answers.items():
        if position < 0 or position >= len(fragen):
            continue
        _, achse, richtung = QUESTIONS[fragen[position]]
        summen[achse] += wert * richtung
        quadrate[achse] += (wert * richtung) ** 2
        zahlen[achse] += 1
        if wert == 0:
            neutrale[achse] += 1
        if wert * richtung > 0:
            stimmen[achse] += 1
        elif wert * richtung < 0:
            stimmen[achse] -= 1

    neutral = sum(1 for wert in answers.values() if wert == 0)

    letters = []
    detail = {}
    for achse, erster, zweiter in AXES:
        anzahl = zahlen[achse]
        mittel = (summen[achse] / anzahl) if anzahl else 0.0
        if mittel > 0:
            buchstabe = erster
        elif mittel < 0:
            buchstabe = zweiter
        elif stimmen[achse] > 0:
            buchstabe = erster
        else:
            # Widerspruchsfrei ausgeglichen: Grenzfall, zweiter Buchstabe.
            buchstabe = zweiter
        letters.append(buchstabe)
        varianz = (quadrate[achse] / anzahl) - (mittel * mittel) if anzahl else 0.0
        detail[achse] = {
            "summe": summen[achse],
            "anzahl": anzahl,
            "mittel": mittel,
            "varianz": varianz,
            "neutral": neutrale[achse],
            "extrem": sum(1 for i, w in answers.items()
                          if 0 <= i < len(fragen)
                          and QUESTIONS[fragen[i]][1] == achse and abs(w) == 2),
            "buchstabe": buchstabe,
            "knapp": abs(mittel) <= 0.5,
            "erster": erster,
            "zweiter": zweiter,
        }

    schluessel = "".join(letters)
    detail["schluessel"] = schluessel
    detail["anzahl"] = len(answers)
    detail["neutral"] = neutral
    return TYP_NAMEN[schluessel], detail


def ist_grenzfall(mittel, anzahl=None):
    """Heben sich die Antworten einer Achse genau auf?

    Der Mittelwert ist immer ein Vielfaches von 1/anzahl. Ein fester Wert wie
    0,05 trifft deshalb heute nur den exakten Ausgleich, waere aber bei einer
    laengeren Testvariante (mehr Fragen je Achse) falsch: bei 24 Fragen je
    Achse waere schon ein einziger Schritt (1/24 = 0,042) "ausgeglichen".
    Darum wird direkt mit einem Schritt gerechnet.
    """
    if not anzahl:
        return abs(mittel) < 1e-9
    return abs(mittel) < (1.0 / anzahl) - 1e-9


# Ab dieser Streuung gilt ein ausgeglichener Wert als zerrissen statt ruhig.
# Die Werte je Antwort liegen zwischen -2 und +2; eine Varianz von 1,5 heisst,
# dass im Schnitt deutlich mehr als eine Stufe Abstand zum Mittel besteht.
ZERRISSEN_AB = 1.5


def ausgleichsart(info):
    """Wie ein ausgeglichener Wert zustande kommt.

    "keine_angabe": alle Antworten dieser Achse waren "Weiss nicht".
    "zerrissen":    die Antworten gingen weit auseinander, oft in beide
                    Richtungen (Varianz ab ZERRISSEN_AB).
    "ausgeglichen": alles dazwischen, also ruhig in der Mitte.
    """
    anzahl = info.get("anzahl") or 0
    if anzahl and (info.get("neutral") or 0) >= anzahl:
        return "keine_angabe"
    if (info.get("varianz") or 0.0) >= ZERRISSEN_AB:
        return "zerrissen"
    return "ausgeglichen"


def offene_achsen(detail):
    """Achsen, auf denen sich die Antworten genau aufheben."""
    offen = []
    for achse, _, _ in AXES:
        info = detail.get(achse) or {}
        if ist_grenzfall(info.get("mittel", 0.0), info.get("anzahl")):
            offen.append(achse)
    return offen


def zusatzfrage(fragen, achse, zufall=None):
    """Eine noch nicht gestellte Frage fuer diese Achse, oder None."""
    zufall = zufall or random
    offen = [i for i, frage in enumerate(QUESTIONS)
             if frage[1] == achse and i not in fragen]
    return zufall.choice(offen) if offen else None


def kipptyp(code, achse):
    """Welcher Typ bei einer offenen Achse stattdessen herauskäme."""
    namen = [name for name, _, _ in AXES]
    if achse not in namen or code not in TYPES:
        return None
    stelle = namen.index(achse)
    buchstaben = achsen(code)
    _, erster, zweiter = AXES[stelle]
    buchstaben[stelle] = zweiter if buchstaben[stelle] == erster else erster
    return TYP_NAMEN.get("".join(buchstaben))


def build_result_text(code, detail, anzahl=None):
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
        mittel = info["mittel"]
        if ist_grenzfall(mittel, info.get("anzahl")):
            verhaeltnis = "ausgeglichen"
        else:
            seite = first if mittel > 0 else second
            if abs(mittel) <= 0.5:
                staerke = "knapp"
            elif abs(mittel) < 1.2:
                staerke = "klar"
            else:
                staerke = "deutlich"
            verhaeltnis = f"{seite} {staerke}"
        zeilen.append(f"{first}/{second}: {verhaeltnis}")

    if anzahl:
        zeilen += ["", f"Grundlage: {anzahl} von {len(QUESTIONS)} Fragen, zufällig ausgewählt."]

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


def nachbarn(code):
    """Die vier Typen, die genau eine Achse anders liegen.

    Aus der Idee des Stichwort-Tests von socioniko.net: wenn die Beschreibung
    nur halb passt, lohnt der Blick auf die Nachbartypen.
    """
    kurz = TYPES[code]["kurz"].upper()
    namen = [eintrag[0] for eintrag in AXES]
    ergebnis = []
    for achse, erster, zweiter in AXES:
        stelle = namen.index(achse)
        anderer = zweiter if kurz[stelle] == erster else erster
        neu = kurz[:stelle] + anderer + kurz[stelle + 1:]
        nachbar = TYP_NAMEN.get(neu)
        if nachbar and nachbar != code and nachbar not in ergebnis:
            ergebnis.append(nachbar)
    return ergebnis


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
