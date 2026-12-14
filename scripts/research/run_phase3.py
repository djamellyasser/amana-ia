"""Run in the project root. Use --notebooks to refresh figures without inference."""

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.research.run_notebooks import run

if __name__ == "__main__":
    os.chdir(ROOT)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(MPLCONFIGDIR=tmp, IPYTHONDIR=tmp)
        if "--notebooks" not in sys.argv:
            from src.phase3.run import run as execute

            execute()
        from src.phase3.plots import render

        render()
        for i in range(9, 15):
            run(next(Path("notebooks").glob(f"{i:02}_*.ipynb")))
