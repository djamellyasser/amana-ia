import re
from decimal import Decimal

from .currency_patterns import NUM, SCALE, UNIT


def normalize(value):
    u = re.search(UNIT, value, re.I)
    if not u:
        return None, None
    unit = "centime" if re.match("cent|سنت|sant", u[0], re.I) else "dinar"
    n = re.search(NUM, value)
    scale = re.search(SCALE, value, re.I)
    if not n and not scale:
        return None, unit
    x = re.sub(r"[\s٬]", "", n[0] if n else "1").replace("٫", ".")
    if re.search(r"[.,]\d{1,2}$", x):
        a, b = re.split("[.,](?=\\d{1,2}$)", x)
        x = re.sub("[.,]", "", a) + "." + b
    else:
        x = re.sub("[.,]", "", x)
    factor = (
        1
        if not scale
        else 1000
        if scale[0].lower() in ("mille", "ألف", "الف", "آلاف", "alf")
        else 1000000
    )
    return Decimal(x) * factor, unit
