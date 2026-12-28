"""Alle Texte des Bots in vier Sprachen.

Deutsch ist die Quelle: Fragen und Typentexte auf Deutsch stehen in
sozionik.py, hier stehen nur die Übersetzungen dafür. Alles, was der Nutzer
sonst liest (Begrüßung, Knöpfe, Meldungen, Ergebnis, Karte), steht für alle
vier Sprachen hier.

Dieses Modul baut auch die Nachrichten zusammen, weil dafür Texte und Daten
zusammenkommen.
"""

import sozionik

SPRACHEN = {
    "de": "Deutsch",
    "ru": "Русский",
    "uk": "Українська",
    "en": "English",
}

ANTWORTEN = {
    "de": ["Stimmt", "Eher ja", "Weiß nicht", "Eher nein", "Stimmt nicht"],
    "ru": ["Верно", "Скорее да", "Не знаю", "Скорее нет", "Неверно"],
    "uk": ["Правильно", "Скоріше так", "Не знаю", "Скоріше ні", "Неправильно"],
    "en": ["Agree", "Rather yes", "Not sure", "Rather no", "Disagree"],
}

TEXTE = {
    "de": {
        "ui": {
            "begruessung": (
                "Hallo! Hier ist der Sozionik-Test.\n\n"
                "{anzahl} Fragen, jede mit fünf Antworten. Dauert etwa fünf Minuten.\n"
                "Bei jedem Durchlauf kommen andere Fragen aus einem Pool von {pool}.\n\n"
                "Am Ende bekommst du deinen Typ mit Tier, Quadra, Stärken und Schwächen, "
                "dazu Dual und Konflikt.\n\n"
                "Danach: /typen zeigt alle 16 Typen, /dual den Vergleich mit einem anderen Typ.\n\n"
                "Ich merke mir nur deinen Typ, damit /dual ihn kennt. Keine Antworten, "
            "keine Namen. Mit /vergessen ist er wieder weg."
            ),
            "hilfe": (
                "/start – Test beginnen\n"
                "/erneut – von vorne anfangen\n"
                "/abbrechen – aufhören\n"
                "/typen – alle 16 Typen mit Tieren\n"
                "/dual – Beziehung zu einem anderen Typ\n"
                "/sprache – Sprache wechseln\n"
                "/vergessen – gemerkten Typ löschen\n"
                "/stats – Zahlen (nur für den Betreiber)\n"
                "/hilfe – diese Übersicht"
            ),
            "frage_kopf": "Frage {nummer} von {anzahl}",
            "fertig": "Fertig! Alle {anzahl} Fragen sind beantwortet.",
            "erneut": "Alles klar, wir fangen von vorne an.",
            "abgebrochen": "Abgebrochen. Mit /start geht es wieder los.",
            "bitte_start": "Bitte mit /start beginnen.",
            "schon_beantwortet": "Diese Frage ist schon beantwortet.",
            "typen_titel": "Die 16 Typen",
            "typen_hinweis": "Tipp einen an, dann siehst du mehr.",
            "dual_eigener": "Welcher ist dein Typ?",
            "dual_partner": "Welcher Typ ist der andere?",
            "dual_dein_typ": "Dein Typ: {code}. Und welcher ist der andere?",
            "dual_unbekannt": "Den Typ kenne ich nicht. Erlaubt sind: {liste}",
            "karte_knopf": "Karte zum Weiterleiten",
            "karte_caption": "Zum Weiterleiten einfach diese Nachricht weiterleiten.",
            "karte_bauen": "Karte wird gebaut …",
            "zurueck": "◀ Alle Typen",
            "karte_kurz": "Karte",
            "sprache_frage": "In welcher Sprache?",
            "sprache_gesetzt": "Sprache: {sprache}",
            "stats_verboten": (
                "Die Zahlen gehören dem Betreiber des Bots. Deinen eigenen Typ "
                "bekommst du mit /start."
            ),
            "stats_nicht_eingerichtet": (
                "Statistik ist noch nicht eingerichtet. In Render fehlen "
                "UPSTASH_REDIS_REST_URL und UPSTASH_REDIS_REST_TOKEN."
            ),
            "stats_fehler": "Die Statistik antwortet gerade nicht. Bitte später noch einmal.",
            "stats_titel": "Sozionik-Bot: Zahlen",
            "stats_gesamt": "Tests insgesamt: {anzahl}",
            "stats_woche": "Diese Woche (KW {kw}): {anzahl}",
            "stats_typen": "Typen",
            "stats_leer": "Noch keine Tests abgeschlossen.",
            "stats_hinweis": (
                "Nur Zählung: Typ und Kalenderwoche. Keine Namen, keine Antworten, keine User-IDs."
            ),
            "dein_typ": "Dein Sozionik-Typ: {code} – {rolle}",
            "dein_tier": "Dein Tier: {tier}",
            "quadra": "Quadra: {quadra}",
            "staerken": "Stärken",
            "schwaechen": "Schwächen",
            "dual": "Dual: {code} – {rolle} ({tier})",
            "konflikt": "Konflikt: {code} – {rolle} ({tier})",
            "achsen": "Deine Achsen",
            "grundlage": "Grundlage: {anzahl} von {pool} Fragen.",
            "nochmal": "Nochmal? /erneut",
            "typ_kopf": "{code} – {rolle}",
            "typ_zeile": "{emoji} {tier} · Quadra {quadra}",
            "dual_kopf": "Dein Typ: {code} – {rolle} ({tier})",
            "partner_kopf": "Sein Typ: {code} – {rolle} ({tier})",
            "was_zusammengeht": "Was zusammengeht",
            "was_reibt": "Was reibt",
            "zum_reden": "Zum Reden",
            "gespraechsanregung": "Das ist eine Gesprächsanregung, kein Urteil über euch.",
            "kein_dual": (
                "Kein Dual, kein Konflikt. Das heißt nichts Schlechtes: die meisten Paare "
                "sind weder das eine noch das andere."
            ),
            "quadra_gleich_kopf": "Gleiche Quadra: {quadra}",
            "quadra_anders_kopf": "Verschiedene Quadras: {eigene} und {fremde}",
            "quadra_anders_text": (
                "Was der einen Quadra wichtig ist, zählt für die andere wenig. Das ist "
                "meist der tiefere Unterschied, tiefer als die vier Buchstaben."
            ),
            "quadra_gleich_satz": (
                "Ihr teilt die Werte eurer Quadra, das trägt im Alltag mehr als einzelne Vorlieben."
            ),
            "quadra_anders_satz": (
                "Eure Quadren passen nicht zusammen. Das merkt man nicht an einem Streit, "
                "sondern daran, was einem im Zusammenleben wichtig ist."
            ),
            "relation_dual": "Dual",
            "relation_konflikt": "Konflikt",
            "relation_gleich": "Gleicher Typ",
            "staerke_ausgeglichen": "ausgeglichen",
            "staerke_knapp": "knapp",
            "staerke_klar": "klar",
            "staerke_deutlich": "deutlich",
            "karte_staerken": "STÄRKEN",
            "karte_disclaimer_1": "Nur zur Unterhaltung und Selbstreflexion.",
            "karte_disclaimer_2": "Keine Diagnose.",
        },
        "relation": {
            "dual": "Der Typ, der dich am besten ergänzt. Mit ihm wird es leicht.",
            "konflikt": "Der Typ, an dem du dich am meisten reibst. Kostet Kraft.",
            "gleich": (
                "Derselbe Typ. Ihr versteht euch ohne Erklärung, dafür fehlt die Reibung, "
                "die einen weiterbringt."
            ),
        },
        "gemeinsam": {
            "EI_E": "Ihr geht beide gern auf Menschen zu und redet viel.",
            "EI_I": "Ihr braucht beide Rückzug und lasst einander Luft.",
            "NS_N": "Ihr denkt beide in Bildern und Möglichkeiten, ihr kommt schnell ins Erzählen.",
            "NS_S": "Ihr bleibt beide beim Konkreten, das macht Absprachen einfach.",
            "TF_T": "Ihr bleibt beide bei der Sache, ohne dass einer das als Kälte nimmt.",
            "TF_F": "Ihr achtet beide auf die Stimmung, keiner muss sich erklären.",
            "JP_J": "Ihr mögt beide Klarheit, Termine stehen bei euch.",
            "JP_P": "Ihr lasst beide laufen, keiner macht dem anderen Druck.",
        },
        "unterschiedlich": {
            "EI": (
                "Der eine lädt sich bei Menschen auf, der andere braucht danach Ruhe. "
                "Sprecht ab, wer wann seine Ruhe bekommt, sonst nimmt einer das persönlich."
            ),
            "NS": (
                "Der eine redet in Möglichkeiten, der andere in Fakten. Beides wird gebraucht, "
                "aber man redet leicht aneinander vorbei."
            ),
            "TF": (
                "Der eine entscheidet nach Logik, der andere nach Gefühl. Keiner hat unrecht, "
                "sie sprechen nur verschiedene Sprachen."
            ),
            "JP": (
                "Der eine will den Plan, der andere die Freiheit. Ohne Absprache fühlt sich "
                "einer gegängelt und der andere im Stich gelassen."
            ),
        },
        "fragen_dual": {
            "EI": "Wann brauchst du Menschen, wann Ruhe? Erzählt euch je eine Situation.",
            "NS": "Was war dein letzter Plan, der nur in deinem Kopf existiert hat?",
            "TF": "Erzähl eine Entscheidung, bei der Logik und Gefühl auseinandergingen.",
            "JP": "Wie sieht dein Sonntag aus, wenn nichts geplant ist?",
            "gleich": "Was war der Moment, in dem du gemerkt hast, dass ihr gleich tickt?",
        },
        "disclaimer": "Nur zur Unterhaltung und Selbstreflexion. Keine Diagnose.",
    },
}

TEXTE["ru"] = {
    "ui": {
        "begruessung": (
            "Привет! Это тест по соционике.\n\n"
            "{anzahl} вопросов, у каждого пять ответов. Займёт около пяти минут.\n"
            "Каждый раз вопросы другие, из набора в {pool}.\n\n"
            "В конце — твой тип с животным, квадра, сильные и слабые стороны, "
            "а также дуал и конфликт.\n\n"
            "Потом: /typen — все 16 типов, /dual — сравнение с другим типом.\n\n"
            "Я запоминаю только твой тип, чтобы /dual его знал. Ни ответов, ни имён. "
            "/vergessen удалит его."
        ),
        "hilfe": (
            "/start — начать тест\n"
            "/erneut — начать заново\n"
            "/abbrechen — остановить\n"
            "/typen — все 16 типов с животными\n"
            "/dual — отношения с другим типом\n"
            "/sprache — сменить язык\n"
            "/vergessen — удалить сохранённый тип\n"
            "/stats — цифры (только для владельца)\n"
            "/hilfe — эта справка"
        ),
        "frage_kopf": "Вопрос {nummer} из {anzahl}",
        "fertig": "Готово! Отвечено на все {anzahl} вопросов.",
        "erneut": "Хорошо, начнём заново.",
        "abgebrochen": "Остановлено. Продолжить: /start",
        "bitte_start": "Начни с /start.",
        "schon_beantwortet": "На этот вопрос уже ответили.",
        "typen_titel": "16 типов",
        "typen_hinweis": "Нажми на тип, чтобы увидеть больше.",
        "dual_eigener": "Какой тип у тебя?",
        "dual_partner": "А какой тип у другого?",
        "dual_dein_typ": "Твой тип: {code}. А у другого?",
        "dual_unbekannt": "Такого типа я не знаю. Есть: {liste}",
        "karte_knopf": "Карточка для пересылки",
        "karte_caption": "Чтобы поделиться, просто перешли это сообщение.",
        "karte_bauen": "Строю карточку …",
        "zurueck": "◀ Все типы",
        "karte_kurz": "Карточка",
        "sprache_frage": "На каком языке?",
        "sprache_gesetzt": "Язык: {sprache}",
        "stats_verboten": (
            "Эти цифры принадлежат владельцу бота. Свой тип можно узнать через /start."
        ),
        "stats_nicht_eingerichtet": (
            "Статистика ещё не настроена. В Render не хватает "
            "UPSTASH_REDIS_REST_URL и UPSTASH_REDIS_REST_TOKEN."
        ),
        "stats_fehler": "Статистика сейчас не отвечает. Попробуй позже.",
        "stats_titel": "Sozionik-бот: цифры",
        "stats_gesamt": "Тестов всего: {anzahl}",
        "stats_woche": "На этой неделе (KW {kw}): {anzahl}",
        "stats_typen": "Типы",
        "stats_leer": "Пока нет завершённых тестов.",
        "stats_hinweis": (
            "Только счёт: тип и календарная неделя. Ни имён, ни ответов, ни ID."
        ),
        "dein_typ": "Твой соционический тип: {code} – {rolle}",
        "dein_tier": "Твоё животное: {tier}",
        "quadra": "Квадра: {quadra}",
        "staerken": "Сильные стороны",
        "schwaechen": "Слабые стороны",
        "dual": "Дуал: {code} – {rolle} ({tier})",
        "konflikt": "Конфликт: {code} – {rolle} ({tier})",
        "achsen": "Твои оси",
        "grundlage": "Основа: {anzahl} из {pool} вопросов.",
        "nochmal": "Ещё раз? /erneut",
        "typ_kopf": "{code} – {rolle}",
        "typ_zeile": "{emoji} {tier} · квадра {quadra}",
        "dual_kopf": "Твой тип: {code} – {rolle} ({tier})",
        "partner_kopf": "Его тип: {code} – {rolle} ({tier})",
        "was_zusammengeht": "Что сходится",
        "was_reibt": "Что цепляет",
        "zum_reden": "О чём поговорить",
        "gespraechsanregung": "Это повод для разговора, а не приговор вам двоим.",
        "kein_dual": (
            "Ни дуал, ни конфликт. Это не плохо: большинство пар — ни то, ни другое."
        ),
        "quadra_gleich_kopf": "Одна квадра: {quadra}",
        "quadra_anders_kopf": "Разные квадры: {eigene} и {fremde}",
        "quadra_anders_text": (
            "Что важно одной квадре, для другой почти ничего не значит. Обычно это "
            "различие глубже, чем четыре буквы."
        ),
        "quadra_gleich_satz": (
            "Вы делите ценности своей квадры, в быту это держит крепче, чем отдельные привычки."
        ),
        "quadra_anders_satz": (
            "Ваши квадры не совпадают. Это заметно не в ссоре, а в том, что каждому "
            "важно в совместной жизни."
        ),
        "relation_dual": "Дуал",
        "relation_konflikt": "Конфликт",
        "relation_gleich": "Тот же тип",
        "staerke_ausgeglichen": "уравновешено",
        "staerke_knapp": "слабо",
        "staerke_klar": "ясно",
        "staerke_deutlich": "явно",
        "karte_staerken": "СИЛЬНЫЕ СТОРОНЫ",
        "karte_disclaimer_1": "Только для развлечения",
        "karte_disclaimer_2": "и саморефлексии. Не диагноз.",
    },
    "relation": {
        "dual": "Тип, который лучше всего тебя дополняет. С ним легко.",
        "konflikt": "Тип, с которым больше всего трения. Забирает силы.",
        "gleich": (
            "Тот же тип. Понимаете друг друга без слов, но не хватает трения, "
            "которое двигает вперёд."
        ),
    },
    "gemeinsam": {
        "EI_E": "Вы оба легко идёте к людям и много говорите.",
        "EI_I": "Вам обоим нужен покой, и вы даёте друг другу воздух.",
        "NS_N": "Вы оба думаете образами и возможностями, разговор завязывается сам.",
        "NS_S": "Вы оба держитесь конкретного, договориться легко.",
        "TF_T": "Вы оба держитесь сути, и никто не считает это холодностью.",
        "TF_F": "Вы оба чувствуете настроение, никому не надо объясняться.",
        "JP_J": "Вы оба любите ясность, встречи у вас стоят в календаре.",
        "JP_P": "Вы оба даёте друг другу свободу, никто не давит.",
    },
    "unterschiedlich": {
        "EI": (
            "Один заряжается от людей, другому потом нужен покой. Договоритесь, кому "
            "когда нужна тишина, иначе один примет это на свой счёт."
        ),
        "NS": (
            "Один говорит возможностями, другой фактами. Нужно и то и другое, но легко "
            "пройти мимо друг друга."
        ),
        "TF": (
            "Один решает логикой, другой чувством. Никто не неправ, просто разные языки."
        ),
        "JP": (
            "Одному нужен план, другому свобода. Без договорённости один чувствует "
            "давление, а другой — что его оставили."
        ),
    },
    "fragen_dual": {
        "EI": "Когда тебе нужны люди, а когда покой? Расскажите по одной ситуации.",
        "NS": "Какой твой последний план остался только в голове?",
        "TF": "Расскажи о решении, где логика и чувство разошлись.",
        "JP": "Как выглядит твоё воскресенье, если ничего не запланировано?",
        "gleich": "Когда ты заметил, что вы реагируете одинаково?",
    },
    "disclaimer": "Только для развлечения и саморефлексии. Не диагноз.",
    "quadra": {
        "Alpha": (
            "Любопытство, открытость, радость узнавать новое. Любят обсуждать "
            "и дают каждому идти своим путём."
        ),
        "Beta": (
            "Сила, дисциплина, ясное руководство. Хотят достигать целей и быть вместе."
        ),
        "Gamma": (
            "Прагматизм, независимость, важны результаты. Думают на длинную дистанцию."
        ),
        "Delta": (
            "Личное развитие, качество жизни, близость к природе. Улучшают то, "
            "что уже хорошо."
        ),
    },
    "typen": {
        "ILE": ("Искатель", "Выдра", "Творческий, изобретательный, гибкий", "Неспокойный, быстро отвлекается"),
        "SEI": ("Посредник", "Панда", "Спокойствие, гармония, чувственность", "Ленивый, пассивный"),
        "ESE": ("Энтузиаст", "Лебедь", "Тепло, открытость, красота, радует других", "Перепады настроения, поверностность"),
        "LII": ("Аналитик", "Сова", "Логичный, видит закономерности, строит системы", "Холодный, теряется в теориях"),
        "EIE": ("Наставник", "Петух", "Вдохновляет, обаяние, приводит в движение", "Драматичность, преувеличения"),
        "LSI": ("Инспектор", "Бизон", "Дисциплинированный, надёжный, бережёт порядок", "Жёсткий, мало гибкий"),
        "SLE": ("Маршал", "Кабан", "Смелый, прямой, сильный", "Безжалостный, агрессивный"),
        "IEI": ("Лирик", "Бабочка", "Чувствительный, с фантазией, мягкий", "Переменчивый, оторван от реальности"),
        "SEE": ("Политик", "Тигр", "Харизматичный, сильный, смелый", "Властолюбивый, манипулирует"),
        "ILI": ("Критик", "Лис", "Стратег, рано видит развитие, обходит опасности", "Уходит в себя, сарказм, недоверчивый"),
        "LIE": ("Предприниматель", "Орёл", "Видит главное, энергичный, пробивной", "Нетерпеливый, властный"),
        "ESI": ("Хранитель", "Собака", "Верность, лояльность, ясные ценности", "Суровый, жёсткий в суждениях"),
        "LSE": ("Управляющий", "Олень", "Трудолюбивый, организованный, дисциплинированный", "Жёсткий, перегружен работой"),
        "EII": ("Гуманист", "Обезьяна", "Чуткий, нравственный, оберегает", "Наивный, избегает конфликтов"),
        "IEE": ("Советчик", "Муравей", "Любознательный, игривый, общительный", "Непостоянный, без обязательств"),
        "SLI": ("Мастер", "Медведь", "Сильный, надёжный, основательный", "Молчаливый, резкий"),
    },
}

TEXTE["uk"] = {
    "ui": {
        "begruessung": (
            "Привіт! Це тест із соціоніки.\n\n"
            "{anzahl} питань, у кожного п'ять відповідей. Займе близько п'яти хвилин.\n"
            "Щоразу питання інші, з набору на {pool}.\n\n"
            "Наприкінці — твій тип із твариною, квадра, сильні та слабкі сторони, "
            "а також дуал і конфлікт.\n\n"
            "Потім: /typen — усі 16 типів, /dual — порівняння з іншим типом.\n\n"
            "Я запам'ятовую лише твій тип, щоб /dual його знав. Ні відповідей, ні імен. "
            "/vergessen видалить його."
        ),
        "hilfe": (
            "/start — почати тест\n"
            "/erneut — почати знову\n"
            "/abbrechen — зупинити\n"
            "/typen — усі 16 типів із тваринами\n"
            "/dual — стосунки з іншим типом\n"
            "/sprache — змінити мову\n"
            "/vergessen — видалити збережений тип\n"
            "/stats — цифри (лише для власника)\n"
            "/hilfe — ця довідка"
        ),
        "frage_kopf": "Питання {nummer} з {anzahl}",
        "fertig": "Готово! Відповіли на всі {anzahl} питань.",
        "erneut": "Гаразд, почнемо спочатку.",
        "abgebrochen": "Зупинено. Продовжити: /start",
        "bitte_start": "Почни з /start.",
        "schon_beantwortet": "На це питання вже відповіли.",
        "typen_titel": "16 типів",
        "typen_hinweis": "Натисни на тип, щоб побачити більше.",
        "dual_eigener": "Який тип у тебе?",
        "dual_partner": "А який тип в іншого?",
        "dual_dein_typ": "Твій тип: {code}. А в іншого?",
        "dual_unbekannt": "Такого типу я не знаю. Є: {liste}",
        "karte_knopf": "Картка для пересилання",
        "karte_caption": "Щоб поділитися, просто перешли це повідомлення.",
        "karte_bauen": "Будую картку …",
        "zurueck": "◀ Усі типи",
        "karte_kurz": "Картка",
        "sprache_frage": "Якою мовою?",
        "sprache_gesetzt": "Мова: {sprache}",
        "stats_verboten": (
            "Ці цифри належать власнику бота. Свій тип можна дізнатися через /start."
        ),
        "stats_nicht_eingerichtet": (
            "Статистика ще не налаштована. У Render бракує "
            "UPSTASH_REDIS_REST_URL і UPSTASH_REDIS_REST_TOKEN."
        ),
        "stats_fehler": "Статистика зараз не відповідає. Спробуй пізніше.",
        "stats_titel": "Sozionik-бот: цифри",
        "stats_gesamt": "Тестів усього: {anzahl}",
        "stats_woche": "Цього тижня (KW {kw}): {anzahl}",
        "stats_typen": "Типи",
        "stats_leer": "Поки немає завершених тестів.",
        "stats_hinweis": (
            "Лише підрахунок: тип і календарний тиждень. Ні імен, ні відповідей, ні ID."
        ),
        "dein_typ": "Твій соціонічний тип: {code} – {rolle}",
        "dein_tier": "Твоя тварина: {tier}",
        "quadra": "Квадра: {quadra}",
        "staerken": "Сильні сторони",
        "schwaechen": "Слабкі сторони",
        "dual": "Дуал: {code} – {rolle} ({tier})",
        "konflikt": "Конфлікт: {code} – {rolle} ({tier})",
        "achsen": "Твої осі",
        "grundlage": "Основа: {anzahl} з {pool} питань.",
        "nochmal": "Ще раз? /erneut",
        "typ_kopf": "{code} – {rolle}",
        "typ_zeile": "{emoji} {tier} · квадра {quadra}",
        "dual_kopf": "Твій тип: {code} – {rolle} ({tier})",
        "partner_kopf": "Його тип: {code} – {rolle} ({tier})",
        "was_zusammengeht": "Що сходиться",
        "was_reibt": "Що зачіпає",
        "zum_reden": "Про що поговорити",
        "gespraechsanregung": "Це привід для розмови, а не вирок вам двом.",
        "kein_dual": (
            "Ні дуал, ні конфлікт. Це не погано: більшість пар — ні те, ні інше."
        ),
        "quadra_gleich_kopf": "Одна квадра: {quadra}",
        "quadra_anders_kopf": "Різні квадри: {eigene} і {fremde}",
        "quadra_anders_text": (
            "Те, що важливе одній квадрі, для іншої майже нічого не важить. Зазвичай "
            "ця різниця глибша, ніж чотири літери."
        ),
        "quadra_gleich_satz": (
            "Ви поділяєте цінності своєї квадри, у побуті це тримає міцніше, ніж окремі звички."
        ),
        "quadra_anders_satz": (
            "Ваші квадри не збігаються. Це помітно не в сварці, а в тому, що кожному "
            "важливе в спільному житті."
        ),
        "relation_dual": "Дуал",
        "relation_konflikt": "Конфлікт",
        "relation_gleich": "Той самий тип",
        "staerke_ausgeglichen": "врівноважено",
        "staerke_knapp": "слабко",
        "staerke_klar": "ясно",
        "staerke_deutlich": "виразно",
        "karte_staerken": "СИЛЬНІ СТОРОНИ",
        "karte_disclaimer_1": "Лише для розваги",
        "karte_disclaimer_2": "та самопізнання. Не діагноз.",
    },
    "relation": {
        "dual": "Тип, який найкраще тебе доповнює. З ним легко.",
        "konflikt": "Тип, з яким найбільше тертя. Забирає сили.",
        "gleich": (
            "Той самий тип. Розумієте одне одного без слів, але бракує тертя, "
            "яке рухає вперед."
        ),
    },
    "gemeinsam": {
        "EI_E": "Ви обидва легко йдете до людей і багато говорите.",
        "EI_I": "Вам обом потрібен спокій, і ви даєте одне одному простір.",
        "NS_N": "Ви обидва думаєте образами й можливостями, розмова зав'язується сама.",
        "NS_S": "Ви обидва тримаєтеся конкретного, домовитися легко.",
        "TF_T": "Ви обидва тримаєтеся суті, і ніхто не вважає це холодністю.",
        "TF_F": "Ви обидва відчуваєте настрій, нікому не треба пояснюватися.",
        "JP_J": "Ви обидва любите ясність, зустрічі у вас у календарі.",
        "JP_P": "Ви обидва даєте одне одному свободу, ніхто не тисне.",
    },
    "unterschiedlich": {
        "EI": (
            "Один заряджається від людей, іншому потім потрібен спокій. Домовтеся, "
            "кому коли потрібна тиша, інакше один сприйме це особисто."
        ),
        "NS": (
            "Один говорить можливостями, інший фактами. Потрібне і те, й те, але легко "
            "пройти повз одне одного."
        ),
        "TF": (
            "Один вирішує логікою, інший почуттям. Ніхто не помиляється, просто різні мови."
        ),
        "JP": (
            "Одному потрібен план, іншому свобода. Без домовленості один відчуває тиск, "
            "а інший — що його покинули."
        ),
    },
    "fragen_dual": {
        "EI": "Коли тобі потрібні люди, а коли спокій? Розкажіть по одній ситуації.",
        "NS": "Який твій останній план залишився лише в голові?",
        "TF": "Розкажи про рішення, де логіка й почуття розійшлися.",
        "JP": "Як виглядає твоя неділя, якщо нічого не заплановано?",
        "gleich": "Коли ти помітив, що ви реагуєте однаково?",
    },
    "disclaimer": "Лише для розваги та самопізнання. Не діагноз.",
    "quadra": {
        "Alpha": (
            "Цікавість, відкритість, радість пізнання. Люблять обговорювати й дають "
            "кожному йти своїм шляхом."
        ),
        "Beta": (
            "Сила, дисципліна, ясне керівництво. Хочуть досягати цілей і бути разом."
        ),
        "Gamma": (
            "Прагматизм, незалежність, важливі результати. Думають на довгу дистанцію."
        ),
        "Delta": (
            "Особистий розвиток, якість життя, близькість до природи. Покращують те, "
            "що вже добре."
        ),
    },
    "typen": {
        "ILE": ("Дослідник", "Видра", "Творчий, винахідливий, гнучкий", "Неспокійний, швидко відволікається"),
        "SEI": ("Посередник", "Панда", "Спокій, гармонія, чуттєвість", "Лінивий, пасивний"),
        "ESE": ("Ентузіаст", "Либідь", "Тепло, відкритість, краса, радує інших", "Перепади настрою, поверховість"),
        "LII": ("Аналітик", "Сова", "Логічний, бачить закономірності, будує системи", "Холодний, губиться в теоріях"),
        "EIE": ("Наставник", "Півень", "Надихає, харизма, приводить у рух", "Драматичність, перебільшення"),
        "LSI": ("Інспектор", "Бізон", "Дисциплінований, надійний, береже порядок", "Жорсткий, мало гнучкий"),
        "SLE": ("Маршал", "Кабан", "Сміливий, прямий, сильний", "Безжальний, агресивний"),
        "IEI": ("Лірик", "Метелик", "Чутливий, з фантазією, м'який", "Мінливий, відірваний від реальності"),
        "SEE": ("Політик", "Тигр", "Харизматичний, сильний, сміливий", "Владолюбний, маніпулює"),
        "ILI": ("Критик", "Лис", "Стратег, рано бачить розвиток, обходить небезпеки", "Замикається в собі, сарказм, недовірливий"),
        "LIE": ("Підприємець", "Орел", "Бачить головне, енергійний, пробивний", "Нетерплячий, владний"),
        "ESI": ("Охоронець", "Собака", "Вірність, лояльність, ясні цінності", "Суворий, жорсткий у судженнях"),
        "LSE": ("Управитель", "Олень", "Працьовитий, організований, дисциплінований", "Жорсткий, перевантажений роботою"),
        "EII": ("Гуманіст", "Мавпа", "Чуйний, моральний, оберігає", "Наївний, уникає конфліктів"),
        "IEE": ("Порадник", "Мураха", "Допитливий, грайливий, товариський", "Непостійний, без зобов'язань"),
        "SLI": ("Майстер", "Ведмідь", "Сильний, надійний, ґрунтовний", "Мовчазний, різкий"),
    },
}

TEXTE["en"] = {
    "ui": {
        "begruessung": (
            "Hello! This is the Sozionik test.\n\n"
            "{anzahl} questions, five answers each. Takes about five minutes.\n"
            "Every run draws different questions from a pool of {pool}.\n\n"
            "At the end you get your type with animal, quadra, strengths and weaknesses, "
            "plus dual and conflict.\n\n"
            "After that: /typen shows all 16 types, /dual compares you with another type.\n\n"
            "I only remember your type so /dual knows it. No answers, no names. "
            "/vergessen deletes it."
        ),
        "hilfe": (
            "/start – start the test\n"
            "/erneut – start over\n"
            "/abbrechen – stop\n"
            "/typen – all 16 types with animals\n"
            "/dual – relationship with another type\n"
            "/sprache – change language\n"
            "/vergessen – delete the saved type\n"
            "/stats – numbers (owner only)\n"
            "/hilfe – this overview"
        ),
        "frage_kopf": "Question {nummer} of {anzahl}",
        "fertig": "Done! All {anzahl} questions answered.",
        "erneut": "Alright, starting over.",
        "abgebrochen": "Stopped. To continue: /start",
        "bitte_start": "Please start with /start.",
        "schon_beantwortet": "This question is already answered.",
        "typen_titel": "The 16 types",
        "typen_hinweis": "Tap one to see more.",
        "dual_eigener": "Which is your type?",
        "dual_partner": "And which type is the other person?",
        "dual_dein_typ": "Your type: {code}. And the other person?",
        "dual_unbekannt": "I don't know that type. Available: {liste}",
        "karte_knopf": "Card to share",
        "karte_caption": "To share, just forward this message.",
        "karte_bauen": "Building the card …",
        "zurueck": "◀ All types",
        "karte_kurz": "Card",
        "sprache_frage": "Which language?",
        "sprache_gesetzt": "Language: {sprache}",
        "stats_verboten": (
            "Those numbers belong to the bot's owner. Your own type comes with /start."
        ),
        "stats_nicht_eingerichtet": (
            "Statistics are not set up yet. Render is missing "
            "UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN."
        ),
        "stats_fehler": "The statistics are not answering right now. Try again later.",
        "stats_titel": "Sozionik bot: numbers",
        "stats_gesamt": "Tests in total: {anzahl}",
        "stats_woche": "This week (week {kw}): {anzahl}",
        "stats_typen": "Types",
        "stats_leer": "No completed tests yet.",
        "stats_hinweis": (
            "Counting only: type and calendar week. No names, no answers, no user IDs."
        ),
        "dein_typ": "Your socionics type: {code} – {rolle}",
        "dein_tier": "Your animal: {tier}",
        "quadra": "Quadra: {quadra}",
        "staerken": "Strengths",
        "schwaechen": "Weaknesses",
        "dual": "Dual: {code} – {rolle} ({tier})",
        "konflikt": "Conflict: {code} – {rolle} ({tier})",
        "achsen": "Your axes",
        "grundlage": "Based on {anzahl} of {pool} questions.",
        "nochmal": "Again? /erneut",
        "typ_kopf": "{code} – {rolle}",
        "typ_zeile": "{emoji} {tier} · quadra {quadra}",
        "dual_kopf": "Your type: {code} – {rolle} ({tier})",
        "partner_kopf": "Their type: {code} – {rolle} ({tier})",
        "was_zusammengeht": "What works",
        "was_reibt": "What rubs",
        "zum_reden": "To talk about",
        "gespraechsanregung": "This is a prompt for a conversation, not a verdict on you two.",
        "kein_dual": (
            "Neither dual nor conflict. That is not bad: most pairs are neither."
        ),
        "quadra_gleich_kopf": "Same quadra: {quadra}",
        "quadra_anders_kopf": "Different quadras: {eigene} and {fremde}",
        "quadra_anders_text": (
            "What matters to one quadra counts for little in the other. That difference "
            "usually runs deeper than the four letters."
        ),
        "quadra_gleich_satz": (
            "You share your quadra's values, which carries more in daily life than single preferences."
        ),
        "quadra_anders_satz": (
            "Your quadras do not match. You notice it less in an argument than in what "
            "each of you needs in everyday life."
        ),
        "relation_dual": "Dual",
        "relation_konflikt": "Conflict",
        "relation_gleich": "Same type",
        "staerke_ausgeglichen": "balanced",
        "staerke_knapp": "slight",
        "staerke_klar": "clear",
        "staerke_deutlich": "strong",
        "karte_staerken": "STRENGTHS",
        "karte_disclaimer_1": "For entertainment and",
        "karte_disclaimer_2": "self-reflection only. Not a diagnosis.",
    },
    "relation": {
        "dual": "The type that complements you best. It feels easy with them.",
        "konflikt": "The type you clash with most. Costs energy.",
        "gleich": (
            "The same type. You understand each other without words, but the friction "
            "that moves you forward is missing."
        ),
    },
    "gemeinsam": {
        "EI_E": "You both reach out to people easily and talk a lot.",
        "EI_I": "You both need quiet, and you give each other room.",
        "NS_N": "You both think in images and possibilities, and get talking quickly.",
        "NS_S": "You both stay with the concrete, which makes agreements easy.",
        "TF_T": "You both stick to the matter, and neither reads it as coldness.",
        "TF_F": "You both notice the mood, nobody has to explain themselves.",
        "JP_J": "You both like clarity, dates are in the calendar.",
        "JP_P": "You both let things run, neither puts pressure on the other.",
    },
    "unterschiedlich": {
        "EI": (
            "One draws energy from people, the other needs quiet afterwards. Agree who "
            "gets quiet when, or one takes it personally."
        ),
        "NS": (
            "One speaks in possibilities, the other in facts. Both are needed, but you "
            "can talk past each other."
        ),
        "TF": (
            "One decides by logic, the other by feeling. Neither is wrong, they just "
            "speak different languages."
        ),
        "JP": (
            "One wants the plan, the other freedom. Without agreement one feels pushed, "
            "the other abandoned."
        ),
    },
    "fragen_dual": {
        "EI": "When do you need people, when do you need quiet? Tell each other one situation.",
        "NS": "What was the last plan that only existed in your head?",
        "TF": "Tell about a decision where logic and feeling pulled apart.",
        "JP": "What does your Sunday look like when nothing is planned?",
        "gleich": "When did you notice that you react the same way?",
    },
    "disclaimer": "For entertainment and self-reflection only. Not a diagnosis.",
    "quadra": {
        "Alpha": (
            "Curiosity, openness, joy in exploring. People here like to discuss and let "
            "everyone go their own way."
        ),
        "Beta": (
            "Strength, discipline, clear leadership. The aim is to reach goals and belong together."
        ),
        "Gamma": (
            "Pragmatism, independence, results count. Thinking in long lines."
        ),
        "Delta": (
            "Personal growth, quality of life, closeness to nature. Improving what is "
            "already good."
        ),
    },
    "typen": {
        "ILE": ("Explorer", "Otter", "Creative, inventive, flexible", "Restless, easily distracted"),
        "SEI": ("Mediator", "Panda", "Calm, harmony, sensuality", "Lazy, passive"),
        "ESE": ("Enthusiast", "Swan", "Warm, open, beautiful, makes others happy", "Mood swings, superficial"),
        "LII": ("Analyst", "Owl", "Logical, spots patterns, builds systems", "Cold, loses itself in theories"),
        "EIE": ("Mentor", "Rooster", "Motivating, charismatic, gets things moving", "Dramatic, exaggerates"),
        "LSI": ("Inspector", "Bison", "Disciplined, reliable, protects order", "Rigid, inflexible"),
        "SLE": ("Marshal", "Wild Boar", "Bold, direct, strong", "Ruthless, aggressive"),
        "IEI": ("Lyricist", "Butterfly", "Sensitive, imaginative, gentle", "Moody, out of touch"),
        "SEE": ("Politician", "Tiger", "Charismatic, strong, bold", "Power-hungry, manipulative"),
        "ILI": ("Critic", "Fox", "Strategic, sees developments early, avoids danger", "Withdrawn, sarcastic, distrustful"),
        "LIE": ("Entrepreneur", "Eagle", "Visionary, energetic, assertive", "Impatient, domineering"),
        "ESI": ("Guardian", "Dog", "Loyal, faithful, clear values", "Strict, rigid in judgment"),
        "LSE": ("Administrator", "Deer", "Hard-working, organised, disciplined", "Rigid, overworked"),
        "EII": ("Humanist", "Monkey", "Empathetic, moral, protective", "Naive, avoids conflict"),
        "IEE": ("Adviser", "Ant", "Curious, playful, sociable", "Erratic, non-committal"),
        "SLI": ("Master", "Bear", "Strong, reliable, grounded", "Taciturn, blunt"),
    },
}

TEXTE["ru"]["fragen"] = [
    "Я хорошо чувствую себя в больших компаниях и охотно говорю со многими людьми.",
    "Я предпочитаю сначала разобраться в мыслях наедине.",
    "Общение с людьми даёт мне энергию.",
    "Мне регулярно нужно уединение, чтобы восстановить силы.",
    "Спонтанные встречи нравятся мне больше, чем твёрдые планы дома.",
    "Долгие встречи с людьми меня истощают.",
    "Мне нравится знакомиться с новыми людьми.",
    "Я предпочитаю глубокие разговоры с немногими, а не поверхностный обмен.",
    "В группе я обычно говорю первым.",
    "Я думаю вслух, когда разговариваю с другими.",
    "Мне легче всего учиться в разговоре с другими.",
    "День с множеством людей делает меня живым.",
    "Звонки незнакомым я откладываю.",
    "После долгого дня с людьми мне нужна тишина.",
    "На встречах я держусь в стороне.",
    "Мне нужны дни полностью для себя, иначе я становлюсь беспокойным.",
    "Я часто думаю о будущих возможностях.",
    "Меня интересуют большие идеи и абстрактные темы.",
    "Я сильно внимателен к деталям и конкретным фактам.",
    "Рутины и практические порядки для меня важны.",
    "Я легко теряюсь в мыслях о том, что могло бы быть.",
    "Я предпочитаю практическую работу с осязаемым результатом.",
    "Мне нравится анализировать долгосрочные последствия.",
    "Я больше доверяю прямому восприятию, чем интуиции.",
    "Я часто вижу символический смысл в повседневном.",
    "Лучше всего я понимаю вещи через практический опыт.",
    "Мне нравится представлять, как всё будет через десять лет.",
    "Я люблю книги и фильмы, которые заставляют думать.",
    "Мне нравится объяснять через образы и сравнения.",
    "Я сразу замечаю, если в комнате что-то не на месте.",
    "Мне приятнее работать с вещами, которые можно потрогать.",
    "Я держусь того, что уже проверено.",
    "Решения я принимаю скорее логично, чем эмоционально.",
    "Справедливость для меня важнее гармонии.",
    "Конфликты я сначала разбираю разумом.",
    "Я открыто говорю о своих чувствах.",
    "Меня считают скорее рациональным и сдержанным.",
    "Гармония в отношениях для меня очень важна.",
    "Я думаю, что чувства так же важны, как логика.",
    "Мне не трудно говорить неудобную правду.",
    "Я ставлю ясные цели и иду к ним разумно.",
    "Я часто решаю по внутреннему чутью.",
    "Утверждение я предпочитаю проверить, а не просто поверить.",
    "В споре важен лучший аргумент, а не то, кто его сказал.",
    "Я вижу по человеку, как ему.",
    "Я скорее смотрю на то, что хорошо для группы, чем на правило.",
    "Ссора долго сидит во мне, даже если была по делу.",
    "Я часто утешаю других, прежде чем искать решение.",
    "Мне нравится планировать свой день заранее.",
    "Я меняю планы на ходу, если так лучше.",
    "Мне хорошо, когда вокруг всё упорядочено.",
    "Мне нравятся гибкость и свобода в повседневности.",
    "Мне нравится назначать встречи заранее, чтобы не было сюрпризов.",
    "Мне хорошо, когда можно импровизировать.",
    "Я иду к долгим целям по плану.",
    "Слишком много планов меня сковывает.",
    "Мне нравится делать вещи основательно и до конца.",
    "Под давлением времени я часто работаю творчески.",
    "Я записываю, что хочу сделать на этой неделе.",
    "Я предпочитаю делать сразу, а не потом.",
    "Мне становится легче, когда решение принято.",
    "Мне нравится решать в последний момент.",
    "Я начинаю несколько дел и потом смотрю, что выйдет.",
    "Твёрдые планы на выходные мне не по душе.",
]

TEXTE["uk"]["fragen"] = [
    "Я добре почуваюся у великих компаніях і охоче говорю з багатьма людьми.",
    "Я волію спершу розібратися в думках наодинці.",
    "Спілкування з людьми дає мені енергію.",
    "Мені регулярно потрібен відхід у себе, щоб відновити сили.",
    "Спонтанні зустрічі подобаються мені більше, ніж тверді плани вдома.",
    "Довгі зустрічі з людьми мене виснажують.",
    "Мені подобається знайомитися з новими людьми.",
    "Я волію глибокі розмови з небагатьма, а не поверхове спілкування.",
    "У групі я зазвичай говорю першим.",
    "Я думаю вголос, коли розмовляю з іншими.",
    "Найлегше мені вчитися в розмові з іншими.",
    "День із багатьма людьми робить мене живим.",
    "Дзвінки незнайомим я відкладаю.",
    "Після довгого дня з людьми мені потрібна тиша.",
    "На зустрічах я тримаюся осторонь.",
    "Мені потрібні дні цілком для себе, інакше я стаю неспокійним.",
    "Я часто думаю про майбутні можливості.",
    "Мене цікавлять великі ідеї та абстрактні теми.",
    "Я дуже уважний до деталей і конкретних фактів.",
    "Рутини й практичні порядки для мене важливі.",
    "Я легко гублюся в думках про те, що могло б бути.",
    "Я волію практичну роботу з відчутним результатом.",
    "Мені подобається аналізувати довгострокові наслідки.",
    "Я більше довіряю прямому сприйняттю, ніж інтуїції.",
    "Я часто бачу символічний сенс у повсякденному.",
    "Найкраще я розумію речі через практичний досвід.",
    "Мені подобається уявляти, як усе буде за десять років.",
    "Я люблю книжки й фільми, які змушують думати.",
    "Мені подобається пояснювати через образи й порівняння.",
    "Я одразу помічаю, якщо в кімнаті щось не на місці.",
    "Мені приємніше працювати з речами, які можна торкнутися.",
    "Я тримаюся того, що вже перевірене.",
    "Рішення я ухвалюю радше логічно, ніж емоційно.",
    "Справедливість для мене важливіша за гармонію.",
    "Конфлікти я спершу розбираю розумом.",
    "Я відкрито говорю про свої почуття.",
    "Мене вважають радше раціональним і стриманим.",
    "Гармонія у стосунках для мене дуже важлива.",
    "Я думаю, що почуття так само важливі, як логіка.",
    "Мені не важко сказати незручну правду.",
    "Я ставлю ясні цілі й іду до них розумно.",
    "Я часто вирішую за внутрішнім чуттям.",
    "Твердження я волію перевірити, а не просто повірити.",
    "У суперечці важить кращий аргумент, а не те, хто його сказав.",
    "Я бачу по людині, як їй.",
    "Я радше дивлюся на те, що добре для групи, ніж на правило.",
    "Сварка довго сидить у мені, навіть якщо була по суті.",
    "Я часто втішаю інших, перш ніж шукати рішення.",
    "Мені подобається планувати свій день заздалегідь.",
    "Я змінюю плани на ходу, якщо так краще.",
    "Мені добре, коли довкола все впорядковано.",
    "Мені подобаються гнучкість і свобода в повсякденні.",
    "Мені подобається призначати зустрічі заздалегідь, щоб не було сюрпризів.",
    "Мені добре, коли можна імпровізувати.",
    "Я йду до довгих цілей за планом.",
    "Забагато планів мене сковує.",
    "Мені подобається робити речі ґрунтовно й до кінця.",
    "Під тиском часу я часто працюю творчо.",
    "Я записую, що хочу зробити цього тижня.",
    "Я волію робити одразу, а не потім.",
    "Мені стає легше, коли рішення ухвалене.",
    "Мені подобається вирішувати в останній момент.",
    "Я починаю кілька справ і потім дивлюся, що вийде.",
    "Тверді плани на вихідні мені не до душі.",
]

TEXTE["en"]["fragen"] = [
    "I feel at ease in big groups and like talking to many people.",
    "I prefer to sort out my thoughts on my own first.",
    "Being with people gives me energy.",
    "I need regular time alone to get my energy back.",
    "I like spontaneous meet-ups more than fixed plans at home.",
    "Long social events drain me.",
    "I enjoy meeting new people.",
    "I prefer deep talks with a few people over small talk with many.",
    "In a group I am usually the first to speak.",
    "I think out loud when I talk with others.",
    "I learn best in conversation with others.",
    "A day with many people makes me feel alive.",
    "I put off phone calls to strangers.",
    "After a long day with people I need silence.",
    "At gatherings I stay in the background.",
    "I need days entirely to myself, otherwise I get restless.",
    "I often think about future possibilities.",
    "Big ideas and abstract topics interest me.",
    "I pay close attention to details and concrete facts.",
    "Routines and practical procedures matter to me.",
    "I easily get lost in thoughts about what could be.",
    "I prefer practical work with tangible results.",
    "I like analysing long-term consequences.",
    "I trust direct perception more than intuition.",
    "I often see symbolic meaning in everyday things.",
    "I understand things best through practical experience.",
    "I like imagining how things will look in ten years.",
    "I like books and films that make me think.",
    "I like explaining things with images and comparisons.",
    "I notice at once when something in a room is out of place.",
    "I prefer working with things I can touch.",
    "I stick to what has proven itself.",
    "I decide more by logic than by feeling.",
    "Fairness matters more to me than harmony.",
    "I analyse conflicts rationally first.",
    "I show my feelings openly.",
    "People see me as rational and reserved.",
    "Harmony in relationships matters a lot to me.",
    "I believe feelings count as much as logic.",
    "I have no trouble saying uncomfortable truths.",
    "I set clear goals and pursue them rationally.",
    "I often decide by gut feeling.",
    "I prefer to check a claim rather than just believe it.",
    "In a discussion the better argument counts, not who says it.",
    "I can see from someone's face how they are doing.",
    "I go by what is good for the group rather than by the rule.",
    "An argument stays with me for a long time, even a fair one.",
    "I often comfort others before looking for a solution.",
    "I like planning my day in advance.",
    "I change my plans spontaneously when that seems better.",
    "I feel good when my surroundings are structured.",
    "I like flexibility and freedom in everyday life.",
    "I like setting appointments ahead to avoid surprises.",
    "I feel comfortable improvising.",
    "I pursue long-term goals in a structured way.",
    "Too many plans box me in.",
    "I like doing things thoroughly and completely.",
    "Under time pressure I often work more creatively.",
    "I write down what I want to get done this week.",
    "I prefer doing things right away rather than later.",
    "I feel better once a decision is made.",
    "I like deciding at the last moment.",
    "I start several things and then see what comes of them.",
    "I don't like fixed plans for the weekend.",
]


# ---------------------------------------------------------------------------
# Zugriff auf die Texte
# ---------------------------------------------------------------------------

def sprache_name(sprache):
    return SPRACHEN.get(sprache, SPRACHEN["de"])


def ui(sprach_code, schluessel, **felder):
    """Ein Text aus dem Baustein-Kasten, Platzhalter werden gefuellt.

    Der erste Parameter heisst absichtlich sprach_code, damit ein Platzhalter
    namens {sprache} (der Sprachname) nicht mit ihm kollidiert.
    """
    texte = TEXTE.get(sprach_code) or TEXTE["de"]
    vorlage = texte["ui"][schluessel]
    return vorlage.format(**felder) if felder else vorlage


def antworten(sprache):
    return ANTWORTEN.get(sprache) or ANTWORTEN["de"]


def frage(sprache, index):
    """Fragetext Nummer `index` (0-basiert) in der gewaehlten Sprache."""
    if sprache == "de":
        return sozionik.QUESTIONS[index][0]
    return TEXTE[sprache]["fragen"][index]


def typ(sprache, code):
    """Rolle, Tier, Staerken, Schwaechen eines Typs in der gewaehlten Sprache."""
    if sprache == "de":
        eintrag = sozionik.TYPES[code]
        return {
            "rolle": eintrag["rolle"],
            "tier": eintrag["tier"],
            "staerken": eintrag["staerken"],
            "schwaechen": eintrag["schwaechen"],
        }
    rolle, tier, staerken, schwaechen = TEXTE[sprache]["typen"][code]
    return {"rolle": rolle, "tier": tier, "staerken": staerken, "schwaechen": schwaechen}


def quadra(sprache, name):
    if sprache == "de":
        return sozionik.QUADRA[name]
    return TEXTE[sprache]["quadra"][name]


def disclaimer(sprache):
    if sprache == "de":
        return sozionik.DISCLAIMER
    return TEXTE[sprache]["disclaimer"]


def _staerke_wort(sprache, mittel, erster, zweiter):
    """Aus dem Mittelwert einer Achse ein Wort machen, z.B. 'I deutlich'."""
    if abs(mittel) < 0.05:
        return ui(sprache, "staerke_ausgeglichen")
    seite = erster if mittel > 0 else zweiter
    if abs(mittel) <= 0.5:
        wort = ui(sprache, "staerke_knapp")
    elif abs(mittel) < 1.2:
        wort = ui(sprache, "staerke_klar")
    else:
        wort = ui(sprache, "staerke_deutlich")
    return "%s %s" % (seite, wort)


# ---------------------------------------------------------------------------
# Nachrichten bauen
# ---------------------------------------------------------------------------

def _staerke_wort(sprach_code, mittel, erster, zweiter):
    """Aus dem Mittelwert einer Achse ein Wort machen, z.B. 'I deutlich'."""
    if abs(mittel) < 0.05:
        return ui(sprach_code, "staerke_ausgeglichen")
    seite = erster if mittel > 0 else zweiter
    if abs(mittel) <= 0.5:
        wort = ui(sprach_code, "staerke_knapp")
    elif abs(mittel) < 1.2:
        wort = ui(sprach_code, "staerke_klar")
    else:
        wort = ui(sprach_code, "staerke_deutlich")
    return "%s %s" % (seite, wort)


def balken(mittel, breite=10):
    """Schieberegler fuer eine Achse: links der erste Buchstabe, rechts der zweite.

    Der Mittelwert liegt zwischen -2 und +2. -2 heisst ganz rechts, +2 ganz links.
    """
    stelle = int(round((2 - mittel) / 4 * (breite - 1)))
    stelle = max(0, min(breite - 1, stelle))
    return "".join("\u2593" if i == stelle else "\u2591" for i in range(breite))


def build_result_text(code, detail, anzahl=None, sprache="de"):
    """Ergebnis-Nachricht als HTML, in jeder Sprache gleich aufgebaut."""
    rohdaten = sozionik.TYPES[code]
    eigener = typ(sprache, code)
    dual = typ(sprache, rohdaten["dual"])
    konflikt = typ(sprache, rohdaten["konflikt"])
    relation = TEXTE[sprache]["relation"]

    zeilen = [
        "<b>%s</b>" % ui(sprache, "dein_typ", code=code, rolle=eigener["rolle"]),
        "%s %s" % (rohdaten["emoji"], ui(sprache, "dein_tier", tier=eigener["tier"])),
        "",
        "<b>%s</b>" % ui(sprache, "quadra", quadra=rohdaten["quadra"]),
        quadra(sprache, rohdaten["quadra"]),
        "",
        "<b>%s</b>" % ui(sprache, "staerken"),
        eigener["staerken"],
        "",
        "<b>%s</b>" % ui(sprache, "schwaechen"),
        eigener["schwaechen"],
        "",
        "<b>%s</b>" % ui(sprache, "dual", code=rohdaten["dual"],
                         rolle=dual["rolle"], tier=dual["tier"]),
        relation["dual"],
        "",
        "<b>%s</b>" % ui(sprache, "konflikt", code=rohdaten["konflikt"],
                         rolle=konflikt["rolle"], tier=konflikt["tier"]),
        relation["konflikt"],
        "",
    ]

    zeilen += promi_block(sprache, code) + [""]

    zeilen.append("<b>%s</b>" % ui(sprache, "achsen"))
    for achse, erster, zweiter in sozionik.AXES:
        mittel = detail[achse]["mittel"]
        zeilen.append("%s/%s  %s  %s" % (
            erster, zweiter, balken(mittel),
            _staerke_wort(sprache, mittel, erster, zweiter),
        ))

    zeilen.append(ui(sprache, "nachbarn",
                     liste=", ".join(sozionik.nachbarn(code))))

    if anzahl:
        zeilen += ["", ui(sprache, "grundlage", anzahl=anzahl,
                          pool=sozionik.question_count())]

    zeilen += ["", "<i>%s</i>" % disclaimer(sprache), "", ui(sprache, "nochmal")]
    return "\n".join(zeilen)


def build_dual_text(a, b, sprache="de"):
    """Beziehungsauswertung in Saetzen."""
    info = sozionik.beziehung(a, b)
    texte = TEXTE[sprache]
    eigener = typ(sprache, a)
    fremder = typ(sprache, b)
    quadra_a = sozionik.TYPES[a]["quadra"]
    quadra_b = sozionik.TYPES[b]["quadra"]

    zeilen = [
        "<b>%s</b>" % ui(sprache, "dual_kopf", code=a, rolle=eigener["rolle"],
                         tier=eigener["tier"]),
        "<b>%s</b>" % ui(sprache, "partner_kopf", code=b, rolle=fremder["rolle"],
                         tier=fremder["tier"]),
        "",
    ]

    if info["dual"]:
        zeilen += ["<b>%s</b>" % ui(sprache, "relation_dual"),
                   texte["relation"]["dual"], ""]
    elif info["konflikt"]:
        zeilen += ["<b>%s</b>" % ui(sprache, "relation_konflikt"),
                   texte["relation"]["konflikt"], ""]
    elif info["gleich"]:
        zeilen += ["<b>%s</b>" % ui(sprache, "relation_gleich"),
                   texte["relation"]["gleich"], ""]
    else:
        zeilen += [ui(sprache, "kein_dual"), ""]

    if info["quadra_gleich"]:
        zeilen += ["<b>%s</b>" % ui(sprache, "quadra_gleich_kopf", quadra=quadra_a),
                   quadra(sprache, quadra_a), ""]
    else:
        zeilen += ["<b>%s</b>" % ui(sprache, "quadra_anders_kopf",
                                    eigene=quadra_a, fremde=quadra_b),
                   ui(sprache, "quadra_anders_text"), ""]

    namen = [eintrag[0] for eintrag in sozionik.AXES]
    buchstaben_a = sozionik.achsen(a)
    harmonien = [
        texte["gemeinsam"]["%s_%s" % (achse, buchstaben_a[namen.index(achse)])]
        for achse in info["gemeinsam"]
    ]
    if info["quadra_gleich"]:
        harmonien.append(ui(sprache, "quadra_gleich_satz"))

    reibungen = [texte["unterschiedlich"][achse] for achse in info["verschieden"]]
    if not info["quadra_gleich"]:
        reibungen.append(ui(sprache, "quadra_anders_satz"))

    if harmonien:
        zeilen.append("<b>%s</b>" % ui(sprache, "was_zusammengeht"))
        zeilen += ["\u2022 " + text for text in harmonien]
        zeilen.append("")
    if reibungen:
        zeilen.append("<b>%s</b>" % ui(sprache, "was_reibt"))
        zeilen += ["\u2022 " + text for text in reibungen]
        zeilen.append("")

    fragen = [texte["fragen_dual"][achse] for achse in info["verschieden"]][:2]
    if not fragen:
        fragen = [texte["fragen_dual"]["gleich"]]
    zeilen.append("<b>%s</b>" % ui(sprache, "zum_reden"))
    zeilen += ["\u2022 " + text for text in fragen]
    zeilen += ["", ui(sprache, "gespraechsanregung"), "",
               "<i>%s</i>" % disclaimer(sprache)]
    return "\n".join(zeilen)


def build_type_text(code, sprache="de"):
    """Kurzportraet eines Typs fuer /typen."""
    rohdaten = sozionik.TYPES[code]
    eigener = typ(sprache, code)
    dual = typ(sprache, rohdaten["dual"])
    konflikt = typ(sprache, rohdaten["konflikt"])
    return "\n".join([
        "<b>%s</b>" % ui(sprache, "typ_kopf", code=code, rolle=eigener["rolle"]),
        ui(sprache, "typ_zeile", emoji=rohdaten["emoji"], tier=eigener["tier"],
           quadra=rohdaten["quadra"]),
        "",
        "<b>%s</b>" % ui(sprache, "staerken"),
        eigener["staerken"],
        "",
        "<b>%s</b>" % ui(sprache, "schwaechen"),
        eigener["schwaechen"],
        "",
        "<b>%s</b>" % ui(sprache, "dual", code=rohdaten["dual"], rolle=dual["rolle"],
                         tier=dual["tier"]),
        "<b>%s</b>" % ui(sprache, "konflikt", code=rohdaten["konflikt"],
                         rolle=konflikt["rolle"], tier=konflikt["tier"]),
        "",
        "<b>%s</b>" % ui(sprache, "promis_titel"),
        ", ".join(name for name, _ in (TEXTE[sprache]["promis"].get(code) or [])),
        "",
        "<i>%s</i>" % disclaimer(sprache),
    ])


def typen_uebersicht(sprache="de"):
    """Alle 16 Typen, nach Quadra gruppiert."""
    zeilen = ["<b>%s</b>" % ui(sprache, "typen_titel"),
              ui(sprache, "typen_hinweis"), ""]
    for quadra_name in ("Alpha", "Beta", "Gamma", "Delta"):
        zeilen.append("<b>%s</b>" % ui(sprache, "quadra_kopf", quadra=quadra_name))
        for code in sozionik.TYPES:
            if sozionik.TYPES[code]["quadra"] != quadra_name:
                continue
            rohdaten = sozionik.TYPES[code]
            eigener = typ(sprache, code)
            zeilen.append("%s %s \u00b7 %s \u2013 %s" % (
                rohdaten["emoji"], code, eigener["rolle"], eigener["tier"]))
        zeilen.append("")
    return "\n".join(zeilen).rstrip()


def kurzinfo(code, sprache="de"):
    """Die Zeilen fuer die Teilen-Karte."""
    rohdaten = sozionik.TYPES[code]
    eigener = typ(sprache, code)
    return {
        "code": code,
        "rolle": eigener["rolle"],
        "tier": eigener["tier"],
        "quadra": rohdaten["quadra"],
        "dual": "%s %s" % (rohdaten["dual"], typ(sprache, rohdaten["dual"])["tier"]),
        "konflikt": "%s %s" % (rohdaten["konflikt"], typ(sprache, rohdaten["konflikt"])["tier"]),
        "staerken": eigener["staerken"],
    }


# ---------------------------------------------------------------------------
# Zweite Haelfte des Fragenpools (64 weitere Fragen je Sprache)
# ---------------------------------------------------------------------------

TEXTE["ru"]["fragen"] += [
    "На празднике я легко завожу разговор с незнакомыми.",
    "Когда я дома один, я сам ищу разговор.",
    "Мне приятнее работать в комнате, где есть другие.",
    "Когда я чему-то радуюсь, я сразу звоню кому-нибудь.",
    "Мне нравится, когда вокруг много знакомых.",
    "Я думаю лучше, когда с кем-то разговариваю.",
    "С новыми коллегами я знакомлюсь первым.",
    "После недели без людей я становлюсь беспокойным.",
    "Выходные в одиночестве восстанавливают меня лучше, чем вечеринка.",
    "На сообщения я предпочитаю отвечать позже и письменно.",
    "В полных помещениях я быстро теряю силы.",
    "Я долго думаю, прежде чем к кому-то обратиться.",
    "Мне лучше всего работается с закрытой дверью.",
    "Групповая работа забирает у меня больше, чем даёт.",
    "После телефонного разговора мне нужна пауза.",
    "Заговорить с незнакомым мне трудно.",
    "Я часто думаю, как всё могло бы идти иначе.",
    "В новой идее я сразу вижу несколько возможностей.",
    "Мне интереснее читать про теории, чем про инструкции.",
    "Я запоминаю закономерности лучше, чем отдельные числа.",
    "Мне нравится думать о том, чего ещё нет.",
    "В разговоре я люблю переходить к большим связям.",
    "Вопросы будущего интересуют меня больше сегодняшних новостей.",
    "В истории я рано чувствую, к чему всё идёт.",
    "Я точно запоминаю цены, даты и числа.",
    "Я лучше прочитаю инструкцию, чем буду угадывать.",
    "Мне нравится описывать вещи так, как они есть.",
    "Я полагаюсь на то, что вижу и трогаю.",
    "Я готовлю по рецепту, а не на глаз.",
    "Мне нужны примеры, а не только объяснения.",
    "Я сразу замечаю, если в счёте что-то не так.",
    "Мне нравится работать с ясными, проверяемыми данными.",
    "Лучше неприятная правда, чем приятная неправда.",
    "Когда кто-то плачет, я сначала думаю, что делать.",
    "Идею я оцениваю по пользе, а не по тому, откуда она.",
    "В группе я беру на себя деловую роль.",
    "Я могу принять решение против настроения в комнате.",
    "Я называю ошибки прямо, чтобы их исправили.",
    "Меня убеждает аргумент, а не тон.",
    "Важнее, чтобы работало, чем чтобы всем понравилось.",
    "В человеке я сначала вижу, как ему, потом — что он говорит.",
    "Я не могу решать, когда всем неловко.",
    "Я лучше промолчу о критике, чтобы никого не задеть.",
    "Я решаю по тому, что кажется правильным для людей рядом.",
    "Обида держится во мне дольше, чем аргумент.",
    "Я меняю мнение, если вижу, что оно ранит.",
    "Я больше смотрю на тон, чем на содержание.",
    "Я сначала ищу разговор, потом решение.",
    "Утром я намечаю план на день.",
    "Не люблю, когда встречу переносят в последний момент.",
    "Я прибираюсь, прежде чем начать работать.",
    "Неприятное я делаю первым.",
    "Мне нравятся списки, где можно отмечать.",
    "Мне важно заранее знать, как пройдёт день.",
    "Мне неуютно, пока что-то остаётся незакрытым.",
    "Я лучше приду раньше, чем опоздаю.",
    "Я предпочитаю, чтобы день шёл сам.",
    "Я решаю быстро и потом меняю.",
    "У меня открыто несколько дел сразу, и мне это нравится.",
    "Я прибираюсь, только когда это начинает мешать.",
    "Мне нравится, когда планы ещё могут измениться.",
    "Я начинаю с того, что мне сейчас в радость.",
    "Мне не нужен список, я и так помню.",
    "Свободный день без дел — для меня лучший.",
]

TEXTE["uk"]["fragen"] += [
    "На святі я легко заводжу розмову з незнайомими.",
    "Коли я вдома сам, я сам шукаю розмову.",
    "Мені приємніше працювати в кімнаті, де є інші.",
    "Коли я чомусь радію, я одразу телефоную комусь.",
    "Мені подобається, коли довкола багато знайомих.",
    "Я думаю краще, коли з кимось розмовляю.",
    "З новими колегами я знайомлюся першим.",
    "Після тижня без людей я стаю неспокійним.",
    "Вихідні наодинці відновлюють мене краще, ніж вечірка.",
    "На повідомлення я волію відповідати пізніше і письмово.",
    "У повних приміщеннях я швидко втрачаю сили.",
    "Я довго думаю, перш ніж до когось звернутися.",
    "Найкраще мені працюється із зачиненими дверима.",
    "Групова робота забирає в мене більше, ніж дає.",
    "Після телефонної розмови мені потрібна пауза.",
    "Заговорити з незнайомим мені важко.",
    "Я часто думаю, як усе могло б іти інакше.",
    "У новій ідеї я одразу бачу кілька можливостей.",
    "Мені цікавіше читати про теорії, ніж про інструкції.",
    "Я запам'ятовую закономірності краще, ніж окремі числа.",
    "Мені подобається думати про те, чого ще немає.",
    "У розмові я люблю переходити до великих зв'язків.",
    "Питання майбутнього цікавлять мене більше за сьогоднішні новини.",
    "В історії я рано відчуваю, до чого все йде.",
    "Я точно запам'ятовую ціни, дати й числа.",
    "Я краще прочитаю інструкцію, ніж вгадуватиму.",
    "Мені подобається описувати речі так, як вони є.",
    "Я покладаюся на те, що бачу й торкаюся.",
    "Я готую за рецептом, а не на око.",
    "Мені потрібні приклади, а не лише пояснення.",
    "Я одразу помічаю, якщо в рахунку щось не так.",
    "Мені подобається працювати з ясними, перевірюваними даними.",
    "Краще неприємна правда, ніж приємна неправда.",
    "Коли хтось плаче, я спершу думаю, що робити.",
    "Ідею я оцінюю за користю, а не за тим, звідки вона.",
    "У групі я беру на себе ділову роль.",
    "Я можу ухвалити рішення проти настрою в кімнаті.",
    "Я називаю помилки прямо, щоб їх виправили.",
    "Мене переконує аргумент, а не тон.",
    "Важливіше, щоб працювало, ніж щоб усім сподобалось.",
    "У людині я спершу бачу, як їй, потім — що вона каже.",
    "Я не можу вирішувати, коли всім ніяково.",
    "Я краще промовчу про критику, щоб нікого не зачепити.",
    "Я вирішую за тим, що здається правильним для людей поруч.",
    "Образа тримається в мені довше, ніж аргумент.",
    "Я змінюю думку, якщо бачу, що вона ранить.",
    "Я більше дивлюся на тон, ніж на зміст.",
    "Я спершу шукаю розмову, потім рішення.",
    "Уранці я намічаю план на день.",
    "Не люблю, коли зустріч переносять в останній момент.",
    "Я прибираю, перш ніж почати працювати.",
    "Неприємне я роблю першим.",
    "Мені подобаються списки, де можна відмічати.",
    "Мені важливо заздалегідь знати, як мине день.",
    "Мені незатишно, поки щось лишається незакритим.",
    "Я краще прийду раніше, ніж запізнюся.",
    "Я волію, щоб день ішов сам.",
    "Я вирішую швидко і потім змінюю.",
    "У мене відкрито кілька справ одразу, і мені це подобається.",
    "Я прибираю, лише коли це вже заважає.",
    "Мені подобається, коли плани ще можуть змінитися.",
    "Я починаю з того, що мені зараз до вподоби.",
    "Мені не потрібен список, я й так пам'ятаю.",
    "Вільний день без справ — для мене найкращий.",
]

TEXTE["en"]["fragen"] += [
    "At a party I get into conversation with strangers easily.",
    "When I am home alone, I go looking for a conversation.",
    "I prefer working in a room where other people are.",
    "When something delights me, I call someone right away.",
    "I like having plenty of acquaintances around me.",
    "I think better when I am talking with someone.",
    "With new colleagues I make the first move.",
    "After a week without people I get restless.",
    "A weekend alone restores me more than a party.",
    "I prefer to answer messages later and in writing.",
    "In crowded rooms I lose my strength quickly.",
    "I think for a long time before I approach someone.",
    "I work best with the door closed.",
    "Group work takes more from me than it gives.",
    "After a phone call I need a break first.",
    "Starting a conversation with a stranger costs me effort.",
    "I often wonder how things could run differently.",
    "In a new idea I see several possibilities at once.",
    "I would rather read about theories than about instructions.",
    "I remember patterns better than individual numbers.",
    "I like thinking about things that do not exist yet.",
    "In conversation I like jumping to the big connections.",
    "Questions about the future interest me more than today's news.",
    "In a story I sense early where it is heading.",
    "I remember prices, dates and numbers precisely.",
    "I would rather read the instructions than guess.",
    "I like describing things exactly as they are.",
    "I rely on what I see and touch.",
    "I cook from a recipe rather than by feel.",
    "I need examples, not just explanations.",
    "I notice at once when a bill is wrong.",
    "I like working with clear, checkable facts.",
    "Better an unpleasant truth than a friendly untruth.",
    "When someone cries, I first think about what to do.",
    "I judge an idea by its use, not by where it comes from.",
    "In a group I take the factual role.",
    "I can decide against the mood in the room.",
    "I name mistakes directly so they get fixed.",
    "An argument convinces me, not the tone.",
    "It matters more that it works than that everyone likes it.",
    "In a person I notice first how they feel, then what they say.",
    "I cannot decide when everyone feels uncomfortable.",
    "I would rather say nothing critical than hurt someone.",
    "I decide by what feels right for the people around me.",
    "A hurt stays with me longer than an argument.",
    "I change my opinion when I notice it hurts.",
    "I pay more attention to the tone than the content.",
    "I look for the conversation first, then the solution.",
    "In the morning I make a plan for the day.",
    "I dislike it when a date gets moved at short notice.",
    "I tidy up before I start working.",
    "I do unpleasant things first.",
    "I like lists I can tick off.",
    "I like knowing early how the day will run.",
    "I feel uneasy as long as something stays open.",
    "I would rather be early than late.",
    "I prefer to let the day come to me.",
    "I decide quickly and change it later.",
    "I have several things open at once and I like that.",
    "I tidy up only when it starts to bother me.",
    "I like it when plans can still change.",
    "I start with whatever is fun right now.",
    "I don't need a list, I remember it.",
    "A free day with nothing planned is the best kind.",
]

# Promi-Beispiele je Typ und Sprache
TEXTE["de"]["promis"] = {
        "ILE": [
        ("Albert Einstein", "dachte in Gedankenexperimenten, lange vor dem Beweis"),
        ("Leonardo da Vinci", "erfand und zeichnete, was es noch nicht gab"),
        ("Steve Wozniak", "tüftelte lieber am nächsten Einfall als am nächsten Geschäft"),
        ],
        "SEI": [
        ("Audrey Hepburn", "wirkte mühelos, ohne Lärm, und blieb präsent"),
        ("Paul McCartney", "schreibt Melodien, die sich nach Zuhause anfühlen"),
        ("Björk", "baut sich eine eigene, ruhige Welt und lässt sie klingen"),
        ],
        "ESE": [
        ("Robin Williams", "sprühte, bis der ganze Raum warm war"),
        ("Meryl Streep", "trifft jeden Ton, weil sie Menschen liest"),
        ("Whitney Houston", "singt Gefühle, die andere nur benennen"),
        ],
        "LII": [
        ("Angela Merkel", "prüfte erst die Zahlen, dann die Stimmung"),
        ("Immanuel Kant", "baute ein System, in dem jedes Teil seinen Platz hat"),
        ("Marie Curie", "forschte ruhig und genau, gegen alle Widerstände"),
        ],
        "EIE": [
        ("Steve Jobs", "überzeugte von einer Zukunft, die es noch nicht gab"),
        ("Charlie Chaplin", "spielte Gefühle so groß, dass alle sie verstanden"),
        ("Salvador Dalí", "machte aus seinem Inneren ein Spektakel"),
        ],
        "LSI": [
        ("Margaret Thatcher", "sagte Nein und blieb dabei"),
        ("George Orwell", "schrieb gegen die Verwischung von Sprache und Macht"),
        ("Gordon Ramsay", "Ordnung in der Küche, kompromisslos"),
        ],
        "SLE": [
        ("Napoleon", "bewegte Armeen durch Willen und Tempo"),
        ("Madonna", "erfindet sich neu und nimmt den Raum"),
        ("Pink", "sagt direkt, was sie denkt, und dreht laut auf"),
        ],
        "IEI": [
        ("Kurt Cobain", "machte aus Melancholie Musik, die Millionen erreichte"),
        ("Sergei Jessenin", "schrieb Gedichte voller Bilder und Sehnsucht"),
        ("Søren Kierkegaard", "dachte über Angst nach, statt über Systeme"),
        ],
        "SEE": [
        ("Elvis Presley", "zog Menschen mit Präsenz, nicht mit Argumenten"),
        ("Jennifer Lawrence", "direkt, warm, ohne Kunstpause"),
        ("Adele", "singt von dem, was sie erlebt hat, ungeschminkt"),
        ],
        "ILI": [
        ("Charles Darwin", "sah über Jahrzehnte, was andere übersahen"),
        ("Franz Kafka", "beschrieb das Unheimliche leise und genau"),
        ("Niels Bohr", "dachte in Widersprüchen, bis sie zusammenpassten"),
        ],
        "LIE": [
        ("Richard Branson", "probiert aus, was andere für zu riskant halten"),
        ("Bill Gates", "erkannte früh, wohin die Reise geht, und handelte"),
        ("Denzel Washington", "führt ruhig und klar, ohne zu dozieren"),
        ],
        "ESI": [
        ("Maria Scharapowa", "Disziplin und ein klarer eigener Kompass"),
        ("Theodore Dreiser", "schrieb über Menschen mit festen Werten"),
        ("Maya Plissezkaja", "eine Haltung, die man im ganzen Saal sieht"),
        ],
        "LSE": [
        ("Arnold Schwarzenegger", "Ziel gesetzt, abgearbeitet, nächstes Ziel"),
        ("Hugh Jackman", "verlässlich, fleißig, immer vorbereitet"),
        ("Katharine Hepburn", "klar, diszipliniert, ohne Umwege"),
        ],
        "EII": [
        ("Morgan Freeman", "ruhig, zugewandt, ohne Effekt"),
        ("Cate Blanchett", "spielt Menschen, die für andere einstehen"),
        ("Virginia Woolf", "schreibt, was zwischen Menschen passiert"),
        ],
        "IEE": [
        ("Ellen DeGeneres", "bringt Leute zusammen und hält es leicht"),
        ("Keanu Reeves", "freundlich, neugierig, ohne Pose"),
        ("Drew Barrymore", "offen für alles Neue, mit warmem Blick"),
        ],
        "SLI": [
        ("Chuck Norris", "handelt, statt zu reden, und bleibt ruhig"),
        ("Hugh Grant", "trockener Humor, wenig Aufhebens"),
        ("David Letterman", "beobachtet genau und sagt es trocken"),
        ],
}

TEXTE["ru"]["promis"] = {
        "ILE": [
        ("Альберт Эйнштейн", "думал мысленными экспериментами задолго до доказательств"),
        ("Леонардо да Винчи", "изобретал и рисовал то, чего ещё не было"),
        ("Стив Возняк", "любил возиться с идеей больше, чем с бизнесом"),
        ],
        "SEI": [
        ("Одри Хепбёрн", "действовала без шума и оставалась заметной"),
        ("Пол Маккартни", "пишет мелодии, которые звучат как дом"),
        ("Бьорк", "строит свой тихий мир и даёт ему звучать"),
        ],
        "ESE": [
        ("Робин Уильямс", "искрил, пока не согревалась вся комната"),
        ("Мерил Стрип", "попадает в любой тон, потому что читает людей"),
        ("Уитни Хьюстон", "поёт чувства, которые другие только называют"),
        ],
        "LII": [
        ("Ангела Меркель", "сначала проверяла цифры, потом настроение"),
        ("Иммануил Кант", "построил систему, где у каждой части своё место"),
        ("Мария Кюри", "работала тихо и точно, против всех препятствий"),
        ],
        "EIE": [
        ("Стив Джобс", "убеждал людей в будущем, которого ещё не было"),
        ("Чарли Чаплин", "играл чувства так крупно, что понимали все"),
        ("Сальвадор Дали", "превращал внутреннее в спектакль"),
        ],
        "LSI": [
        ("Маргарет Тэтчер", "говорила «нет» и не отступала"),
        ("Джордж Оруэлл", "писал против размывания языка и власти"),
        ("Гордон Рамзи", "порядок на кухне, без компромиссов"),
        ],
        "SLE": [
        ("Наполеон", "двигал армии волей и темпом"),
        ("Мадонна", "заново придумывает себя и занимает пространство"),
        ("Пинк", "говорит прямо, что думает, и включает громко"),
        ],
        "IEI": [
        ("Курт Кобейн", "делал из тоски музыку, которая дошла до миллионов"),
        ("Сергей Есенин", "писал стихи из образов и тоски"),
        ("Сёрен Кьеркегор", "думал о страхе, а не о системах"),
        ],
        "SEE": [
        ("Элвис Пресли", "притягивал присутствием, а не доводами"),
        ("Дженнифер Лоуренс", "прямо, тепло, без паузы"),
        ("Адель", "поёт о пережитом, без грима"),
        ],
        "ILI": [
        ("Чарльз Дарвин", "видел на десятилетия вперёд то, что другие пропускали"),
        ("Франц Кафка", "описывал жуткое тихо и точно"),
        ("Нильс Бор", "думал противоречиями, пока они не сходились"),
        ],
        "LIE": [
        ("Ричард Брэнсон", "пробует то, что другие считают слишком рискованным"),
        ("Билл Гейтс", "рано понял, куда идёт дело, и действовал"),
        ("Дензел Вашингтон", "ведёт спокойно и ясно, без нотаций"),
        ],
        "ESI": [
        ("Мария Шарапова", "дисциплина и свой ясный компас"),
        ("Теодор Драйзер", "писал о людях с твёрдыми ценностями"),
        ("Майя Плисецкая", "осанка, которую видно из любого ряда"),
        ],
        "LSE": [
        ("Арнольд Шварценеггер", "поставил цель, сделал, следующая"),
        ("Хью Джекман", "надёжный, работящий, всегда готов"),
        ("Кэтрин Хепбёрн", "ясно, дисциплинированно, без обходных путей"),
        ],
        "EII": [
        ("Морган Фриман", "спокойно, внимательно, без эффекта"),
        ("Кейт Бланшетт", "играет людей, которые заступаются за других"),
        ("Вирджиния Вулф", "пишет о том, что происходит между людьми"),
        ],
        "IEE": [
        ("Эллен Дедженерес", "сводит людей вместе и держит легко"),
        ("Киану Ривз", "дружелюбно, любопытно, без позы"),
        ("Дрю Бэрримор", "открыта новому, с тёплым взглядом"),
        ],
        "SLI": [
        ("Чак Норрис", "делает, а не говорит, и остаётся спокойным"),
        ("Хью Грант", "сухой юмор, мало шума"),
        ("Дэвид Леттерман", "смотрит точно и говорит сухо"),
        ],
}

TEXTE["uk"]["promis"] = {
        "ILE": [
        ("Альберт Ейнштейн", "думав уявними експериментами задовго до доказів"),
        ("Леонардо да Вінчі", "винаходив і малював те, чого ще не було"),
        ("Стів Возняк", "любив поратися з ідеєю більше, ніж із бізнесом"),
        ],
        "SEI": [
        ("Одрі Гепберн", "діяла без шуму й залишалася помітною"),
        ("Пол Маккартні", "пише мелодії, що звучать як дім"),
        ("Б'єрк", "будує свій тихий світ і дає йому звучати"),
        ],
        "ESE": [
        ("Робін Вільямс", "іскрив, доки не зігрівалася вся кімната"),
        ("Меріл Стріп", "влучає в будь-який тон, бо читає людей"),
        ("Вітні Х'юстон", "співає почуття, які інші лише називають"),
        ],
        "LII": [
        ("Ангела Меркель", "спершу перевіряла цифри, потім настрій"),
        ("Іммануїл Кант", "збудував систему, де кожна частина має своє місце"),
        ("Марія Кюрі", "працювала тихо й точно, попри всі перепони"),
        ],
        "EIE": [
        ("Стів Джобс", "переконував у майбутньому, якого ще не було"),
        ("Чарлі Чаплін", "грав почуття так крупно, що розуміли всі"),
        ("Сальвадор Далі", "перетворював внутрішнє на виставу"),
        ],
        "LSI": [
        ("Маргарет Тетчер", "казала «ні» і не відступала"),
        ("Джордж Орвелл", "писав проти розмивання мови й влади"),
        ("Гордон Рамзі", "порядок на кухні, без компромісів"),
        ],
        "SLE": [
        ("Наполеон", "рухав армії волею й темпом"),
        ("Мадонна", "вигадує себе заново й займає простір"),
        ("Пінк", "каже прямо, що думає, і вмикає гучно"),
        ],
        "IEI": [
        ("Курт Кобейн", "робив із туги музику, що дійшла до мільйонів"),
        ("Сергій Єсенін", "писав вірші з образів і туги"),
        ("Серен К'єркегор", "думав про страх, а не про системи"),
        ],
        "SEE": [
        ("Елвіс Преслі", "притягував присутністю, а не аргументами"),
        ("Дженніфер Лоуренс", "прямо, тепло, без паузи"),
        ("Адель", "співає про пережите, без гриму"),
        ],
        "ILI": [
        ("Чарльз Дарвін", "бачив на десятиліття вперед те, що інші проґавили"),
        ("Франц Кафка", "описував моторошне тихо й точно"),
        ("Нільс Бор", "думав суперечностями, доки вони не сходилися"),
        ],
        "LIE": [
        ("Річард Бренсон", "пробує те, що інші вважають надто ризикованим"),
        ("Білл Гейтс", "рано зрозумів, куди йде справа, і діяв"),
        ("Дензел Вашингтон", "веде спокійно й ясно, без нотацій"),
        ],
        "ESI": [
        ("Марія Шарапова", "дисципліна і власний ясний компас"),
        ("Теодор Драйзер", "писав про людей із твердими цінностями"),
        ("Майя Плісецька", "постава, яку видно з будь-якого ряду"),
        ],
        "LSE": [
        ("Арнольд Шварценеггер", "поставив мету, зробив, наступна"),
        ("Г'ю Джекман", "надійний, працьовитий, завжди готовий"),
        ("Кетрін Гепберн", "ясно, дисципліновано, без обхідних шляхів"),
        ],
        "EII": [
        ("Морган Фрімен", "спокійно, уважно, без ефекту"),
        ("Кейт Бланшетт", "грає людей, які заступаються за інших"),
        ("Вірджинія Вулф", "пише про те, що відбувається між людьми"),
        ],
        "IEE": [
        ("Еллен Дедженерес", "зводить людей разом і тримає легко"),
        ("Кіану Рівз", "приязно, цікаво, без пози"),
        ("Дрю Беррімор", "відкрита новому, з теплим поглядом"),
        ],
        "SLI": [
        ("Чак Норріс", "робить, а не говорить, і лишається спокійним"),
        ("Г'ю Грант", "сухий гумор, мало шуму"),
        ("Девід Леттерман", "дивиться точно й говорить сухо"),
        ],
}

TEXTE["en"]["promis"] = {
        "ILE": [
        ("Albert Einstein", "thought in experiments long before there was proof"),
        ("Leonardo da Vinci", "invented and drew what did not exist yet"),
        ("Steve Wozniak", "tinkered with the next idea rather than the next deal"),
        ],
        "SEI": [
        ("Audrey Hepburn", "effortless, quiet, and still present"),
        ("Paul McCartney", "writes melodies that feel like home"),
        ("Björk", "builds her own quiet world and lets it sound"),
        ],
        "ESE": [
        ("Robin Williams", "sparkled until the whole room was warm"),
        ("Meryl Streep", "hits every tone because she reads people"),
        ("Whitney Houston", "sings feelings others only name"),
        ],
        "LII": [
        ("Angela Merkel", "checked the numbers first, the mood second"),
        ("Immanuel Kant", "built a system where every part has its place"),
        ("Marie Curie", "worked quietly and precisely, against all resistance"),
        ],
        "EIE": [
        ("Steve Jobs", "convinced people of a future that did not exist yet"),
        ("Charlie Chaplin", "played feelings so large that everyone understood"),
        ("Salvador Dalí", "turned his inner life into a spectacle"),
        ],
        "LSI": [
        ("Margaret Thatcher", "said no and stayed with it"),
        ("George Orwell", "wrote against the blurring of language and power"),
        ("Gordon Ramsay", "order in the kitchen, no compromise"),
        ],
        "SLE": [
        ("Napoleon", "moved armies by will and speed"),
        ("Madonna", "reinvents herself and takes the room"),
        ("Pink", "says what she thinks and turns it up"),
        ],
        "IEI": [
        ("Kurt Cobain", "turned melancholy into music that reached millions"),
        ("Sergei Yesenin", "wrote poems out of images and longing"),
        ("Søren Kierkegaard", "thought about dread instead of systems"),
        ],
        "SEE": [
        ("Elvis Presley", "drew people by presence, not by argument"),
        ("Jennifer Lawrence", "direct, warm, no pause for effect"),
        ("Adele", "sings about what she has lived, without varnish"),
        ],
        "ILI": [
        ("Charles Darwin", "saw decades ahead what others missed"),
        ("Franz Kafka", "described the uncanny quietly and precisely"),
        ("Niels Bohr", "thought in contradictions until they fit"),
        ],
        "LIE": [
        ("Richard Branson", "tries what others call too risky"),
        ("Bill Gates", "saw early where things were going and acted"),
        ("Denzel Washington", "leads calmly and clearly, without lecturing"),
        ],
        "ESI": [
        ("Maria Sharapova", "discipline and a clear compass of her own"),
        ("Theodore Dreiser", "wrote about people who hold to their values"),
        ("Maya Plisetskaya", "a bearing you see from any seat"),
        ],
        "LSE": [
        ("Arnold Schwarzenegger", "set the goal, worked it off, next goal"),
        ("Hugh Jackman", "reliable, hard-working, always prepared"),
        ("Katharine Hepburn", "clear, disciplined, no detours"),
        ],
        "EII": [
        ("Morgan Freeman", "calm, warm, without effect"),
        ("Cate Blanchett", "plays people who stand up for others"),
        ("Virginia Woolf", "writes what happens between people"),
        ],
        "IEE": [
        ("Ellen DeGeneres", "brings people together and keeps it light"),
        ("Keanu Reeves", "friendly, curious, without pose"),
        ("Drew Barrymore", "open to anything new, with a warm eye"),
        ],
        "SLI": [
        ("Chuck Norris", "acts instead of talking, and stays calm"),
        ("Hugh Grant", "dry humour, little fuss"),
        ("David Letterman", "watches closely and says it dryly"),
        ],
}

TEXTE["de"]["ui"]["promis_titel"] = "Bekannte Beispiele"
TEXTE["de"]["ui"]["promis_hinweis"] = "So werden sie in der Sozionik oft eingeordnet, nicht gemessen."
TEXTE["ru"]["ui"]["promis_titel"] = "Известные примеры"
TEXTE["ru"]["ui"]["promis_hinweis"] = "Так их часто относят в соционике, это не измерение."
TEXTE["uk"]["ui"]["promis_titel"] = "Відомі приклади"
TEXTE["uk"]["ui"]["promis_hinweis"] = "Так їх часто відносять у соціоніці, це не вимірювання."
TEXTE["en"]["ui"]["promis_titel"] = "Famous examples"
TEXTE["en"]["ui"]["promis_hinweis"] = "How socionics often places them, not a measurement."


def promi_block(sprache, code):
    """Die Zeilen mit den bekannten Beispielen fuer einen Typ."""
    eintraege = (TEXTE.get(sprache) or TEXTE["de"])["promis"].get(code) or []
    if not eintraege:
        return []
    zeilen = ["<b>%s</b>" % ui(sprache, "promis_titel")]
    zeilen += ["\u2022 %s \u2013 %s." % (name, grund) for name, grund in eintraege]
    return zeilen

# Zusaetzliche Bausteine fuer Fortschritt, Laenge, Nachbartypen und den gespeicherten Typ
TEXTE["de"]["ui"]["fortschritt_halbzeit"] = "Halbzeit, die Hälfte ist geschafft."
TEXTE["de"]["ui"]["fortschritt_rest"] = "Noch {anzahl} Fragen."
TEXTE["de"]["ui"]["nachbarn"] = "Passt nur halb? Eine Achse anders: {liste}."
TEXTE["de"]["ui"]["quadra_kopf"] = "Quadra {quadra}"
TEXTE["de"]["ui"]["laenge_frage"] = "Wie genau soll es sein?"
TEXTE["de"]["ui"]["laenge_kurz"] = "Kurz · 24 Fragen"
TEXTE["de"]["ui"]["laenge_lang"] = "Genau · 48 Fragen"
TEXTE["de"]["ui"]["gespeichert"] = "Deinen Typ merke ich, damit /dual ihn kennt. Mit /vergessen ist er wieder weg."
TEXTE["de"]["ui"]["vergessen_weg"] = "Gelöscht. Ich kenne deinen Typ nicht mehr."
TEXTE["de"]["ui"]["willkommen_zurueck"] = "Dein letzter Typ: {code} – {rolle}."
TEXTE["de"]["ui"]["dual_gespeichert"] = "Dein Typ ist gespeichert: {code}. Und welcher ist der andere?"
TEXTE["de"]["ui"]["karte_dual_knopf"] = "Karte zu zweit"
TEXTE["de"]["ui"]["karte_dual_caption"] = "Karte für euch beide, zum Weiterleiten."
TEXTE["ru"]["ui"]["fortschritt_halbzeit"] = "Половина позади."
TEXTE["ru"]["ui"]["fortschritt_rest"] = "Осталось {anzahl} вопросов."
TEXTE["ru"]["ui"]["nachbarn"] = "Только половина? Одна ось иначе: {liste}."
TEXTE["ru"]["ui"]["quadra_kopf"] = "Квадра {quadra}"
TEXTE["ru"]["ui"]["laenge_frage"] = "Насколько подробно?"
TEXTE["ru"]["ui"]["laenge_kurz"] = "Коротко · 24 вопроса"
TEXTE["ru"]["ui"]["laenge_lang"] = "Подробно · 48 вопросов"
TEXTE["ru"]["ui"]["gespeichert"] = "Твой тип я запоминаю, чтобы /dual его знал. /vergessen удалит его."
TEXTE["ru"]["ui"]["vergessen_weg"] = "Удалено. Я больше не знаю твой тип."
TEXTE["ru"]["ui"]["willkommen_zurueck"] = "Твой прошлый тип: {code} – {rolle}."
TEXTE["ru"]["ui"]["dual_gespeichert"] = "Твой тип сохранён: {code}. А у другого?"
TEXTE["ru"]["ui"]["karte_dual_knopf"] = "Карточка на двоих"
TEXTE["ru"]["ui"]["karte_dual_caption"] = "Карточка для вас двоих, можно переслать."
TEXTE["uk"]["ui"]["fortschritt_halbzeit"] = "Половину пройдено."
TEXTE["uk"]["ui"]["fortschritt_rest"] = "Залишилося {anzahl} питань."
TEXTE["uk"]["ui"]["nachbarn"] = "Лише половина? Одна вісь інакше: {liste}."
TEXTE["uk"]["ui"]["quadra_kopf"] = "Квадра {quadra}"
TEXTE["uk"]["ui"]["laenge_frage"] = "Наскільки докладно?"
TEXTE["uk"]["ui"]["laenge_kurz"] = "Коротко · 24 питання"
TEXTE["uk"]["ui"]["laenge_lang"] = "Докладно · 48 питань"
TEXTE["uk"]["ui"]["gespeichert"] = "Твій тип я запам'ятовую, щоб /dual його знав. /vergessen видалить його."
TEXTE["uk"]["ui"]["vergessen_weg"] = "Видалено. Я більше не знаю твій тип."
TEXTE["uk"]["ui"]["willkommen_zurueck"] = "Твій минулий тип: {code} – {rolle}."
TEXTE["uk"]["ui"]["dual_gespeichert"] = "Твій тип збережено: {code}. А в іншого?"
TEXTE["uk"]["ui"]["karte_dual_knopf"] = "Картка на двох"
TEXTE["uk"]["ui"]["karte_dual_caption"] = "Картка для вас двох, можна переслати."
TEXTE["en"]["ui"]["fortschritt_halbzeit"] = "Halfway there."
TEXTE["en"]["ui"]["fortschritt_rest"] = "{anzahl} questions to go."
TEXTE["en"]["ui"]["nachbarn"] = "Only half right? One axis away: {liste}."
TEXTE["en"]["ui"]["quadra_kopf"] = "Quadra {quadra}"
TEXTE["en"]["ui"]["laenge_frage"] = "How thorough should it be?"
TEXTE["en"]["ui"]["laenge_kurz"] = "Short · 24 questions"
TEXTE["en"]["ui"]["laenge_lang"] = "Thorough · 48 questions"
TEXTE["en"]["ui"]["gespeichert"] = "I remember your type so /dual knows it. /vergessen deletes it."
TEXTE["en"]["ui"]["vergessen_weg"] = "Deleted. I no longer know your type."
TEXTE["en"]["ui"]["willkommen_zurueck"] = "Your last type: {code} – {rolle}."
TEXTE["en"]["ui"]["dual_gespeichert"] = "Your type is saved: {code}. And the other person?"
TEXTE["en"]["ui"]["karte_dual_knopf"] = "Card for two"
TEXTE["en"]["ui"]["karte_dual_caption"] = "A card for both of you, ready to forward."

# Meldung nach der Laengenwahl
TEXTE["de"]["ui"]["laenge_gewaehlt"] = "Alles klar, {anzahl} Fragen."
TEXTE["ru"]["ui"]["laenge_gewaehlt"] = "Хорошо, {anzahl} вопросов."
TEXTE["uk"]["ui"]["laenge_gewaehlt"] = "Гаразд, {anzahl} питань."
TEXTE["en"]["ui"]["laenge_gewaehlt"] = "Alright, {anzahl} questions."
