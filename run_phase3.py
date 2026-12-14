"""Run in the project root. Use --notebooks to refresh figures without inference."""

import os
import sys
import tempfile
from pathlib import Path

from run_notebooks import run

if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(MPLCONFIGDIR=tmp, IPYTHONDIR=tmp)
        if "--notebooks" not in sys.argv:
            from src.phase3.run import run as execute

            execute()
        from src.phase3.plots import render

        render()
        for i in range(9, 15):
            run(next(Path("notebooks").glob(f"{i:02}_*.ipynb")))
