"""Project-separated benchmark. Labels are never supplied to the scoring function."""
import hashlib,math,json,csv,sys
from collections import Counter
from .assess import HERE,CACHE,read,scored,summary,METHODS,DEV
from ..real.evaluate import diff,sources


def verify():
    for item in (HERE/'frozen.sha256').read_text(encoding='ascii').splitlines():
        wanted,path=item.split('  ',1)
        actual=hashlib.sha256((HERE.parents[1]/path).read_bytes()).hexdigest()
        if actual.lower()!=wanted.lower():
            raise ValueError('Frozen input changed: '+path)
    projects={r['project'] for r in read(HERE/'manifest.json')}
    assert not projects.intersection(r['project'] for r in DEV)
    assert len(projects)==5


def check(meta,paths):
    versions={s:read(d/'actual.json') for s,d in paths.items()}
    old,bad,fix=[versions[k] for k in ['base','bug','fix']]
    failures=[k for k,v in bad.items() if v.get('status')=='failed']
    def clean(data):
        return bool(data) and all(t.get('status') in ('passed','failed') and 'owners' in t for t in data.values())
    notes=[]
    if not clean(bad) or not clean(fix) or set(bad)!=set(fix):
        notes.append('两版测试不完整或不匹配')
    if not failures:
        notes.append('未记录故障版失败')
    if any(t.get('status')!='passed' for t in fix.values()):
        notes.append('修复后未全部通过')
    reproduced=not notes
    if len(failures)==len(bad) and bad:notes.append('无通过对照')
    if not clean(old) or set(old)!=set(bad):notes.append('历史测试不兼容')
    src=sources(paths['bug'])
    labels=diff(sources(paths['fix']),src,True)
    if not labels:notes.append('旧侧无可执行替换行')
    if not notes and not any(bad[k]['hits'] for k in failures):notes.append('失败未执行库代码')
    result=dict(**meta,total=len(bad),fail=len(failures),failed_tests=failures,reproduced=reproduced,reason='；'.join(notes))
    if not notes:
        changes=diff(sources(paths['base']),src)
        row=scored(meta,old,bad,labels,changes,src)
        result.update(row,changes=sorted({tuple(p) for k in failures for p in bad[k]['hits']}&changes))
    return result,versions


def mean_project(rows):
    groups=[summary([r for r in rows if r['project']==p]) for p in sorted({r['project'] for r in rows})]
    return {m:[math.fsum(v)/len(groups) for v in zip(*[g[m] for g in groups])] for m in METHODS}


def compare(rows,a,b):
    wins,losses=[],[]
    for r in rows:
        delta=r['results'][a]['metrics'][2]-r['results'][b]['metrics'][2]
        if delta>1e-10:wins.append(r['id'])
        if delta< -1e-10:losses.append(r['id'])
    return dict(wins=wins,losses=losses,same=len(rows)-len(wins)-len(losses))


def generate():
    verify()
    records={}
    rows=[]
    for meta in read(HERE/'manifest.json'):
        paths={k:CACHE/(meta['id']+'-'+k) for k in ('base','bug','fix')}
        row,versions=check(meta,paths)
        rows.append(row)
        records[row['id']]=versions
        print(row['id'],row['total'],row['fail'],row['reason'] or
              (len(row['edges']),[round(x['metrics'][2],4) for x in row['results'].values()]))
    keep=[r for r in rows if not r['reason']]
    tables={'all':summary(keep),'project':mean_project(keep),'single':summary([r for r in keep if len(r['labels'])==1]),
            'edges':summary([r for r in keep if r['edges']])}
    breakdown={p:summary([r for r in keep if r['project']==p]) for p in sorted({r['project'] for r in keep})}
    pairs={b:compare(keep,'Fusion',b) for b in ('Adaptive','Text','Graph','Ochiai')}
    print('reproduced',sum(r['reproduced'] for r in rows),'included',len(keep),'tests',sum(r['total'] for r in keep),
          'fail',sum(r['fail'] for r in keep),'edges',sum(bool(r['edges']) for r in keep))
    for k,v in tables.items():
        print(k,{m:[round(x,5) for x in scores] for m,scores in v.items()})
    print('paired',pairs)
    print(Counter(r['project'] for r in keep))
    (HERE/'results.json').write_text(json.dumps(dict(rows=rows,summary=tables,projects=breakdown,pairs=pairs),ensure_ascii=False,indent=2),encoding='utf8')
    (HERE/'traces.json').write_text(json.dumps(records,ensure_ascii=False),encoding='utf8')
    with (HERE/'metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['id','repo','case','cases','failures','new_failures','call_edges','gold_count','method','min_rank','max_rank','top1','top3','rr','excluded','repair','bug','base'])
        for r in rows:
            for m,d in r.get('results',{'':{}}).items():
                w.writerow([r['id'],r['project'],r['title'],r['total'],r['fail'],r.get('fresh'),len(r.get('edges',[])),len(r.get('labels',[])),m,d.get('lo'),d.get('hi'),*d.get('metrics',['']*3),r['reason'],'https://github.com/'+r['project']+'/commit/'+r['fix'],r['bug'],r['base']])

if __name__=='__main__':generate()
