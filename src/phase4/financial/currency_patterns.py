import re

UNIT = r"(?:DZD|DA|دج|د\.ج|دينار(?: جزائري)?|دنانير|dinars?|centimes?|سنتيم|santim)"
SCALE = r"(?:mille|millions?|ألف|الف|آلاف|مليون|ملاين|ملايين|mlayen|alf)"
NUM = r"(?:\d{1,3}(?:[ \u202f\u00a0.,٬]\d{3})+|\d+)(?:[.,٫]\d{1,2})?"
VALUE = rf"(?:{NUM}(?:\s*{SCALE})?|مليون|million|mille|ألف)"
PATTERN = re.compile(
    rf"(?<!\w)(?:{VALUE}[ \t\u202f\xa0]*(?:de )?{UNIT}|{UNIT}[ \t]*{VALUE})(?!\w)", re.I
)
