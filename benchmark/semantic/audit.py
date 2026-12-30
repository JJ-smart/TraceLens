"""Exploratory checks; the held-out scores in results.json are never rewritten."""
from pathlib import Path
from itertools import product
from statistics import mean
from collections import Counter
import csv,json,math,hashlib
from .assess import read,summary,METHODS,HERE,CACHE
from .holdout import verify,compare,mean_project
from .scoring import rank,terms
from ..real.evaluate import measure,sources


def audit(d):
    verify()
    traces=read(HERE/'traces.json')
    rows=[r for r in d['rows'] if not r['reason']]
    assert summary(rows)==d['summary']['all']
    assert mean_project(rows)==d['summary']['project']
    paired={}
    for baseline in ('Adaptive','Text','Graph'):
        deltas={p:v['Fusion'][2]-v[baseline][2] for p,v in d['projects'].items()}
        sums=[sum(a*b for a,b in zip(signs,deltas.values())) for signs in product([1,-1],repeat=len(deltas))]
        prob=sum(abs(s)>=abs(sum(deltas.values()))-1e-12 for s in sums)/len(sums)
        paired[baseline]=dict(**compare(rows,'Fusion',baseline),project_deltas=deltas,project_sign_flip=prob)
    loo={}
    for project in sorted(d['projects']):
        remaining=[r for r in rows if r['project']!=project]
        scores=summary(remaining)
        loo[project]=dict(size=len(remaining),delta=scores['Fusion'][2]-scores['Adaptive'][2],scores=scores)
    extras={k:[] for k in ('Fusion_without_stack','Fusion_without_edges','Graph_only_edges','Graph_only_stack')}
    counts=Counter()
    for r in rows:
        key=r['id']
        t=traces[key]
        counts['single']+=len(r['labels'])==1
        counts['any_edge']+=bool(r['edges'])
        counts['active_3']+=r['results']['Fusion']['hi']<=3 and r['results']['Fusion']['lo']>0
        counts['stack']+=any(test.get('stack') for test in t['bug'].values())
        counts['git_active']+=r['fresh']>0
        counts['new_fails']+=r['fresh']
        counts['uncovered']+=not r['results']['Fusion']['lo']
        assert all(test['status']=='passed' for test in t['fix'].values())
        assert t['bug'].keys()==t['base'].keys()==t['fix'].keys()
        counts['collected']+=len(t['bug'])
        counts['failed']+=sum(test['status']=='failed' for test in t['bug'].values())
        counts['edges']+=len(r['edges'])
        assert sorted(c['id'] for c in d['rows']).count(key)==1
        assert not set(r['query'])-set(terms(' '.join(q for test in t['bug'].values() for q in test.get('query',[]))))
        no_text={k:{**v,'query':[]} for k,v in t['bug'].items()}
        no_graph={k:{**v,'edges':[],'stack':[]} for k,v in t['bug'].items()}
        empty={k:{**v,'edges':[],'stack':[],'query':[]} for k,v in t['bug'].items()}
        no_stack={k:{**v,'stack':[]} for k,v in t['bug'].items()}
        no_edges={k:{**v,'edges':[]} for k,v in t['bug'].items()}
        edges_only={k:{**v,'stack':[]} for k,v in no_text.items()}
        stack_only={k:{**v,'edges':[]} for k,v in no_text.items()}
        src=sources(CACHE/(key+'-bug'))
        changes=set(map(tuple,r['changes']))
        labels=set(map(tuple,r['labels']))
        for observations,method in [(t['bug'],'Fusion'),(no_text,'Graph'),(no_graph,'Text'),(empty,'Adaptive'),(no_stack,'Fusion_without_stack'),(no_edges,'Fusion_without_edges'),(edges_only,'Graph_only_edges'),(stack_only,'Graph_only_stack')]:
            v,_=rank(observations,t['base'],src,changes)
            assessed=measure({k:signal['scores']['Fusion'] for k,signal in v.items()},labels)
            if method in METHODS:
                assert assessed==r['results'][method], (key,method)
            else:
                extras[method].append(assessed['metrics'])
    return dict(paired=paired,leave_one_project_out=loo,counts=counts,
                diagnostics={k:[mean(c) for c in zip(*v)] for k,v in extras.items()})


if __name__=='__main__':
    d=read(HERE/'results.json')
    a=audit(d)
    (HERE/'robustness.json').write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf8')
    print(a['counts'],a['diagnostics'])
    print('leave-one-project-out',[(k,round(v['delta'],5)) for k,v in a['leave_one_project_out'].items()])
    print('paired test',[(k,v['project_sign_flip']) for k,v in a['paired'].items()])
