"""Run the entire test suite under a sealed-file access guard."""

import os
import sys

import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEALED = {ROOT / folder / "test.jsonl" for folder in ("data", "data_v2")}


def guard(event, args):
    if (
        event == "open"
        and isinstance(args[0], (str, bytes))
        and Path(os.fsdecode(args[0])).name == "test.jsonl"
        and Path(os.fsdecode(args[0])).resolve() in SEALED
    ):
        raise PermissionError("Sealed test file")


if __name__ == "__main__":
    sys.addaudithook(guard)
    sys.exit(pytest.main(["-q", "tests"]))
