from pathlib import Path
import nbformat as nb
from verify_package import INPUT,MANIFEST,digest
HERE=Path(__file__).resolve().parent
def make():
    doc=nb.v4.new_notebook(metadata=dict(kernelspec=dict(name='python3',language='python',display_name='Python 3'),language_info={'name':'python'}))
    def md(s):doc.cells.append(nb.v4.new_markdown_cell(s))
    def code(s):
        compile(s,'cell','exec')
        doc.cells.append(nb.v4.new_code_cell(s))
    md("""# AmanAI | Phase 3B · Multilingual PII benchmark
## 0 · Project overview

**C4 · Data Protection Before AI Use.** Can pretrained span models find novel Algerian names and improve the frozen CPU controls? How much do dictionaries and financial context contribute? The corpus consists of fictional banking messages in French, Arabic, Darija, Arabizi and mixed text.

Run all cells in order. Attach the private input dataset and optionally a previous results archive. Internet is needed only for public dependencies and model assets. A GPU is preferred. No document is sent to a hosted inference service. Only text enters detectors. The fixed 1,000-row calibration set is the only selection source. Report on the other 4,000 development rows. The 500-message challenge is provisional and diagnostic. Neither final test split is packaged.

E2, E4 and E4+C are historical controls. C is a training-derived context lexicon. E5–E10b run below, one model process at a time. Missing workers remain unscored. This notebook measures detection, not protection after substitution.""")
    md("## 1 · Inspect this runtime\nRecord the current hardware and software before changing dependency paths. CPU fallback is slower.")
    code("""import os, sys, platform, shutil, subprocess, json, tempfile, importlib.metadata as packages
from pathlib import Path
from IPython.display import display, Image, FileLink
WORK=Path(os.getenv('AMAN_WORK','/kaggle/working'))
INPUTS=Path(os.getenv('AMAN_INPUT','/kaggle/input'))
WORK.mkdir(parents=True,exist_ok=True)
os.environ.update(AMAN_INPUT=str(INPUTS), AMAN_OUTPUT=str(WORK/'amanai_results'), HF_HUB_DISABLE_TELEMETRY='1', TOKENIZERS_PARALLELISM='false')
VALIDATION=os.getenv('AMAN_VALIDATE_ONLY')=='1'
runtime=dict(python=sys.version, cpu_count=os.cpu_count(), disk_free_gib=round(shutil.disk_usage(WORK).free/2**30,2))
try:
    import psutil
    runtime['available_ram_gib']=round(psutil.virtual_memory().available/2**30,2)
except ImportError:
    runtime['available_ram_gib']=None
try:
    import torch
    runtime.update(torch=str(torch.__version__),cuda=torch.version.cuda,gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
                   gpu_gib=round(torch.cuda.get_device_properties(0).total_memory/2**30,2) if torch.cuda.is_available() else None)
except Exception as e:
    runtime['torch_error']=type(e).__name__
print(json.dumps(runtime,indent=2))
print('Local validation mode' if VALIDATION else 'Benchmark mode')""")
    md("""## 2 · Resolve dependencies
Keep Kaggle's PyTorch build. Isolate Hugging Face and Presidio workers from each other with system-site virtual environments. Only missing or incompatible requirements are resolved. The spaCy models are public downloads. A failed optional install does not prevent CPU scoring. Check the version summary and error tail below.""")
    code("DEPS="+repr((HERE/'requirements_kaggle.txt').read_text())+"""
import venv, importlib
from packaging.requirements import Requirement
groups={}
for line in DEPS.splitlines():
    if line.startswith('# '):
        group=line[2:]
        groups[group]=[]
    elif line.strip():groups[group].append(line)
ENVROOT=Path(tempfile.mkdtemp(prefix='amanai-libs-'))
def run_setup(cmd):
    proc=subprocess.run([str(x) for x in cmd],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if proc.returncode:
        print('Dependency step failed',cmd[-1], 'exit',proc.returncode)
        print('\\n'.join(s[:200] for s in proc.stdout.splitlines()[-6:] if '://' not in s))
    return proc.returncode==0
def missing(spec):
    req=Requirement(spec)
    try:return not req.specifier.contains(packages.version(req.name),prereleases=True)
    except packages.PackageNotFoundError:return True
def install(group):
    deps=groups[group]
    if group=='core':
        needed=[p for p in deps if missing(p)]
        if needed and not VALIDATION:
            run_setup([sys.executable,'-m','pip','install','-q',*needed])
            importlib.invalidate_caches()
        return
    target=ENVROOT/group
    if VALIDATION:return target
    try:
        venv.EnvBuilder(system_site_packages=True,with_pip=True).create(target)
        py=target/'bin/python'
        args=[py,'-m','pip','install','--disable-pip-version-check','--retries','2','-q']
        if 'torch' in runtime:
            constraint=ENVROOT/'torch.txt'
            constraint.write_text('torch=='+runtime['torch']+'\\n')
            args+=['-c',constraint]
        if group=='neural' and 'torch' not in runtime:
            print('Torch unavailable. Select a Kaggle image with PyTorch and restart.')
            return target
        if any(missing(x) for x in deps):
            ok=run_setup(args+deps)
            if not ok and group=='neural':
                run_setup(args+[x for x in deps if not x.startswith('gliner')])
        if group=='presidio':
            for pkg in ['en_core_web_lg','fr_core_news_sm']:
                check=subprocess.run([py,'-c',f'import {pkg}'],capture_output=True)
                if check.returncode:run_setup([py,'-m','spacy','download',pkg])
        return target
    except Exception as ex:
        print(group,'environment setup failed',type(ex).__name__)
        return target
def package_info(py,names):
    cmd='import importlib.metadata as m,json; wanted='+repr([Requirement(x).name.lower().replace('_','-') for x in names])+';print(json.dumps({d.name:d.version for d in m.distributions() if d.name and d.name.lower().replace("_","-") in wanted}))'
    return json.loads(subprocess.check_output([py,'-c',cmd],text=True))
install('core')
NLP=install('presidio')
HF=install('neural')
runtime['dependencies']={}
for name,env in [('core',None),('presidio',NLP),('neural',HF)]:
    py=env/'bin/python' if env else Path(sys.executable)
    try:runtime['dependencies'][name]=package_info(py if py.exists() else sys.executable,groups[name]+['torch','fr_core_news_sm','en_core_web_lg'])
    except Exception as ex:runtime['dependencies'][name]=type(ex).__name__
print(json.dumps(runtime['dependencies'],indent=2))""")
    md("""## 3 · Discover and verify the input
Search nested Kaggle inputs for the original ZIP or an extracted manifest. The notebook pins the export manifest digest. Reject altered sources, unlisted ZIP entries, unsafe paths, links and partition drift before importing code. Restore compatible data checkpoints only.""")
    bootstrap=(HERE/'verify_package.py').read_text().split('if __name__')[0]
    code(bootstrap+"\nEXPECTED="+repr(digest((HERE/MANIFEST).read_bytes()))+"""
PROJECT=discover(INPUTS,WORK,EXPECTED)
sys.path.insert(0,str(PROJECT))
os.chdir(PROJECT)
print(PROJECT,DATA_COUNTS,EXPECTED)""")
    md("""## 4 · Load frozen components and partition IDs
No resampling is allowed. All model workers receive only strings. Training annotations supply vocabulary exposure, exact surface lookup and cue counts. Explicit versus implicit context uses the existing Phase 3 punctuation proxy. This differs from manually reviewed semantic context.""")
    code("""import pandas as pd
from driver import setup,execute
from worker import BASE,PRES,HYBRIDS,NEURAL,ALL,CFG,payload
from store import record,valid,OUT
from reporting import dataframes,export
setup()
display(pd.DataFrame(json.loads((PROJECT/'results/phase3/partitions/manifest.json').read_text())).T[['documents','negative','groups','languages']])
def stage(names,env=None):
    execute(names,env)
    display(pd.DataFrame([{'experiment':n,'status':record(n)['status'],'reason':record(n).get('reason','')} for n in names]))
    for n in names:
        if valid(n):
            data=payload(n)
            print(n,'unsupported',data['unsupported'])
            if data['info']:print(data['info'])
            display(pd.DataFrame(data['tables']['overall_metrics'])[['dataset','scope','tp','fp','fn','precision','recall','micro_f1','macro_f1']])""")
    md("""## 5 · Reproduce the baselines
Rebuild E2, normalized E3b, E4, C, E2+C and E4+C from the saved source. Compare strict counts against the historical reporting CSV. Timing is platform-specific. A mismatch warrants investigating runtime Unicode and package versions before comparing new systems.""")
    code("""stage(BASE)
reference=dataframes()['baseline_comparison']
display(reference)
if len(reference)!=len(BASE) or not reference.identical_counts.all():
    print('Baseline mismatch or missing control. Inspect per-label counts, versions and checkpoint status. No scores were substituted.')
else:print('All historical reporting counts matched.')""")
    md("""## 6 · E5 · Presidio controls
Apply default English and French uniformly in separate workers. Neither is an Arabic or Darija pipeline. Inspect registry names and unsupported classes. No E2 patterns are registered.""")
    code("stage(PRES,NLP)")
    md("""## 7 · E6 · GLiNER prompt and threshold experiment
Resolve a public model revision and mDeBERTa backbone before loading safetensors. Check original offsets on five calibration samples. Short overlapping windows avoid truncation. GPU batches shrink on memory errors. Cache proposals from the 0.20 floor and score six thresholds on calibration only.

A covers four lexical classes. B extends to personal and financial roles. Generic bank account candidates have a null mapping and are counted but excluded. M combines multilingual descriptions. The reporting cohort is scored only at each configuration's calibration choice. English and multilingual prompt inventories are not identical.""")
    code("""print(CFG['checkpoints']['gliner'],CFG['thresholds'])
display(CFG['prompts'])
stage(['E6A','E6B','E6M'],HF)
display(dataframes()['threshold_metrics'])""")
    md("""## 8 · E7 · XLM-R and compact DistilBERT
Require a pretrained token classification head with PER and LOC. Do not relabel DATE or ORG. Recover Unicode offsets from a fast tokenizer. Select central predictions in overlapping token windows before BIO decoding. Inspect native labels and counts.""")
    code("stage(['E7','E7d'],HF)")
    md("""## 9 · E8–E10b · Semantic fusion
E8 and E9 add GLiNER and XLM-R to E2. E10 combines E2, E3b and the calibration winner. E10a and E10b add GLiNER or XLM-R to E4+C components. Only lexical neural predictions enter fusion. The preregistered calibration score weights unseen PERSON recall by 0.5, total recall by 0.3, precision by 0.2 and subtracts 0.25 times negative FPR. Ties use F1.

Prefer E2 spans, then semantic NER, normalized lookup and C, with length as a within-priority tie break. Reuse cached component offsets to avoid additional GPU passes. Hybrid throughput is merge-only. Summed pipeline latency estimates are distinct from timed measurements.""")
    code("""stage(HYBRIDS)
frames=dataframes()
display(frames['identifier_check'])
display(frames['ablation_results'])""")
    md("""## 10 · Financial error analysis
Primary scoring requires exact type and boundaries. The secondary monetary diagnostic pairs overlapping spans once, preferring exact boundaries. Role accuracy conditions on matched overlaps. Unit errors, numeric boundary errors and role changes can coexist. Decimal and language slices are separate. The context grouping is a formatting proxy. Independent challenge results never tune thresholds.""")
    code("""money=frames['financial_metrics']
if len(money):
    display(money.query("dimension=='all'"))
    display(money.query("dataset=='reporting' and dimension in ['language','format','context_proxy']"))
    display(frames['financial_focus'].query("dataset=='reporting'"))""")
    md("""## 11 · Strict evaluation, resources and export
All-label, supported and common scopes have different denominators. Compare identical named scopes only. Undefined fractions are blank. Batch-amortized timing excludes model loading. Peak process RAM includes data and evaluator memory. GPU memory is peak allocated PyTorch memory. Checkpoints contain offsets and class predictions without document text. The archive is refreshed after every worker and finalized here.""")
    code("""display(frames['runtime_metrics'])
if len(frames['generalization_metrics']):
    display(frames['generalization_metrics'].query("group in ['PERSON','LOCATION','ADDRESS','PROFESSION'] and dataset=='reporting'"))
archive=export(runtime)
for chart in ['overall','entities','financial','threshold','gpu']:
    path=OUT/'figures'/f'{chart}.png'
    if path.exists():display(Image(filename=str(path),width=850))""")
    md("""## 12 · Download and resume
Download **AmanAI_Phase3B_Results.zip** from the Kaggle working directory using the link below or the Output panel after saving a version. To resume, attach the last saved results ZIP or extracted results alongside the original input and run all cells. Only compatible completed workers are reused. Unsaved session storage may disappear.""")
    code("""os.chdir(WORK)
print(archive,archive.stat().st_size,'bytes')
display(FileLink(archive.name))""")
    nb.validate(doc)
    nb.write(doc,HERE/'AmanAI_Phase3B_GPU_Benchmark.ipynb')
if __name__=='__main__':make()
