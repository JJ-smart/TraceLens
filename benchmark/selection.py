"""Historical regression-test selection. Use only reference data until scoring."""
import ast
import csv
import json
from pathlib import Path
from .semantic.assess import CACHE,HERE,read
from .real.evaluate import diff,sources
from repo_graph import index
from .real.reproduce import git

ROOT=HERE.parent
METHODS=['all','static','lines','lineSafe','functions','union','fallback']


def select(before,after,tests,test_source):
    changes=diff(after,before,False)
    ranges=[]
    for path in sorted({p for p,n in changes}):
        tree=ast.parse(before[path])
        for fn in ast.walk(tree):
            if isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)):
                first=min([fn.lineno]+[d.lineno for d in fn.decorator_list])
                if any(p==path and first<=n<=fn.end_lineno for p,n in changes):
                    ranges.append((path,first,fn.lineno,fn.end_lineno,fn.name))
    starts={(path,n) for path,first,decl,end,name in ranges for n in (first,decl)}
    nodes,edges=index(dict(sorted(before.items())),{'test_case.py':test_source})
    reachable={f'{path}:{decl}' for path,first,decl,end,name in ranges}
    while True:
        extra={a for a,b in edges if b in reachable and not a.startswith('test_case.py:')}-reachable
        if not extra:break
        reachable.update(extra)
    callers={a for a,b in edges if b in reachable}
    selected={n['name'].replace('.', '::') for n in nodes if n['id'] in callers and n['file']=='test_case.py'}
    picks={name:set() for name in METHODS}
    for key,t in tests.items():
        picks['all'].add(key)
        if key.split('::',1)[1].split('[')[0] in selected:
            picks['static'].add(key)
        if changes.intersection(map(tuple,t['hits'])):
            picks['lines'].add(key)
        for path,line,owner in t['owners']:
            if (path,int(owner.split(':',2)[1])) in starts:
                picks['functions'].add(key)
                break
    picks['lineSafe']=picks['lines'] or picks['all']
    picks['union']=picks['static']|picks['functions']|picks['lines']
    picks['fallback']=picks['union'] or picks['all']
    return picks,sorted({path+':'+str(decl)+' '+name for path,first,decl,end,name in ranges})


def evaluate(r,t,version):
    key=r['id']
    ref=CACHE/(key+'-'+version)
    tests=t[version]
    picks,changed=select(sources(ref),sources(CACHE/(key+'-bug')),tests,
                         git(r,'show',r['fix']+':'+r['test']).decode('utf8'))
    failures={k for k,v in t['bug'].items() if v['status']=='failed' and tests[k]['status']=='passed'}
    return dict(id=key,title=r['title'],project=r['project'],fix=r['fix'],changed=changed,
                tests=list(tests),failed=sorted(failures),picks={m:sorted(ids) for m,ids in picks.items()})


def summary(rows):
    out={}
    for m in METHODS:
        n=sum(len(r['tests']) for r in rows)
        selected=sum(len(r['picks'][m]) for r in rows)
        hits=[len(set(r['failed'])&set(r['picks'][m])) for r in rows]
        eligible=sum(bool(r['failed']) for r in rows)
        out[m]=dict(total=n,selected=selected,reduction=1-selected/n,eligible=eligible,
                    detected=sum(bool(k) for k in hits),missed=[r['id'] for r,k in zip(rows,hits) if r['failed'] and not k],
                    caught=sum(hits),failures=sum(len(r['failed']) for r in rows))
    return out


if __name__=='__main__':
    traces=read(HERE/'traces.json')
    cases=[r for r in read(HERE/'results.json')['rows'] if not r['reason']]
    results={}
    for mode in ('fix','base'):
        rows=[evaluate(r,traces[r['id']],mode) for r in cases]
        results[mode]=dict(rows=rows,stats=summary(rows))
        print(mode,[(m,v['selected'],v['detected'],v['caught'],v['missed']) for m,v in results[mode]['stats'].items()])
    (ROOT/'selection.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
    with (ROOT/'selection.csv').open('w',encoding='utf-8-sig',newline='') as out:
        csvout=csv.writer(out)
        csvout.writerow(['reference','id','repo','method','total','selected','failures','caught','repair'])
        for mode,data in results.items():
            for r in data['rows']:
                for m,ids in r['picks'].items():
                    csvout.writerow([mode,r['id'],r['project'],m,len(r['tests']),len(ids),len(r['failed']),len(set(ids)&set(r['failed'])),r['fix']])


