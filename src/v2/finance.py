from datetime import date, timedelta

REFERENCE = date(2026, 1, 1)


def age(d):
    return (
        REFERENCE.year - d.year - ((REFERENCE.month, REFERENCE.day) < (d.month, d.day))
    )


def amount(r, low, high, arabic):
    n = r.randint(low, high)
    kind = r.randrange(8)
    if kind == 0 and n >= 1000:
        return str(n // 1000) + (
            " ألف دينار" if arabic else " mille DA"
        ), n // 1000 * 100000
    if kind == 1 and n < 100000:
        return str(n * 100) + (" سنتيم" if arabic else " centimes"), n * 100
    cents = r.randrange(100) if kind in (2, 3, 4) else 0
    value = f"{n:,}".replace(",", r.choice(["", " ", "\u202f"]))
    if cents:
        value += r.choice(".,") + f"{cents:02}"
    return value + " " + r.choice(
        ["دج", "دينار جزائري", "دينار"] if arabic else ["DA", "DZD", "dinars"]
    ), n * 100 + cents


def financial(r, lang):
    ar = lang in ("ar", "dz") or lang == "mixed" and r.random() < 0.5

    def digits(n):
        return "".join(r.choices("0123456789", k=n))

    def grouped(n):
        raw = digits(n)
        width = r.choice([2, 3, 4, 5])
        return r.choice(["", " ", "-", ".", "\u202f"]).join(
            raw[i : i + width] for i in range(0, n, width)
        )

    vals = {
        k: grouped(n)
        for k, n in [
            ("NIN", 18),
            ("NIF", 15),
            ("RIP", 20),
            ("RIB", 20),
            ("CARD_NUMBER", 16),
        ]
    }
    vals["CCP"] = (
        digits(r.randint(7, 10))
        + r.choice([" clé ", " / ", "-", " مفتاح " if ar else " "])
        + digits(2)
    )
    mobile = r.choice("567") + digits(8)
    vals["PHONE"] = r.choice(["0", "+213 ", "00213 ", "+213 (0)"]) + r.choice(
        ["", " ", "-", "."]
    ).join([mobile[:3], mobile[3:5], mobile[5:7], mobile[7:]])
    vals["EMAIL"] = (
        r.choice(["contact.", "info+", "box_", "client-", "mail", "az.essai"])
        + digits(r.randint(3, 8))
        + "@example."
        + r.choice(["net", "com", "org"])
    )
    dob = REFERENCE - timedelta(days=r.randint(21 * 366, 66 * 365))
    vals["AGE"] = (
        str(age(dob))
        + dict(fr=" ans", ar=" سنة", dz=" عام", arabizi=" 3am", mixed=" سنة")[lang]
    )
    vals["DATE_OF_BIRTH"] = dob.strftime(r.choice(["%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y"]))
    for key, lo, hi in [
        ("SALARY", 30000, 250000),
        ("LOAN_AMOUNT", 400000, 5000000),
        ("TRANSACTION_AMOUNT", 200, 120000),
        ("BALANCE", 0, 1000000),
    ]:
        vals[key] = amount(r, lo, hi, ar)[0]
    return vals
