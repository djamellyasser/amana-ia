import json

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .benchmark import combine
from .challenge import challenge
from .common import CHALLENGE, RESULT
from .generate import generate


def chart(df, name, title, ylabel, percent=True):
    (RESULT / "figures").mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(9, 4.7))
    colors = ["#184E70", "#239387", "#DC8B40", "#8261AD", "#AB4659"]
    (df * 100 if percent else df).plot.bar(ax=ax, color=colors, rot=0, width=0.76)
    ax.set_title(title, loc="left", weight="bold", pad=16)
    ax.spines[["right", "top", "left"]].set_visible(False)
    ax.grid(axis="y", alpha=0.23)
    ax.set_axisbelow(True)
    ax.set_ylabel(ylabel)
    ax.set_xlabel("")
    if percent:
        ax.set_ylim(0, 105)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=5, frameon=False)
    fig.tight_layout()
    fig.savefig(RESULT / "figures" / f"{name}.png", dpi=300)
    plt.close(fig)


def release():
    summary = generate()
    path = CHALLENGE / "challenge_statistics.json"
    ch = json.loads(path.read_text("utf8")) if path.exists() else challenge()
    styles = pd.DataFrame({s: v["styles"] for s, v in summary["splits"].items()})
    chart(
        styles / styles.sum(),
        "04",
        "Planned styles realized in each split",
        "Share of messages (%)",
    )
    return summary, ch


def quality_chart(frame):
    sample = frame.set_index("metric").loc[
        [
            "person_unseen",
            "cue_accuracy",
            "length_auc",
            "questions_auc",
            "combined_auc",
        ],
        ["V1", "V2"],
    ]
    sample.index = [
        "Unseen names",
        "Cue accuracy",
        "Length AUC",
        "Question AUC",
        "Combined AUC",
    ]
    chart(sample, "05", "Exposure and artifact diagnostics", "Percent or AUC × 100")


def model_chart(data, name):
    df = data["overall_metrics"]
    scope = "supported" if name == "06" else "all"
    chart(
        df[df.scope == scope].pivot(
            index="dataset", columns="experiment", values="micro_f1"
        ),
        name,
        "Dictionary coverage · four classes"
        if name == "06"
        else "Context and fusion · full schema",
        "Strict micro F1 (%)",
    )


def generalization():
    out = combine()
    f = out["strata"]
    sub = f[(f.experiment == "E4") & (f.group == "all")].set_index("dataset")
    chart(
        sub[["seen", "unseen", "explicit", "implicit"]],
        "08",
        "Hybrid recall by value exposure and cue style",
        "Recall (%)",
    )
    return out
