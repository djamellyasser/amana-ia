from src.data.loader import ROOT


def table(file):
    rows = {}
    for line in (ROOT / "resources/v2" / f"{file}.txt").read_text("utf8").splitlines():
        k, *v = line.split("|")
        assert len(v) == 5
        rows[k] = [x.split(";") for x in v]
    return rows


CUES = table("phrases")
SCENES = table("scenarios")
for key, ar in zip(
    "CCP RIB RIP NIN NIF CARD_NUMBER".split(),
    [
        "الحساب البريدي",
        "الهوية البنكية",
        "الهوية البريدية",
        "التعريف الوطني",
        "الرقم الجبائي",
        "رقم البطاقة",
    ],
):
    f = "carte" if key == "CARD_NUMBER" else key
    CUES[key] = [
        [
            x,
            "Selon le dossier, " + x,
            "Voici la référence " + x,
            "Sur la pièce figure ce numéro de " + x,
        ]
        if i == 0
        else [x, "في ملفي " + x, "ورد في الوثيقة بيان " + x, "أرفق هنا معرّف " + x]
        if i == 1
        else [x, "هادا هو " + x, "مكتوب عندي في الورقة " + x, "نمدلكم هنا " + x]
        if i == 2
        else [x, "Hada " + x, "Mektoub f dossier " + x, "Nmedlek " + x]
        if i == 3
        else [x, "هذا هو " + x, "في le dossier كاين " + x, "Voici تاعي " + x]
        for i, x in enumerate([f, ar, f if f != "carte" else "رقم الكارطة", f, f])
    ]

OPTIONS = {
    "loan": ("SALARY LOAN_AMOUNT", "AGE PROFESSION LOCATION ADDRESS PHONE EMAIL"),
    "complaint": ("TRANSACTION_AMOUNT", "CARD_NUMBER PHONE EMAIL RIB LOCATION"),
    "transfer": ("OTHER TRANSACTION_AMOUNT", "RIB RIP CCP EMAIL PHONE"),
    "opening": ("DATE_OF_BIRTH NIN", "AGE PROFESSION NIF ADDRESS LOCATION PHONE EMAIL"),
    "email": ("EMAIL", "PHONE LOCATION ADDRESS"),
    "statement": ("BALANCE", "RIP CCP RIB EMAIL LOCATION"),
    "support": ("PHONE", "EMAIL NIN LOCATION"),
    "card": ("CARD_NUMBER", "ADDRESS LOCATION PHONE EMAIL"),
}
STYLES = ["form"] * 4 + ["semi"] * 5 + ["prose"] * 7 + ["chat"] * 4
GREET = [
    "Bonjour|Madame, Monsieur|Bonsoir",
    "السلام عليكم|تحية طيبة|مرحبا",
    "سلام|صحا|صباح الخير",
    "Saha|Salem|Bonsoir",
    "Bonjour|السلام عليكم|Salut",
]
TAIL = [
    "Merci|Dans l’attente de votre retour|Merci de préciser les délais",
    "شكرا|في انتظار الرد|أرجو توضيح المدة",
    "صحيتو|نستنى جوابكم|فهموني من فضلكم",
    "Sa7itou|Nestena réponse|Fahmouni svp",
    "Merci بزاف|نستنى votre retour|جاوبوني svp",
]
CHAT = [
    "Client|Agent — Pouvez-vous préciser",
    "العميل|الموظف — هل من تفاصيل",
    "الزبون|الموظف — زيد وضح",
    "Client|Agent — Zid weda7",
    "Client|Agent — وضح أكثر",
]
NEG = [
    "Référence du dossier #|Code produit %|Date de traitement @|Délai : ~ heures|Conditions générales disponibles en agence|Offre promotionnelle sans engagement|Elle était ravie du résultat|Durée du prêt : ^ ans",
    "مرجع الطلب #|رمز المنتج %|تاريخ المعالجة @|المهلة ~ ساعة|الشروط العامة متاحة في الفرع|عرض ترويجي دون التزام|كانت سعيدة بالنتيجة|مدة القرض ^ سنة",
    "نمرو الدوسي #|كود المنتوج %|نهار المعالجة @|المدة ~ ساعة|الشروط كاينة في لاجونس|عرض جديد بلا التزام|كانت سعيدة بالنتيجة|مدة الكريدي ^ عام",
    "Réf dossier #|Code produit %|Nhar traitement @|Délai ~ heures|Conditions kaynin fel agence|Promo bla engagement|Kanet fer7ana b résultat|Durée crédit ^ 3am",
    "مرجع dossier #|Code المنتوج %|Date المعالجة @|المدة ~ heures|Les conditions كاينين في الوكالة|Offre بلا التزام|كانت سعيدة بالنتيجة|Durée القرض ^ سنة",
]
IDENTIFIERS = set("CCP RIB RIP NIN NIF CARD_NUMBER".split())


def pattern(r, topic, i, style, negative, novel):
    base, optional = OPTIONS[topic]
    mandatory = base.split()
    keys = ["PERSON", *mandatory, *r.sample(optional.split(), r.randint(1, 3))]
    if "NIF" in keys and "PROFESSION" not in keys:
        keys.append("PROFESSION")
    if topic != "transfer" and r.random() < 0.15:
        keys.remove("PERSON")
    r.shuffle(keys)
    if "PERSON" in keys and r.random() < 0.16:
        keys.append("PERSON")
    explicit = style == "form"
    pieces = []
    info = []
    if negative:
        pieces = neutral(r, topic, i, style, keys, novel)
    else:
        for k in keys:
            field = explicit or (style == "semi" and r.random() < 0.65)
            index = novel if novel else int(not field)
            cue = CUES[k][i][index]
            role = field or k in IDENTIFIERS
            tag = "{" + k + "}"
            if field and novel:
                # Distinct reverse field design for held-out forms.
                piece = tag + (" ← " if novel == 2 else " — ") + CUES[k][i][0]
            else:
                gap = r.choice([" : ", " = ", " — ", "  "]) if field else " "
                piece = cue + gap + tag
            pieces.append(piece)
            info.append(
                (
                    "explicit" if role else "implicit",
                    f"{i}/{k}/{index}/" + ("reverse" if field and novel else "forward"),
                )
            )
    intent = r.choice(SCENES[topic][i])
    if negative and topic == "card":
        intent = SCENES[topic][i][1]
    ending = r.choice([".", " ?", " ؟"] if i in (1, 2, 4) else [".", " ?"])
    if style == "chat":
        who, agent = CHAT[i].split("|")
        body = (
            who
            + " — "
            + intent
            + ending
            + "\n"
            + agent
            + "\n"
            + who
            + " — "
            + r.choice([". ", "\n", " ; "]).join(pieces)
        )
    else:
        sep = (
            r.choice(["\n", " | ", " ; "])
            if style == "form"
            else r.choice([". ", "\n", " ; "])
            if style == "semi"
            else ". "
        )
        if style == "prose" and r.random() < 0.5:
            body = sep.join(pieces) + ". " + intent + ending
        else:
            body = intent + ending + r.choice(["\n", " "]) + sep.join(pieces)
    if r.random() < 0.5:
        body = r.choice(GREET[i].split("|")) + ", " + body
    if not body.endswith((".", "?", "؟")):
        body += "."
    if r.random() < 0.55:
        body += r.choice(["\n", " "]) + r.choice(TAIL[i].split("|")) + "."
    return body, info


# Service facts have analogous shapes but no private account or customer values.
SERVICE = [
    "Référence|Code produit|Date de traitement|Délai|Service|Canal|État|Durée|Formulaire|Taux indicatif|Site",
    "مرجع الطلب|رمز المنتج|تاريخ المعالجة|المهلة|الخدمة|القناة|الحالة|المدة|الاستمارة|نسبة تقريبية|الموقع",
    "نمرو الملف|كود المنتوج|نهار الطلب|المهلة|الخدمة|الطريقة|الحالة|المدة|الورقة|النسبة|الموقع",
    "Réf dossier|Code produit|Nhar dépôt|Délai|Service|Canal|Statut|Durée|Formulaire|Taux|Site",
    "Réf الملف|Code المنتوج|Date الطلب|Délai|الخدمة|Canal|الحالة|Durée|الاستمارة|Taux|الموقع",
]


def neutral(r, topic, i, style, keys, novel):
    ar = i in (1, 2)

    def digits(n):
        return "".join(r.choices("0123456789", k=n))

    def code(n):
        w = r.choice([2, 3, 4, 5])
        v = digits(n)
        return r.choice(["", " ", "-", ".", "\u202f"]).join(
            v[j : j + w] for j in range(0, n, w)
        )

    words = (
        [
            "استعلام",
            "عبر التطبيق",
            "قيد المعالجة",
            "طلب عام",
            "متاح",
            "دون التزام",
            "عرض ترويجي",
            "الشباك",
        ]
        if ar
        else [
            "sur place",
            "en ligne",
            "en attente",
            "traitement gratuit",
            "sans engagement",
            "offre spéciale",
            "au guichet",
            "sur rendez-vous",
        ]
    )
    if i == 3:
        words += ["mazal", "f agence", "bla engagement"]
    if i == 4:
        words += ["في التطبيق", "مفتوح", "بلا موعد"]
    fields = SERVICE[i].split("|")
    facts = NEG[i].split("|")
    choices = r.choices([4, 5, 6, 8, 3, 0, 9], k=len(keys))
    result = []
    for j, k in enumerate(keys):
        idx = choices[j]
        if k in IDENTIFIERS:
            idx = 1
        elif k == "PHONE":
            idx = 0
        elif k == "EMAIL":
            idx = 10
        elif k == "DATE_OF_BIRTH" or k == "TRANSACTION_AMOUNT" and r.random() < 0.35:
            idx = 2
        elif k == "AGE" or topic == "loan" and k == "LOAN_AMOUNT":
            idx = 7
        elif k in ("BALANCE", "SALARY", "TRANSACTION_AMOUNT"):
            idx = 9
        elif k in ("PERSON", "OTHER", "PROFESSION", "LOCATION", "ADDRESS"):
            idx = r.choice([4, 5, 6, 8])
        value = [
            code(10),
            code(r.choice([15, 16, 18, 20])),
            f"{r.randint(1, 28):02}/{r.randint(1, 12):02}/2025",
            str(r.choice([24, 48, 72])) + (" ساعة" if ar else " h"),
            r.choice(
                ["استشارة", "مساعدة", "متابعة"]
                if ar
                else ["assistance", "conseil", "suivi"]
            ),
            r.choice(["الشباك", "التطبيق"] if ar else ["application", "agence"]),
            r.choice(words),
            str(r.randrange(15, 36)) + [" ans", " سنة", " عام", " 3am", " سنة"][i],
            r.choice(
                ["مجاني", "اختياري", "متاح"]
                if ar
                else ["gratuit", "facultatif", "disponible"]
            ),
            str(r.randint(1, 9))
            + r.choice(["", "", "," + digits(2), "." + digits(2)])
            + " %",
            "aide" + r.choice(["-", "", ""]) + digits(4) + ".example.org",
        ][idx]
        if idx == 7 and topic != "loan":
            value = str(r.choice([24, 48, 72])) + (" ساعة" if ar else " h")
        field = style == "form" or (style == "semi" and r.random() < 0.65)
        if not field and idx in (4, 5, 6, 8):
            pool = [
                facts[4],
                facts[5],
                *(
                    ["الخدمة متاحة", "هل الموعد ضروري", "الإعلان لا يحدد الشروط"]
                    if ar
                    else [
                        "Sans rendez-vous",
                        "Service ouvert",
                        "Sur demande uniquement",
                    ]
                ),
            ]
            piece = facts[6] if r.random() < 0.08 else r.choice(pool)
        else:
            gap = r.choice([" : ", " = ", " — ", "  "]) if field else " "
            piece = (
                value + (" ← " if novel == 2 else " — ") + fields[idx]
                if field and novel
                else fields[idx] + gap + value
            )
        result.append(piece)
    return list(dict.fromkeys(result))
