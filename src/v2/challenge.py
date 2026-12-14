"""Separate challenge assets and rendering. No main generator or lexicon imports."""

import csv
import json
import re
from collections import Counter
from random import Random

from src.evaluation.metrics import match, metrics

from .common import CHALLENGE, LANGS, ROOT, dumps, validate

LABEL = dict(
    zip(
        "SLPQTGJAFRBC EI".replace(" ", ""),
        "SALARY LOAN_AMOUNT PERSON PERSON TRANSACTION_AMOUNT LOCATION PROFESSION ADDRESS PHONE RIP BALANCE CARD_NUMBER EMAIL RIB".split(),
    )
)


def challenge():
    CHALLENGE.mkdir(exist_ok=True)
    if (CHALLENGE / "review_sheet.csv").exists():
        raise FileExistsError(
            "Existing review sheet protected. Use a fresh destination."
        )
    r = Random(42)

    def read(name):
        return [
            x.split("|")
            for x in (ROOT / "resources/v2" / ("challenge_" + name + ".txt"))
            .read_text("utf8")
            .splitlines()
        ]

    examples = read("originals")
    authored = len(examples)
    patterns = read("patterns")
    for i, lang in enumerate(LANGS):
        ar = i in (1, 2)

        def name():
            a, b = (
                (
                    "عفاف شيماء يسرى نبراس نهاد بهاء ملاك".split(),
                    "الصافي عباسي مرزوقي بوزيد عمروش بنعيسى".split(),
                )
                if ar
                else (
                    "Maïssa Naël Nouria Zakariya Kenza Nesrine Safia".split(),
                    "Merabet Ould-Ali Benyahia Meziane El-Hadi Ziani".split(),
                )
            )
            return r.choice(a) + r.choice([" ", "  ", "\u00a0"]) + r.choice(b)

        def digits(n):
            return "".join(r.choices("0123456789", k=n))

        for j, (topic, *forms) in enumerate(patterns):
            for n in range(9):
                p, q = name(), name()
                while q.split() == p.split():
                    q = name()
                unit = " دج" if ar else " DA"
                v = dict(
                    S=str(51000 + int(digits(4))) + unit,
                    L=str(1200000 + n * 25000) + unit,
                    P=p,
                    Q=q,
                    T=str(700 + n * 91) + ",40" + unit,
                    G=(
                        ["وهران", "سعيدة", "الجزائر"]
                        if ar
                        else ["Oran", "Saida", "Alger"]
                    )[n % 3],
                    J=(
                        ["الخزف", "التدريس", "النجارة"]
                        if ar
                        else ["couture", "menuiserie", "traduction"]
                    )[n // 3],
                    A=str(94 + n) + (" ممر الليمون" if ar else " passage des Citrons"),
                    F="06 " + digits(4) + " " + digits(4),
                    R=digits(20),
                    B=digits(4) + ".70" + unit,
                    C="  ".join(digits(4) for _ in range(4)),
                    E="note+" + digits(5) + "@example.net",
                    I=digits(20),
                )
                tagged = {
                    k: "[" + ("!" if k in "RI" else "") + LABEL[k] + ":" + s + "]"
                    for k, s in v.items()
                }
                examples.append(
                    (lang, topic, forms[i].format(**tagged).replace("#", digits(8)))
                )
    stats = Counter()
    labels = Counter()
    seen = set()
    with (
        (CHALLENGE / "challenge_dev.jsonl").open("w", encoding="utf8") as f,
        (CHALLENGE / "challenge_dev.meta.jsonl").open("w", encoding="utf8") as m,
        (CHALLENGE / "review_sheet.csv").open(
            "w", encoding="utf8", newline=""
        ) as sheet,
    ):
        w = csv.writer(sheet)
        w.writerow(
            [
                "document_id",
                "text",
                "reviewer_A",
                "reviewer_B",
                "adjudicated",
                "review_status",
                "comments",
            ]
        )
        for j, (lang, topic, line) in enumerate(examples):
            text = ""
            entities = []
            contexts = []
            pos = 0
            ids = {}
            for hit in re.finditer(r"\[(!?)([A-Z_]+):([^\]]+)\]", line):
                text += line[pos : hit.start()]
                flag, l, v = hit.groups()
                identity = ids.setdefault(
                    (l, v), l + "_" + str(1 + sum(k == l for k, _ in ids))
                )
                entities.append(
                    dict(
                        label=l,
                        text=v,
                        start=len(text),
                        end=len(text) + len(v),
                        entity_id=identity,
                    )
                )
                contexts.append(dict(kind="explicit" if flag else "implicit"))
                text += v
                pos = hit.end()
            text += line[pos:]
            uid = f"CH-{j:03}"
            origin = "AI-authored" if j < authored else "programmatic"
            family = (
                f"original-{j}"
                if j < authored
                else f"challenge-{lang}-{(j - authored) % 90 // 9}"
            )
            row = dict(
                id=uid,
                language=lang,
                document_type=topic,
                text=text,
                entities=entities,
                synthetic=True,
                split="dev",
                template_id=family,
            )
            assert not validate(row) and text not in seen and "[" not in text
            seen.add(text)
            stats[lang] += 1
            stats[origin] += 1
            stats["negative"] += not entities
            stats["repeated"] += len(ids) < len(entities)
            stats["multi_person"] += sum(l == "PERSON" for l, _ in ids) > 1
            labels.update(e["label"] for e in entities)
            f.write(dumps(row))
            m.write(
                dumps(
                    dict(id=uid, origin=origin, human_reviewed=False, contexts=contexts)
                )
            )
            w.writerow([uid, text, "", "", "", "pending", ""])
    summary = dict(
        status="provisional",
        documents=len(seen),
        human_reviewed=0,
        counts=stats,
        labels=labels,
    )
    (CHALLENGE / "challenge_statistics.json").write_text(
        json.dumps(summary, indent=2), encoding="utf8"
    )
    return summary


def agreement(path):
    totals = Counter()
    complete = 0
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if not row["reviewer_A"] or not row["reviewer_B"]:
                continue
            a, b = [json.loads(row[k]) for k in ("reviewer_A", "reviewer_B")]
            from src.data.loader import LABELS

            for group in (a, b):
                end = 0
                for e in sorted(group, key=lambda x: x["start"]):
                    if not (
                        e["label"] in LABELS
                        and end <= e["start"] < e["end"] <= len(row["text"])
                    ):
                        raise ValueError(row["document_id"])
                    end = e["end"]
            complete += 1
            for k, x in enumerate(match(a, b)):
                totals[k] += x.total()
    return dict(paired=complete, **metrics(totals[0], totals[1], totals[2]))


if __name__ == "__main__":
    import sys

    print(agreement(sys.argv[1]) if len(sys.argv) > 1 else challenge())
