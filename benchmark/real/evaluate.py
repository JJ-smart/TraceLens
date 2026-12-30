"""Read local replay observations. Ranking has no access to the post-fix code."""
from collections import Counter, defaultdict
from pathlib import Path
from types import CodeType
import math,dis,sys,csv,json
from ..hybrid import score_lines,git_diff,changed_lines
from ..adaptive import weight
from .reproduce import CASES,CACHE,HERE

METHODS=('Ochiai','Diff','Hybrid','Adaptive')

def sources(d):
    base=d/'lib'
    return {p.relative_to(base).as_posix():p.read_text(encoding='utf8') for p in base.rglob('*.py') if p.name!='_version.py'}


def executable(src):
    def collect(code):
        for _,n in dis.findlinestarts(code):
            if n>0:
                yield n
        for obj in code.co_consts:
            if isinstance(obj,CodeType):
                yield from collect(obj)
    return set(collect(compile(src,'<fixture>','exec')))


def diff(before,after,label=False):
    seen=set()
    for path,src in after.items():
        old=before.get(path,'')
        if src==old:
            continue
        changed=changed_lines(git_diff(old,src))
        if label:
            changed &= executable(src)
        seen.update((path,i) for i in changed)
    return seen


def measure(values,labels):
    # First hit among all marked executable lines. Uniform tie order without replacement.
    active=labels.intersection(values)
    if not active:
        return dict(lo=0,hi=0,tied=0,relevant=0,metrics=[0.,0.,0.])
    best=max(values[g] for g in active)
    above=sum(x>best for x in values.values())
    size=sum(x==best for x in values.values())
    matches=sum(values[g]==best for g in active)
    den=math.comb(size,matches)
    probs=[(above+j,math.comb(size-j,matches-1)/den) for j in range(1,size-matches+2)]
    return dict(lo=above+1,hi=above+size-matches+1,tied=size,relevant=matches,
        metrics=[sum(p for k,p in probs if k<=1),sum(p for k,p in probs if k<=3),sum(p/k for k,p in probs)])


def ranking(tests,base,changed):
    counts=defaultdict(lambda:[0,0])
    signals=[]
    for key,test in tests.items():
        passed=test['status']=='passed'
        signals.append((base[key]['status']=='passed',passed))
        for loc in set(map(tuple,test['hits'])):
            counts[loc][int(passed)]+=1
    fails=sum(not new for _,new in signals)
    scores=score_lines(counts,fails,changed)
    dynamic=score_lines(counts,fails,changed,weight(signals))
    for loc,s in scores.items():
        s['Adaptive']=dynamic[loc]['Hybrid']
    return scores,counts,sum(old and not new for old,new in signals)


def analyze(meta,window='base'):
    dirs={s:CACHE/(meta['id']+'-'+s) for s in (window,'bug','fix')}
    traces={k:json.loads((v/'actual.json').read_text(encoding='utf8')) for k,v in dirs.items()}
    old,tests,correct=traces[window],traces['bug'],traces['fix']
    failures=[k for k,r in tests.items() if r['status']=='failed']
    def clean(values):
        return all(t.get('status') in ('passed','failed') and 'hits' in t for t in values.values())
    reproduced=bool(failures and tests.keys()==correct.keys() and clean(tests) and clean(correct)
                    and all(t['status']=='passed' for t in correct.values()))
    reason=[]
    if not reproduced:reason.append('无红转绿')
    if old.keys()!=tests.keys() or not clean(old):reason.append('历史测试不兼容')
    bug=sources(dirs['bug'])
    # Only these two snapshots inform the algorithm.
    scores={}
    if not reason:
        changed=diff(sources(dirs[window]),bug)
        scores,counts,fresh=ranking(tests,old,changed)
    # Labels ONLY. Reverse the repair diff to obtain removed or replaced faulty lines.
    labels=diff(sources(dirs['fix']),bug,True)
    if not labels:reason.append('旧侧无可执行替换行')
    if len(failures)==len(tests):reason.append('无通过组')
    row=dict(**meta,total=len(tests),fails=len(failures),reproduced=reproduced,labels=sorted(labels),
             failed_tests=failures,reason='；'.join(reason),baseCount=len(old),fixedFailures=sum(t['status']=='failed' for t in correct.values()))
    if reason:return row,traces
    assert scores,meta['id']
    results={m:measure({n:score[m] for n,score in scores.items()},labels) for m in METHODS}
    def item(loc):
        return dict(file=loc[0],line=loc[1],changed=loc in changed,failed=counts[loc][0],passed=counts[loc][1],
            gold=loc in labels,scores={k:round(math.sqrt(float(v)),6) for k,v in scores[loc].items() if k in METHODS})
    picks=set(labels)&set(scores)
    for m in METHODS:
        picks.update(sorted(sorted(scores),key=lambda k:scores[k][m],reverse=True)[:5])
    row.update(results=results,fresh=fresh,executed=len(scores),edits=len(set(scores)&changed),
               covered=len(set(scores)&labels),locations=[item(q) for q in sorted(picks)])
    return row,traces


def summarize(rows):
    if not rows:return {}
    return {m:[math.fsum(col)/len(rows) for col in zip(*[r['results'][m]['metrics'] for r in rows])] for m in METHODS}


def generate(window='base'):
    records={}
    rows=[]
    for meta in CASES:
        r,traces=analyze(meta,window)
        records[meta['id']]=traces
        rows.append(r)
        print(r['id'],r['fails'],r['reason'] or (len(r['labels']),r['covered'],r['fresh'],r['edits'],[(v['lo'],v['hi']) for v in r['results'].values()]))
    keep=[r for r in rows if not r['reason']]
    summary={s:summarize(xs) for s,xs in [('all',keep),('single',[r for r in keep if len(r['labels'])==1]),('fresh',[r for r in keep if r['fresh']])]}
    print(len(keep),sum(r['total'] for r in keep),sum(r['fails'] for r in keep),summary)
    if window=='base':
        (HERE/'results.json').write_text(json.dumps(dict(rows=rows,summary=summary),ensure_ascii=False,indent=2),encoding='utf8')
        (HERE/'traces.json').write_text(json.dumps(records,ensure_ascii=False),encoding='utf8')
        with (HERE/'metrics.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f)
            w.writerow(['id','project','case','tests','fail','new_fail','labels','method','min_rank','max_rank','top1','top3','rr','excluded','fix_url','base','bug'])
            for r in rows:
                for m,d in r.get('results',{'':{}}).items():
                    w.writerow([r['id'],r['project'],r['title'],r['total'],r['fails'],r.get('fresh'),len(r['labels']),m,d.get('lo'),d.get('hi'),*d.get('metrics',['']*3),r['reason'],'https://github.com/'+r['project']+'/commit/'+r['fix'],r['base'],r['bug']])
    return rows,summary

if __name__=='__main__':generate()
