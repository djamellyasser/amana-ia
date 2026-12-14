import json
from collections import defaultdict

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from diagnostics import FOCUS
from store import FINAL, OUT, ROOT, bundle, get, js, record, valid, write
from worker import ALL, BASE, HYBRIDS, NEURAL, PRES, payload


def tables():
    merged = defaultdict(list)
    for n in ALL:
        if valid(n):
            for k, rows in payload(n)["tables"].items():
                merged[k].extend(dict(x, experiment=n) for x in rows)
    frames = {k: pd.DataFrame(v) for k, v in merged.items()}
    return frames


def differences(df):
    reference = pd.read_csv(ROOT / "results/phase3/comparison/overall_metrics.csv")
    old = reference.query("scope=='all' and dataset=='reporting'").set_index(
        "experiment"
    )
    rows = []
    if df.empty:
        return pd.DataFrame()
    for x in df.query("scope=='all' and dataset=='reporting'").itertuples():
        if x.experiment not in old.index:
            continue
        ref = old.loc[x.experiment]
        rows.append(
            dict(
                experiment=x.experiment,
                measured=x.micro_f1,
                historical=ref.micro_f1,
                delta=x.micro_f1 - ref.micro_f1,
                identical_counts=all(
                    getattr(x, k) == ref[k]
                    for k in ["tp", "fp", "fn", "negative_fp", "documents_with_fn"]
                ),
            )
        )
    return pd.DataFrame(rows)


def numeric_check(df):
    out = []
    if df.empty:
        return pd.DataFrame()
    for dataset, x in df.groupby("dataset"):
        for label, group in x.groupby("label"):
            if label not in ["NIN", "NIF", "RIP", "RIB", "CCP", "CARD_NUMBER"]:
                continue
            base = group[group.experiment == "E2"]
            if base.empty:
                continue
            for r in group[group.experiment.isin(HYBRIDS)].itertuples():
                out.append(
                    dict(
                        dataset=dataset,
                        experiment=r.experiment,
                        label=label,
                        gold=r.gold,
                        tp_delta=r.tp - int(base.tp.iloc[0]),
                        fp_delta=r.fp - int(base.fp.iloc[0]),
                    )
                )
    return pd.DataFrame(out)


def dataframes():
    frames = tables()
    for k in [
        "overall_metrics",
        "per_entity_metrics",
        "per_language_metrics",
        "generalization_metrics",
        "financial_metrics",
        "runtime_metrics",
        "threshold_metrics",
        "per_document_metrics",
    ]:
        frames.setdefault(k, pd.DataFrame(columns=["experiment", "dataset", "status"]))
    frames["baseline_comparison"] = differences(frames["overall_metrics"])
    frames["identifier_check"] = numeric_check(frames["per_entity_metrics"])
    overall = frames["overall_metrics"]
    if len(overall):
        ab = overall[overall.scope == "all"].copy()
        ab["components"] = [
            ", ".join(payload(n)["info"]["components"]) if n in HYBRIDS else n
            for n in ab.experiment
        ]
        frames["ablation_results"] = ab
        f = frames["per_entity_metrics"]
        frames["financial_focus"] = f[f.label.isin(FOCUS)]
    else:
        frames["ablation_results"] = overall.copy()
    return frames


def figures(frames):
    folder = OUT / "figures"
    folder.mkdir(exist_ok=True)
    produced = []
    colors = ["#165982", "#008673", "#c26323", "#915891"]
    plt.rcParams.update(
        {
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "font.size": 10,
        }
    )

    def end(fig, key, title):
        fig.suptitle(title, fontsize=14, fontweight="bold")
        fig.tight_layout()
        for ext in ["png", "pdf"]:
            path = folder / (key + "." + ext)
            fig.savefig(path, dpi=300, bbox_inches="tight")
            produced.append(path)
        plt.close(fig)

    def bar(df, k, title):
        if df.empty:
            return
        fig, ax = plt.subplots(figsize=(max(8, len(df) * 0.72), 4.9))
        (df * 100).plot.bar(ax=ax, color=colors, rot=30, width=0.78)
        ax.set_ylim(min(0, np.nanmin(df.values) * 105), 105)
        ax.grid(axis="y", alpha=0.18)
        ax.set_ylabel("Percent or percentage points")
        ax.set_xlabel("")
        ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.2))
        end(fig, k, title)

    def heat(df, k, title):
        fig, ax = plt.subplots(
            figsize=(max(8, 0.78 * len(df.columns)), max(4, 0.39 * len(df) + 1.5))
        )
        ax.imshow(df, vmin=0, vmax=1, cmap="YlGnBu", aspect="auto")
        ax.set_xticks(range(len(df.columns)), df.columns, rotation=35)
        ax.set_yticks(range(len(df)), df.index)
        for (i, j), v in np.ndenumerate(df.to_numpy()):
            ax.text(
                j,
                i,
                "–" if np.isnan(v) else f"{v * 100:.1f}",
                ha="center",
                va="center",
                fontsize=8,
                color="white" if v > 0.58 else "#153448",
            )
        end(fig, k, title)

    def report(k):
        d = frames[k]
        return d[d.dataset == "reporting"]

    if frames["overall_metrics"].empty:
        return []
    summary = report("overall_metrics").query("scope=='all'").set_index("experiment")
    bar(
        summary[["precision", "recall", "micro_f1"]],
        "overall",
        "Reporting · strict full-schema comparison",
    )
    bar(
        summary[["missed_rate"]],
        "misses",
        "Reporting · positives with at least one missed entity",
    )
    bar(
        frames["ablation_results"].pivot(
            index="experiment", columns="dataset", values="micro_f1"
        ),
        "ablation",
        "Full-schema micro F1 · cohorts kept separate",
    )
    ent = report("per_entity_metrics").pivot(
        index="label", columns="experiment", values="recall"
    )
    heat(ent, "entities", "Reporting · recall by label (%)")
    heat(
        ent.loc[sorted(FOCUS)],
        "financial",
        "Reporting · financial and boundary-sensitive labels (%)",
    )
    heat(
        report("per_language_metrics")
        .query("scope=='all'")
        .pivot(index="language", columns="experiment", values="micro_f1"),
        "languages",
        "Reporting · micro F1 by language (%)",
    )
    g = report("generalization_metrics")
    bar(
        g[g.group == "PERSON"].set_index("experiment")[["seen", "unseen"]],
        "person",
        "Reporting · PERSON recall by exposure",
    )
    bar(
        g[g.group == "all"].set_index("experiment")[["value_gap", "context_gap"]],
        "gaps",
        "Reporting · signed recall gaps (points)",
    )
    d = summary.join(report("runtime_metrics").set_index("experiment"), rsuffix="_rt")
    for key, x, y, title in [
        ("precision_recall", "recall", "precision", "Precision versus recall"),
        ("latency", "mean_ms", "recall", "Amortized latency (ms) versus recall"),
        ("gpu", "peak_vram_mib", "micro_f1", "Peak allocated GPU MiB versus micro F1"),
    ]:
        sub = d if key == "precision_recall" else d[d.timing != "fusion only"]
        sub = sub.dropna(subset=[x, y])
        if sub.empty:
            continue
        fig, ax = plt.subplots(figsize=(10, 5))
        for i, (n, row) in enumerate(sub.iterrows()):
            ax.scatter(row[x], row[y], color=colors[i % 4], s=50)
            ax.annotate(
                n,
                (row[x], row[y]),
                xytext=(4, 5 if i % 2 else -12),
                textcoords="offset points",
                fontsize=8,
            )
        ax.margins(x=0.15, y=0.2)
        ax.set(xlabel=x, ylabel=y)
        ax.grid(alpha=0.2)
        end(fig, key, "Reporting · " + title)
    sweep = frames["threshold_metrics"]
    sweep = sweep[sweep.experiment.str.startswith("E6")]
    if len(sweep):
        fig, axes = plt.subplots(2, 3, figsize=(12, 6))
        for ax, k in zip(
            axes.flat, ["precision", "recall", "f1", "fpr", "unseen_recall"]
        ):
            sweep.pivot(index="threshold", columns="experiment", values=k).plot(
                ax=ax, marker="o", color=colors, legend=False
            )
            ax.set_title(k)
        axes.flat[-1].axis("off")
        axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(), loc="center")
        end(fig, "threshold", "GLiNER · calibration only")
    return produced


def reports(f):
    files = []

    def emit(key, body):
        path = OUT / "reports" / (key + ".md")
        write(path, (body + "\n").encode("utf8"))
        files.append(path)

    def fmt(x):
        return "undefined" if pd.isna(x) else f"{x:.3f}"

    overview = f["ablation_results"]

    def lines(names):
        result = []
        for n in names:
            r = record(n)
            result.append("### " + n + " · " + r["status"] + "\n")
            if not valid(n):
                result.append(r.get("reason", "No verified checkpoint"))
                continue
            payload_n = payload(n)
            result.append(
                "Unsupported labels include " + ", ".join(payload_n["unsupported"])
                if payload_n["unsupported"]
                else "All 18 labels are declared."
            )
            result.append(
                "Backend metadata\n\n```json\n"
                + json.dumps(payload_n["info"], ensure_ascii=False, indent=2)
                + "\n```"
            )
            if payload_n["choice"]:
                result.append(
                    "Calibration choice\n\n```json\n"
                    + json.dumps(payload_n["choice"], indent=2)
                    + "\n```"
                )
            for row in overview[overview.experiment == n].itertuples():
                result.append(
                    f"{row.dataset} · strict TP/FP/FN {row.tp}/{row.fp}/{row.fn}, micro F1 {fmt(row.micro_f1)}, recall {fmt(row.recall)} on {row.gold} gold spans, negative alarms {row.negative_fp}/{row.negative_docs}, positives with misses {row.documents_with_fn}/{row.positive_docs}."
                )
        return "\n\n".join(result)

    emit(
        "presidio_report",
        "# Presidio controls\n\nE5a applies English by default. E5b applies French uniformly. No Arabic or Darija backend is implied.\n\n"
        + lines(PRES),
    )
    emit(
        "gliner_report",
        "# GLiNER\n\nThree prompt variants, six calibration thresholds. Unmapped bank account candidates are dropped before scoring. Label inventories differ across variants.\n\n"
        + lines(["E6A", "E6B", "E6M"]),
    )
    emit(
        "xlmr_report",
        "# Multilingual BIO heads\n\nOnly PER and LOC map to this schema. Overlapping tokenizer windows retain central offsets.\n\n"
        + lines(["E7", "E7d"]),
    )
    checks = f["identifier_check"]
    check = (
        "No paired runs."
        if checks.empty
        else f"{sum((checks.tp_delta < 0) | (checks.fp_delta > 0))} regressions among {len(checks)} cohort/system/identifier comparisons against E2."
    )
    emit(
        "hybrid_report",
        "# Cached fusion\n\n"
        + check
        + " Regex outranks neural spans, then dictionary and cues. Same-priority overlaps prefer length. Hybrid timing measures merging only. Component means are summed separately as estimates.\n\n"
        + lines(HYBRIDS),
    )
    selection = "No eligible neural model completed calibration and evaluation."
    choices = [payload(n)["choice"] for n in NEURAL if valid(n)]
    if choices:
        from src.phase3.optional import select

        selection = (
            "Neural selection from calibration only · " + select(choices)["experiment"]
        )
    emit(
        "model_selection",
        "# Selection\n\n"
        + selection
        + ". Score = 0.5 unseen-name recall + 0.3 recall + 0.2 precision − 0.25 negative FPR. Reporting is held apart from selection. Challenge results are provisional.\n\n"
        + lines(BASE),
    )
    financial = [
        "# Financial errors",
        "Primary scores require exact span and type. Secondary one-to-one money matching prefers exact boundaries then largest overlap. Wrong role, number and unit flags may coexist. Unit comparison distinguishes dinars and centimes. A missing currency is counted only for an overlapping prediction. Context is a field-format proxy.",
    ]
    ar = [
        "# أمان AI — نتائج التشغيل",
        "التقييم الأساسي يطابق الفئة والحدود حرفيا. جرى اختيار الإعدادات من المعايرة وحدها. لا تثبت نتائج الكشف جودة إخفاء البيانات. مجموعة التحدي مؤقتة ولم يراجعها بشر.",
    ]
    for n in ALL:
        ar.append(
            n
            + " — "
            + {
                "completed": "مكتمل",
                "skipped": "متجاوز لغياب متطلب أو لعدم التشغيل",
                "failed": "تعذر التنفيذ",
            }[record(n)["status"]]
        )
    if len(overview):
        for r in overview.itertuples():
            ar.append(
                f"{r.experiment} في {'التقرير' if r.dataset == 'reporting' else 'التحدي'} — اكتشف {r.tp} من {r.gold}، وبلغت درجة F1 المجمعة {fmt(r.micro_f1)}. فاتته معلومة في {r.documents_with_fn} من {r.positive_docs} وثيقة إيجابية وأطلق إنذارات في {r.negative_fp} من {r.negative_docs} وثيقة سلبية."
            )
        for r in f["financial_metrics"].query("dimension=='all'").itertuples():
            financial.append(
                f"{r.experiment} · {r.dataset} · strict {r.strict_tp}/{r.gold}, exact boundary {r.exact_boundary}/{r.gold}, wrong role {r.incorrect_role}/{r.overlap} overlaps, same number with boundary error {r.same_number_wrong_boundary}, missing unit {r.missing_currency}, wrong unit {r.wrong_currency}, complete misses {r.complete_failure}."
            )
        best = (
            overview[overview.dataset == "reporting"]
            .sort_values("recall", ascending=False)
            .iloc[0]
        )
        evidence = f"The highest observed reporting recall is {fmt(best.recall)} for {best.experiment} ({best.tp}/{best.gold}). It still has {best.documents_with_fn} positive documents with misses out of {best.positive_docs}."
        ar.append(
            f"أعلى استرجاع مقاس في قسم التقرير هو {fmt(best.recall)} للنظام {best.experiment}. يلزم فحص الأخطاء حسب النوع واللغة قبل قرار الضبط الدقيق."
        )
    else:
        evidence = "No reporting evidence is available."
    emit("financial_error_analysis", "\n\n".join(financial))
    emit(
        "fine_tuning_decision",
        "# Training decision\n\n"
        + evidence
        + " No training ran. Review unseen-name errors and financial boundaries on human-reviewed data before deciding on adaptation.",
    )
    emit("summary_ar", "\n\n".join(ar))
    return files


def export(environment):
    f = dataframes()
    extra = []
    for key, df in f.items():
        path = OUT / "results" / (key + ".csv")
        write(path, df.to_csv(index=False).encode("utf8"))
        extra.append(path)
    for folder, filename, content in [
        ("environment", "runtime.json", environment),
        ("configs", "export_manifest.json", get(ROOT / "export_manifest.json")),
        ("configs", "kaggle.json", get(ROOT / "configs/kaggle.json")),
    ]:
        path = OUT / folder / filename
        js(path, content)
        extra.append(path)
    extra += reports(f)
    try:
        extra += figures(f)
    except Exception as ex:
        print("Figure export failed", type(ex).__name__, str(ex)[:150])
        path = OUT / "environment/figure_error.txt"
        write(path, str(type(ex)).encode())
        extra.append(path)
    bundle(ALL, extra)
    print("Verified checkpoint set packaged at", FINAL, FINAL.stat().st_size, "bytes")
    return FINAL
