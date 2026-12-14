from random import Random

from src.data.loader import ROOT


def read(name):
    rows = [
        s.split("|")
        for s in (ROOT / "resources/v2" / f"{name}.txt").read_text("utf8").splitlines()
    ]
    Random(42).shuffle(rows)
    return rows


ROOTS, WOMEN, PLACES, JOBS, STREETS = map(
    read, ["roots", "women", "places", "jobs", "streets"]
)


# Canonical root partitions shared by all transliterations, compounds and scripts.
def partition(index):
    return ("dev", "test")[index % 2] if index % 5 == 0 else "train"


def variants(row, prefix):
    a, b, c = row
    alt = b.translate(str.maketrans("أإآ", "ااا"))
    return (
        tuple(dict.fromkeys((prefix[0] + a, prefix[0] + c))),
        tuple(dict.fromkeys((prefix[1] + b, prefix[1] + alt))),
    )


def build():
    pools = {
        p: {k: [] for k in ["first", "family", "LOCATION", "PROFESSION", "ADDRESS"]}
        for p in ["train", "dev", "test"]
    }
    for typ, rows in [("LOCATION", PLACES), ("PROFESSION", JOBS), ("ADDRESS", STREETS)]:
        for i, (a, b) in enumerate(rows):
            pools[partition(i)][typ].append((typ + str(i), ((a,), (b,))))
    for key, rows, prefixes in [
        ("first", ROOTS, [("", ""), ("Mohamed ", "محمد "), ("Ahmed-", "أحمد ")]),
        ("first", WOMEN, [("", ""), ("Maria ", "ماريا ")]),
        (
            "family",
            ROOTS,
            [
                ("Ben ", "بن "),
                ("Bel", "بل"),
                ("Bou", "بو"),
                ("Ould ", "ولد "),
                ("Aït-", "آيت "),
            ],
        ),
    ]:
        for i, row in enumerate(rows):
            for prefix in prefixes:
                pools[partition(i)][key].append((row[0], variants(row, prefix)))
    return pools


POOLS = build()


def inventory():
    return {
        k: len(
            {
                v
                for pool in POOLS.values()
                for _, pair in pool[k]
                for vs in pair
                for v in vs
            }
        )
        for k in POOLS["train"]
    } | {"jobs": len(JOBS), "geographies": len(PLACES)}


def draw(r, key, part, script):
    pool = POOLS[part]

    def pick(k):
        family, forms = r.choice(pool[k])
        return family, r.choice(forms[script])

    if key == "PERSON":
        a, x = pick("first")
        b, y = pick("family")
        while a == b:
            b, y = pick("family")
        return a + "/" + b, x + " " + y
    family, value = pick(key)
    if key == "ADDRESS":
        n = str(r.randint(1, 220))
        formats = {
            "train": (("{} rue {}", "{} شارع {}"), ("{} cité {}", "{} حي {}")),
            "dev": (("lot {} résidence {}", "قطعة {} إقامة {}"),),
            "test": (("villa {} avenue {}", "فيلا {} جادة {}"),),
        }
        value = r.choice(formats[part])[script].format(n, value)
    return family, value
