"""TL-Diff 2.0: rerun fixed local programs only. No remote model."""
from fractions import Fraction
import inspect, json, csv, math
from .hybrid import WEIGHT, git_diff, changed_lines, score_lines, assess
from .run import run_case, metric, ROOT
from .adaptive_fixtures import SUITE

GROUPS=('new','mostly_new','mostly_old','unmasked','legacy')
METHODS=('Ochiai','Hybrid','Adaptive')


def weight(outcomes):
    failures=[old_ok for old_ok,new_ok in outcomes if not new_ok]
    return WEIGHT*Fraction(sum(failures),len(failures)) if failures else Fraction(0)


def generate():
    rows,raw=[],{}
    for prefix,domain,func,t,edits in SUITE:
        x=next(iter(inspect.signature(func).parameters))
        for sign in (1,-1):
            key=prefix+('1' if sign>0 else '2')
            def condition(offset):
                return f'{x} >= {t+sign*offset}'
            c,tests=run_case(key,domain,func,(range(t-6,t+7),[False,True]),
                             (domain,condition(0),condition(4)))
            candidate='\n'.join(c['code'])+'\n'
            raw[key]=tests
            for group,offset in zip(GROUPS,(0,1,3,4,4)):
                baseline=candidate.replace(condition(4),condition(offset))
                for a,b in edits:
                    assert baseline.count(a)==1
                    baseline=baseline.replace(a,b)
                if group=='unmasked':
                    # Earlier version clamps part of the error interval to the correct side.
                    guard=(f'    if {t} <= {x} < {t+2}: {x} = {t+4}' if sign==1 else
                           f'    if {t-2} <= {x} < {t}: {x} = {t-5}')
                    first,rest=baseline.split('\n',1)
                    baseline=first+'\n'+guard+'\n'+rest
                ns={}
                exec(compile(baseline,key+'.py','exec'),ns)
                outcomes=[]
                for test in tests:
                    old=ns[func.__name__](*test['args'])
                    test.setdefault('old',{})[group]=old
                    outcomes.append((old==test['expected'],test['ok']))
                failures=sum(not b for a,b in outcomes)
                regress=sum(a and not b for a,b in outcomes)
                w=weight(outcomes)
                patch=git_diff(baseline,candidate)
                changed=changed_lines(patch)
                fixed=score_lines(c['lines'],failures,changed)
                dynamic=score_lines(c['lines'],failures,changed,w)
                r=assess(fixed,c['fault'])
                ranks={m:r[m] for m in METHODS[:2]}
                ranks['Adaptive']=assess(dynamic,c['fault'])['Hybrid']
                rows.append(dict(id=key,domain=domain,group=group,fault=c['fault'],code=c['code'],
                    fail=failures,total=len(tests),regress=regress,weight=float(w),patch=patch,
                    changed=sorted(changed),ranks=ranks,
                    scores={n:[math.sqrt(fixed[n]['Ochiai']),math.sqrt(fixed[n]['Hybrid']),math.sqrt(v['Hybrid'])] for n,v in dynamic.items()}))
    return rows,raw


def summarize(rows):
    return {m:[math.fsum(col)/len(rows) for col in zip(*[metric(**r['ranks'][m]) for r in rows])] for m in METHODS}


if __name__=='__main__':
    rows,raw=generate()
    summary={}
    for group in (*GROUPS,'mixed','all'):
        subset=[r for r in rows if group=='all' or group==r['group'] or
                (group=='mixed' and 0<r['regress']<r['fail'])]
        summary[group]=summarize(subset)
        print(group,len(subset),[[round(i,4) for i in v] for v in summary[group].values()])
    (ROOT/'adaptive.json').write_text(json.dumps(dict(cases=rows,summary=summary),ensure_ascii=False),encoding='utf8')
    (ROOT/'adaptive_traces.json').write_text(json.dumps(raw,ensure_ascii=False),encoding='utf8')
    with (ROOT/'adaptive.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['id','scenario','fail','new_fail','weight','method','low','high','top1','top3','rr'])
        for r in rows:
            for m,bounds in r['ranks'].items():
                w.writerow([r['id'],r['group'],r['fail'],r['regress'],r['weight'],m,*bounds.values(),*metric(**bounds)])
