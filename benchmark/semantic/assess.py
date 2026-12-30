from .scoring import rank
from .replay import DEV,CACHE,HERE
from ..real import reproduce as origin
from ..real.evaluate import sources,diff,measure
import json,math
METHODS=['Ochiai','Adaptive','Text','Graph','Fusion']

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def scored(meta,base,bug,labels,changes,src):
    values,info=rank(bug,base,src,changes)
    assert set(values)=={tuple(loc) for t in bug.values() if t['status']=='failed' for loc in t['hits']}
    metrics={}
    selected=set(labels)&set(values)
    for m in METHODS:
        scores={k:v['scores'][m] for k,v in values.items()}
        metrics[m]=measure(scores,labels)
        selected.update(sorted(scores,key=lambda k:-scores[k])[:5])
    points=[dict(file=k[0],line=k[1],gold=k in labels,**values[k]) for k in sorted(selected)]
    return dict(id=meta['id'],title=meta['title'],project=meta['project'],package=meta['package'],
                selector=meta['selector'],test=meta['test'],fix=meta['fix'],bug=meta['bug'],base=meta['base'],
                total=len(bug),candidates=len(values),labels=sorted(labels),results=metrics,points=points,**info)

def summary(rows):
    return {m:[math.fsum(col)/len(rows) for col in zip(*[r['results'][m]['metrics'] for r in rows])] for m in METHODS} if rows else {}

def dev():
    rows=[]
    for r in DEV:
        base_dir=origin.CACHE/(r['id']+'-base')
        bad_dir=CACHE/(r['id']+'-bug')
        src=sources(bad_dir)
        row=scored(r,read(base_dir/'actual.json'),read(bad_dir/'actual.json'),set(map(tuple,r['labels'])),diff(sources(base_dir),src),src)
        assert row['results']['Ochiai']['metrics']==r['results']['Ochiai']['metrics'],r['id']
        print(row['id'],[round(x['metrics'][2],3) for x in row['results'].values()])
        rows.append(row)
    d=dict(summary=summary(rows),rows=rows)
    (HERE/'dev.json').write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
    print(d['summary'])
if __name__=='__main__':dev()
