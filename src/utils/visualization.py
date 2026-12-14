import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.data.loader import ROOT, SPLITS


def figures(t, d):
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titleweight": "bold",
            "axes.axisbelow": True,
        }
    )
    colors = ["#145579", "#009981"]

    def finish(fig, name, title):
        fig.suptitle(title, weight="bold", fontsize=15)
        fig.tight_layout()
        fig.savefig(ROOT / "reports/figures" / f"{name}.png", dpi=300)
        plt.close(fig)

    for key, title in [
        ("language", "Language variant"),
        ("topic", "Document type"),
        ("entity", "Share of mentions (%)"),
        ("diversity", "Unique values per mention"),
        ("polarity", "Annotation presence"),
    ]:
        fig, ax = plt.subplots(figsize=(9, 7 if key in ("entity", "diversity") else 4))
        if key in ("entity", "diversity"):
            f = (
                t["entity"]
                .pivot(
                    index="label",
                    columns="split",
                    values="percent" if key == "entity" else key,
                )
                .sort_values("train")
            )
            kind = "barh"
        else:
            f = (
                t["general"]
                .set_index("split")
                .assign(positive=lambda x: x.documents - x.negative)[
                    ["negative", "positive"]
                ]
                .T
                if key == "polarity"
                else t[key].pivot(index=key, columns="split", values="documents")
            )
            kind = "bar"
            ax.set_ylabel("Documents")
        f[list(SPLITS)].plot(kind=kind, ax=ax, color=colors, rot=0)
        if key == "language":
            names = {
                "ar": "الفصحى",
                "dz": "الدارجة",
                "arabizi": "Arabizi",
                "fr": "French",
                "mixed": "Mixed",
            }
            ax.set_xticks(range(len(f)), [names[x] for x in f.index])
        ax.grid(alpha=0.18)
        finish(fig, key, title)
    for name, title in [
        ("entity_language", "Mentions by language"),
        ("cooccurrence", "Documents containing both labels"),
    ]:
        fig, axes = plt.subplots(1, 2, figsize=(16, 8))
        for ax, split in zip(axes, SPLITS):
            f = t[name].query("split==@split").drop(columns="split").set_index("label")
            im = ax.imshow(f, cmap="YlGnBu", aspect="auto")
            ax.set_xticks(range(len(f.columns)), f.columns, rotation=90)
            ax.set_yticks(range(len(f)), f.index)
            ax.set_title(split)
            fig.colorbar(im, ax=ax, shrink=0.75)
        finish(fig, name, title)
    for key, title in [
        ("chars", "Characters per document"),
        ("words", "Whitespace words per document"),
        ("entities", "Mentions per document"),
        ("box", "Character length by language"),
    ]:
        fig, axes = plt.subplots(1, 2, figsize=(11, 4))
        for ax, split, color in zip(axes, SPLITS, colors):
            f = d[d.split == split]
            if key == "box":
                groups = f.groupby("language").chars
                ax.boxplot(
                    [v for _, v in groups],
                    tick_labels=list(groups.groups),
                    showfliers=False,
                    medianprops={"color": color},
                )
            else:
                ax.hist(
                    f[key],
                    bins=range(int(d.entities.max()) + 2) if key == "entities" else 35,
                    color=color,
                )
                ax.set_ylabel("Documents")
            ax.set_title(split)
        finish(fig, key, title)
