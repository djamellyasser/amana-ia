"""All scales start at zero. Missing cells remain grey."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

from .candidate_audit import R

F = R / "figures"
F.mkdir(exist_ok=True)
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 16,
        "axes.edgecolor": "#b7c7d0",
        "text.color": "#183146",
        "axes.prop_cycle": plt.cycler(
            color=["#135780", "#d06535", "#008579", "#914585", "#9a7501"]
        ),
    }
)


def read(name):
    return pd.read_csv(R / (name + ".csv"))


def save(name, title, ax):
    ax.set_title(title)
    fig = ax.figure
    fig.tight_layout()
    for ext in [".pdf", ".png"]:
        fig.savefig(F / (name + ext), dpi=300, bbox_inches="tight")
    plt.close(fig)


def bar(name, title, df, percent=True):
    ax = df.plot.bar(figsize=(10, 5), rot=25, width=0.78)
    ax.set_xlabel("")
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)
    if percent:
        ax.set_ylim(0, 1)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False)
    ax.title.set_y(1.1)
    ax.set_title(title, loc="left", pad=40)
    ax.figure.tight_layout()
    for ext in [".pdf", ".png"]:
        ax.figure.savefig(F / (name + ext), dpi=300, bbox_inches="tight")
    plt.close(ax.figure)


def heat(name, title, df, percent=True):
    fig, ax = plt.subplots(
        figsize=(max(7, 1.2 * len(df.columns)), max(4, 0.41 * len(df) + 2))
    )
    ax.set_facecolor("#e7e9ec")
    im = ax.imshow(df, cmap="Blues", vmin=0, vmax=1 if percent else None, aspect="auto")
    ax.set_xticks(range(len(df.columns)), df.columns, rotation=28, ha="right")
    ax.set_yticks(range(len(df)), df.index)
    for (i, j), x in __import__("numpy").ndenumerate(df.values):
        ax.text(
            j,
            i,
            "–" if pd.isna(x) else f"{x:.1%}" if percent else f"{int(x)}",
            ha="center",
            va="center",
            fontsize=9,
            color="white" if x > im.norm.vmax * 0.57 else "#123048",
        )
    save(name, title, ax)


def main():
    a = read("ablation_results")
    names = ["E4+C", "E6B", "E8", "E10a", "E11", "E12", "E15a", "E15b", "E15c", "E15"]

    def pairs(d, k):
        return d.pivot(index="experiment", columns="dataset", values=k).loc[names]

    for name, k, title in [
        ("01_f1", "f1", "Strict micro F1"),
        ("09_fp", "fp", "False positives · entity counts"),
        ("12_fpr", "fpr", "Negative documents with a prediction"),
        ("13_missed", "miss", "Positive documents with a strict miss"),
    ]:
        bar(name, title, pairs(a, k), k != "fp")
    bar(
        "05_financial",
        "Strict financial recall",
        pairs(read("financial_metrics"), "recall"),
    )
    heat(
        "02_precision_recall",
        "Precision and recall · full schema",
        pd.concat(
            [
                pairs(a, k).rename(columns=lambda c: c + " " + k)
                for k in ["precision", "recall"]
            ],
            axis=1,
        ),
    )
    for name, tab, k, index in [
        ("03_entities", "per_entity_metrics", "recall", "label"),
        ("04_languages", "per_language_metrics", "f1", "language"),
    ]:
        df = read(tab).pivot(index=index, columns=["dataset", "experiment"], values=k)
        sub = df.reindex(
            columns=pd.MultiIndex.from_product(
                [["reporting", "challenge"], ["E10a", "E11", "E12", "E15"]]
            )
        )
        sub.columns = [s[:4] + " " + n for s, n in sub.columns]
        heat(name, k.capitalize() + " · repo = reporting, chal = challenge", sub)
    df = read("confusion_metrics").query(
        "dataset=='reporting' and model=='E14b' and task=='predicted'"
    )
    heat(
        "06_roles",
        "E14b · reporting · gold rows and predicted columns",
        df.pivot(index="gold", columns="predicted", values="count").fillna(0),
        False,
    )
    df = (
        read("threshold_search")
        .query("fold=='all' and experiment=='sweep'")
        .pivot(index="label", columns="threshold", values="label_f1")
    )
    heat("07_thresholds", "Calibration · label F1 after fusion", df)
    bar(
        "08_rejections",
        "E15 · candidate decisions",
        read("rejections")
        .query("experiment=='E15'")
        .pivot(index="reason", columns="dataset", values="count"),
        False,
    )
    df = read("generalization_metrics").query(
        "dataset=='reporting' and experiment in ['E10a','E15'] and label in ['PERSON','LOCATION','ADDRESS','PROFESSION']"
    )
    heat(
        "10_seen",
        "Reporting · recall by training surface form",
        df.pivot(index="label", columns=["experiment", "stratum"], values="recall"),
    )
    df = a[a.experiment.str.startswith("without_") | (a.experiment == "E15")]
    bar(
        "11_ablation",
        "E15 · strict F1 after component removal",
        df.pivot(index="experiment", columns="dataset", values="f1").rename(
            index=lambda x: x.replace("without_", "− ").replace("_normalized", "")
        ),
        True,
    )
    gap = pairs(a, "f1")
    ax = (100 * (gap.reporting - gap.challenge)).plot.bar(figsize=(9, 4), rot=20)
    ax.axhline(0, color="black", lw=0.7)
    ax.set_xlabel("")
    save("14_gap", "Reporting minus challenge · micro F1 in percentage points", ax)
    df = (
        read("candidate_flow")
        .query("experiment=='E10a' and dataset=='reporting' and mapped>0")
        .set_index("label")
    )
    heat(
        "15_flow",
        "E10a · reporting · GLiNER candidates by stage",
        df[
            [
                "mapped",
                "threshold_accepted",
                "E6B",
                "fusion_input",
                "retained",
                "correct",
            ]
        ],
        False,
    )


if __name__ == "__main__":
    main()
