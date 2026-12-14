import datetime
import re

DATE = re.compile(
    r"(?<![\d./-])(?:\d{4}[./-]\d{1,2}[./-]\d{1,2}|\d{1,2}[./-]\d{1,2}[./-]\d{4})(?!\d|[./-]\d)"
)


def dates(t):
    for m in DATE.finditer(t):
        parts = re.split("[./-]", m[0])
        try:
            datetime.date(*map(int, parts if len(parts[0]) == 4 else parts[::-1]))
        except ValueError:
            continue
        yield *m.span(), "DATE_OF_BIRTH"
