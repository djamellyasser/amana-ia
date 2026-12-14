"""Execute phase two only. A manifest protects the sealed release from regeneration."""

import os
import tempfile
from pathlib import Path

from run_notebooks import run
from src.data.loader import ROOT

if __name__ == "__main__":
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory() as cache:
        os.environ["MPLCONFIGDIR"] = cache
        os.environ["IPYTHONDIR"] = cache
        for path in sorted(Path("notebooks").glob("0[45678]_*.ipynb")):
            run(path)
