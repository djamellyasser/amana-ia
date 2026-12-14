import matplotlib
import pandas as pd

from .data import OUT

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FIG = OUT / "figures"
C = OUT / "comparison"


def table(name, cohort="reporting"):
    t = pd.read_csv(C / f"{name}.csv")
    return t[t.dataset == cohort] if cohort else t


def render():
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titleweight": "bold",
            "axes.axisbelow": True,
        }
    )
    colors = ["#155476", "#099481", "#db8133", "#8758a4"]

    def finish(fig, name, title):
        fig.suptitle(title, weight="bold", fontsize=14)
        fig.tight_layout()
        for ext in ("png", "pdf"):
            fig.savefig(FIG / f"{name}.{ext}", dpi=300, bbox_inches="tight")
        plt.close(fig)

    def bars(df, name, title):
        fig, ax = plt.subplots(figsize=(9, 4.7))
        (df * 100).plot.bar(ax=ax, rot=0, color=colors, width=0.76)
        ax.set_ylim(0, 105 if df.max().max() > 0.3 else max(2, df.max().max() * 120))
        ax.set_ylabel("Percent")
        ax.grid(axis="y", alpha=0.2)
        ax.set_xlabel("")
        ax.legend(
            loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=4, frameon=False
        )
        finish(fig, name, title)

    totals = table("overall_metrics").query("scope=='all'").set_index("experiment")
    totals = totals.join(
        table("latency_metrics").set_index("experiment"), rsuffix="_runtime"
    )
    bars(
        totals[["precision", "recall", "micro_f1"]],
        "comparison",
        "Reporting cohort · strict full-schema scores",
    )
    bars(totals[["negative_fpr"]], "negative", "Negative documents with any detection")
    bars(
        totals[["missed_rate"]],
        "missed",
        "Positive documents with at least one strict miss",
    )
    strata = table("generalization_metrics")
    pooled = strata.query("group=='all'").set_index("experiment")
    bars(pooled[["seen", "unseen"]], "exposure", "Recall by exact training exposure")
    bars(
        pooled[["explicit", "implicit"]], "context", "Recall by field formatting proxy"
    )
    people = strata.query("group=='PERSON'").set_index("experiment")
    bars(
        people[["seen", "unseen", "value_gap"]],
        "person",
        "PERSON recall and signed gap · points",
    )
    bars(
        table("overall_metrics", None)
        .query("scope=='all'")
        .pivot(index="experiment", columns="dataset", values="recall")
        .reindex(totals.index),
        "ablation",
        "Component comparison · full-schema recall",
    )
    for dim, metric in [("entity", "recall"), ("language", "micro_f1")]:
        f = table("per_" + dim + "_metrics")
        if dim == "language":
            f = f[f.scope == "all"]
        m = f.pivot(
            index="label" if dim == "entity" else dim,
            columns="experiment",
            values=metric,
        )[totals.index]
        fig, ax = plt.subplots(figsize=(10, 0.37 * len(m) + 1.7))
        ax.imshow(m, cmap="YlGnBu", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(m.columns)), m.columns)
        ax.set_yticks(range(len(m)), m.index)
        for (i, j), v in np.ndenumerate(m.values):
            ax.text(
                j,
                i,
                f"{v * 100:.1f}",
                ha="center",
                va="center",
                color="white" if v > 0.58 else "#113149",
                fontsize=9,
            )
        finish(fig, dim, dim.title() + " · " + metric.replace("_", " ") + " (%)")
    for name, x, y, unit in [
        ("precision_recall", "recall", "precision", "Recall"),
        ("latency", "mean_ms", "micro_f1", "Mean single document latency (ms)"),
        ("memory", "peak_process_mib", "recall", "Peak process RSS (MiB)"),
    ]:
        fig, ax = plt.subplots(figsize=(9, 4.8))
        for idx, (key, row) in enumerate(totals.iterrows()):
            ax.scatter(
                row[x],
                row[y],
                color=colors[idx % 4],
                s=65,
                edgecolors="white",
                linewidths=0.6,
            )
            ax.annotate(
                key,
                (row[x], row[y]),
                xytext=(6, (-14 if key in ("E3b", "E4", "E2+C") else 7)),
                textcoords="offset points",
                fontsize=9,
            )
        ax.set_xlabel(unit)
        ax.set_ylabel(y.replace("_", " ").title())
        ax.set_ylim(
            (0.87, 1.035)
            if y == "precision" and totals.precision.min() > 0.87
            else (0, 1.08)
        )
        ax.margins(x=0.12)
        ax.grid(alpha=0.2)
        finish(fig, name, "Reporting cohort · " + name.replace("_", " ").title())
    calibration = OUT / "gliner/E6_calibration.csv"
    if calibration.exists():
        df = pd.read_csv(calibration)
        fig, axes = plt.subplots(2, 3, figsize=(12, 6))
        for ax, key in zip(
            axes.flat, ["precision", "recall", "f1", "unseen_recall", "fpr"]
        ):
            df.pivot(index="threshold", columns="prompt", values=key).plot(
                ax=ax, marker="o", color=colors, legend=False
            )
            ax.set_title(key)
        axes.flat[-1].axis("off")
        axes.flat[-1].legend(*axes.flat[0].get_legend_handles_labels(), loc="center")
        finish(fig, "threshold", "GLiNER calibration sensitivity")
