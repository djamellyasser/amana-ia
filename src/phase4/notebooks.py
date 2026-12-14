"""Run analysis notebooks with IPython in process, without network ports."""

from pathlib import Path

import nbformat as nb
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook, new_output

specs = [
    (
        "Fusion_Audit",
        "Reconcile each post-threshold neural span with its final disposition. Raw pre-mapping counts are unavailable.",
        """f=read('candidate_flow')
assert (f.E6B==f.source_policy+f.duplicate+f.conflict+f.overlap+f.retained).all()
print(f.query("dataset=='reporting' and experiment=='E10a' and mapped>0").drop(columns=['raw_pre_mapping','dataset','experiment']).to_string(index=False))""",
        """print(f.groupby(['dataset','experiment'])[['source_policy','delta_tp','delta_fp']].sum())""",
        "15_flow",
    ),
    (
        "Full_Label_Fusion",
        "Compare the reopened gate and source priorities. E11 uses the calibration winner.",
        """x=read('threshold_search')
print(x.query("fold=='all' and experiment.str.startswith('E11')",engine='python')[['experiment','precision','recall','f1','objective']])""",
        """a=read('ablation_results').query("experiment in ['E10a','E11a','E11']")
print(a[['dataset','experiment','fp','fn','f1','fpr']].round(4))""",
        "02_precision_recall",
    ),
    (
        "Threshold_Optimization",
        "Inspect one-label sweeps and template-disjoint calibration folds. Each trial includes competing sources.",
        """s=read('threshold_search')
x=s.query("fold=='all' and experiment=='sweep'")
assert x.groupby('label').size().eq(16).all()
print(x.loc[x.groupby('label').label_f1.idxmax(),['label','threshold','label_f1']])""",
        """print(s[s.experiment.str.startswith('heldout')].groupby('experiment')[['f1','f2','miss','fpr']].mean())""",
        "07_thresholds",
    ),
    (
        "Financial_Span_Detection",
        "Collapse the four roles into MONEY for boundary scoring only. Currency inclusion is conditional on overlap.",
        """x=read('money_metrics')
assert (x.gold==x.tp+x.fn).all()
print(x.drop(columns=['normalization_accuracy']).round(4).to_string(index=False))""",
        """print(read('financial_metrics').query("experiment in ['E10a','E15']").loc[:,['experiment','dataset','tp','fn','recall']])""",
        "05_financial",
    ),
    (
        "Financial_Role_Classification",
        "Compare masked-context classifiers and separate oracle accuracy from end-to-end F1.",
        """print(read('role_search').pivot(index='model',columns='window',values='f1'))""",
        """x=read('role_metrics')
print(x.query("language=='all' and label in ['macro avg','micro']")[['dataset','model','task','accuracy','f1-score','f1']].round(4).to_string(index=False))""",
        "06_roles",
    ),
    (
        "Structured_Identifier_Improvement",
        "Separate permissive shape detection from contextual validation. An account shape can propose two labels.",
        """x=read('format_metrics')
print(x.query("dataset=='reporting'").pivot(index='label',columns='stage',values=['tp','fp','fn']))""",
        """print(x.query("dataset=='challenge' and label=='CARD_NUMBER'"))
assert x.checksum.isna().all()""",
        "03_entities",
    ),
    (
        "Adaptive_Hybrid_Detection",
        "Recheck the calibration decision and compare cached replay with precomputed components.",
        """s=read('selection')
print(s.round(4).to_string(index=False))
print('Selected',s[s.fpr<=.1].nlargest(1,'objective').variant.iloc[0])""",
        """d=read('ablation_results').set_index(['experiment','dataset'])
assert d.loc['E15',['tp','fp','fn']].equals(d.loc['E15_replay',['tp','fp','fn']])
print(read('runtime_metrics').query("experiment=='E15_replay'")[['dataset','mean_ms','p95_ms','review_items']])""",
        "08_rejections",
    ),
    (
        "Phase4_Comparative_Results",
        "Development diagnostics only. Document resampling captures sampling variability within each cohort.",
        """s=read('ablation_results')
print(s.pivot(index='experiment',columns='dataset',values='f1').round(4))""",
        """print(read('bootstrap').round(4))
print(s.query("experiment=='E15'")[['dataset','missed','positive','uncovered','partial','wrong type']])""",
        "11_ablation",
    ),
]
setup = """import pandas as pd
from pathlib import Path
from IPython.display import Image,display
root=Path('results/phase4')
if not root.exists():root=Path('..')/root
def read(name):return pd.read_csv(root/(name+'.csv'))
"""


def main():
    for i, (name, intro, x, y, fig) in enumerate(specs, 15):
        path = Path("notebooks") / f"{i}_{name}.ipynb"
        book = new_notebook(
            cells=[
                new_markdown_cell("# " + name.replace("_", " ") + "\n\n" + intro),
                new_code_cell(setup + x),
                new_code_cell(y),
                new_code_cell(
                    f"display(Image(filename=str(root/'figures/{fig}.png'),width=850))"
                ),
            ]
        )
        shell = InteractiveShell.instance()
        for j, c in enumerate(book.cells[1:], 1):
            with capture_output() as cap:
                result = shell.run_cell(c.source, store_history=False)
            result.raise_error()
            c.execution_count = j
            if cap.stdout:
                c.outputs.append(new_output("stream", name="stdout", text=cap.stdout))
            for o in cap.outputs:
                c.outputs.append(
                    new_output("display_data", data=o.data, metadata=o.metadata)
                )
            assert c.outputs and not cap.stderr, cap.stderr
        nb.validate(book)
        nb.write(book, path)
        InteractiveShell.clear_instance()
        print(path)


if __name__ == "__main__":
    main()
