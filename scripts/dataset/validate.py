import json,hashlib
from collections import Counter
from pathlib import Path
root=Path(__file__).resolve().parents[2]
seen=set();ids=set();templates=set();report={};examples=[]
schema=json.loads((root/'schema.json').read_text(encoding='utf8'))
def protect(row):
    s=row['text']
    for e in reversed(row['entities']):
        s=s[:e['start']]+'['+e['entity_id']+']'+s[e['end']:]
    return s
for split,n in [('train',40000),('dev',5000),('test',5000)]:
    f=root/'data'/(split+'.jsonl')
    labs=Counter();langs=Counter();types=Counter();tm=set();neg=repeat=0;counts=Counter()
    for line in f.open(encoding='utf8'):
        x=json.loads(line);s=x['text'];es=x['entities'];lang=x['language']
        assert x['id'] not in ids and s not in seen and x['synthetic'] and x['split']==split
        ids.add(x['id']);seen.add(s);tm.add(x['template_id'])
        langs[lang]+=1;types[x['document_type']]+=1;neg+=not es
        pos=0;refs={};rev={}
        for e in es:
            i,j=e['start'],e['end'];lab=e['label'];key=(lab,e['text']);v=e['entity_id']
            assert lab in schema and pos<=i<j<=len(s) and s[i:j]==key[1]
            assert refs.setdefault(key,v)==v and rev.setdefault(v,key)==key and v.startswith(lab+'_')
            labs[lab]+=1;pos=j
        repeat+=len(refs)<len(es)
        if split=='train' and counts[lang,bool(es)]<(9 if es else 1):
            counts[lang,bool(es)]+=1; examples.append(dict(x,protected_example=protect(x)))
    assert not tm&templates and len(tm)==40 and set(labs)==set(schema)
    templates.update(tm)
    assert sum(langs.values())==n and len(langs)==5 and set(langs.values())=={n//5} and len(types)==8 and set(types.values())=={n//8} and neg==n//25
    report[split]=dict(documents=n,negative=neg,repeated=repeat,mentions=sum(labs.values()),labels=labs,languages=langs,types=types,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
assert len(seen)==50000
(root/'stats.json').write_text(json.dumps(report,indent=2),encoding='utf8')
(root/'preview.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in examples),encoding='utf8')
print('PASS',len(seen),sum(x['mentions'] for x in report.values()),sum(x['repeated'] for x in report.values()))
