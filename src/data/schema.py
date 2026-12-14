"""Shared schema labels without importing the research data stack."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LABELS = list(json.loads((ROOT / "schema.json").read_text("utf-8")))
