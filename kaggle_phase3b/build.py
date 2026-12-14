"""Build an allowlisted archive from the project root. Does not scan data directories."""

import json
import zipfile
from pathlib import Path

from verify_package import DATA_COUNTS, INPUT, MANIFEST, digest, inspect_input

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def pack():
    sources = [
        "schema.json",
        "configs/regex_patterns.json",
        "configs/phase3.json",
        "src/__init__.py",
    ]
    for section, mods in dict(
        data="loader validation",
        detection="base dictionary_detector entity_fusion gliner_detector hybrid_ai_detector hybrid_dictionary_detector presidio_detector regex_detector xlmr_detector",
        evaluation="metrics error_analysis",
        v2="benchmark common",
        phase3="benchmark data cues optional",
    ).items():
        sources.extend(
            "src/" + section + "/" + k + ".py" for k in ["__init__", *mods.split()]
        )
    sources += [
        "results/phase3/partitions/" + k
        for k in ["calibration.txt", "reporting.txt", "manifest.json"]
    ]
    sources += [
        "results/phase3/comparison/" + k + ".csv"
        for k in "overall_metrics per_entity_metrics per_language_metrics generalization_metrics latency_metrics ablation_results".split()
    ]
    contents = {name: (ROOT / name).read_bytes() for name in [*sources, *DATA_COUNTS]}
    for path in [
        HERE / "verify_package.py",
        HERE / "requirements_kaggle.txt",
        *sorted((HERE / "portable").glob("*.py")),
    ]:
        if path.name != "__init__.py":
            contents[path.name] = path.read_bytes()
    cfg = json.loads(contents["configs/phase3.json"])
    cfg.update(device="auto", batch=4, schema=list(json.loads(contents["schema.json"])))
    cfg["prompts"]["expanded"] = {
        **cfg["prompts"]["semantic"],
        "phone number": "PHONE",
        "email address": "EMAIL",
        "date of birth": "DATE_OF_BIRTH",
        "age": "AGE",
        "bank account number": None,
        "credit card number": "CARD_NUMBER",
        "salary": "SALARY",
        "loan amount": "LOAN_AMOUNT",
        "account balance": "BALANCE",
        "transaction amount": "TRANSACTION_AMOUNT",
    }
    contents["configs/kaggle.json"] = json.dumps(
        cfg, indent=2, ensure_ascii=False
    ).encode()
    manifest = {
        "format": 1,
        "seed": 42,
        "files": {
            k: {
                "bytes": len(v),
                "sha256": digest(v),
                **({"rows": len(v.splitlines())} if k in DATA_COUNTS else {}),
            }
            for k, v in contents.items()
        },
    }
    contents[MANIFEST] = json.dumps(manifest, indent=2, sort_keys=True).encode()
    (HERE / MANIFEST).write_bytes(contents[MANIFEST])
    with zipfile.ZipFile(HERE / INPUT, "w") as z:
        for k, v in contents.items():
            z.writestr(
                zipfile.ZipInfo(k, date_time=(2026, 1, 1, 0, 0, 0)),
                v,
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=6,
            )
    inspect_input(HERE / INPUT, digest(contents[MANIFEST]))
    print(len(contents), "entries verified")


if __name__ == "__main__":
    pack()
