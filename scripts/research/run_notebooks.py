"""Execute trusted project notebooks locally without opening kernel sockets."""

import os
import tempfile
from pathlib import Path

import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output


def run(path):
    nb = nbformat.read(path, as_version=4)
    from traitlets.config import Config

    cfg = Config()
    cfg.HistoryManager.enabled = False
    shell = InteractiveShell.instance(config=cfg)
    shell.reset(new_session=True)
    for i, cell in enumerate((c for c in nb.cells if c.cell_type == "code"), 1):
        with capture_output() as captured:
            result = shell.run_cell(cell.source, store_history=False)
        result.raise_error()
        cell.execution_count = i
        cell.outputs = []
        for name in ["stdout", "stderr"]:
            stream = getattr(captured, name)
            if stream:
                cell.outputs.append(
                    nbformat.v4.new_output("stream", name=name, text=stream)
                )
        for obj in captured.outputs:
            cell.outputs.append(
                nbformat.v4.new_output(
                    "display_data", data=obj.data, metadata=obj.metadata
                )
            )
        print(path.stem, i, len(cell.outputs), flush=True)
    nbformat.validate(nb)
    nbformat.write(nb, path)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parents[2])
    with tempfile.TemporaryDirectory() as cache:
        os.environ["MPLCONFIGDIR"] = cache
        os.environ["IPYTHONDIR"] = cache
        for path in sorted(Path("notebooks").glob("0[123]_*.ipynb")):
            run(path)
