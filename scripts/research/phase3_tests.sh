#!/bin/bash
set -eu
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
# Phase 3 allows only train/dev V2 and challenge_dev. These six tests read other inputs.
python -m pytest -q --deselect=tests/test_loader.py::test_loading --deselect=tests/test_v2.py::test_immutable --deselect=tests/test_v2.py::test_seeded_release --deselect=tests/test_v2.py::test_release --deselect=tests/test_v2.py::test_blind_review --deselect=tests/test_v2.py::test_challenge_reproducible
sha256sum --quiet -c results/phase3/runtime/before.sha256
