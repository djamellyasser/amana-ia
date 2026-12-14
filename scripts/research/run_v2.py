"""Execute phase two only. A manifest protects the sealed release from regeneration."""

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.research.run_notebooks import run

if __name__ == "__main__":
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory() as cache:
        os.environ["MPLCONFIGDIR"] = cache
        os.environ["IPYTHONDIR"] = cache
        for path in sorted(Path("notebooks").glob("0[45678]_*.ipynb")):
            run(path)
