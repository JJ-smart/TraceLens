"""Run from the repository root: python -m benchmark.run. No uploaded code is used."""
import csv
import inspect
import json
import math
import sys
from fractions import Fraction
from itertools import product
from pathlib import Path
from .fixtures import FIXTURES

ROOT=Path(__file__).resolve().parent
METHODS=('Ochiai','Tarantula','DStar²','FailCount')


def scores(ef,ep,fail,passed):
    # Squaring Ochiai preserves rank and makes all tie decisions exact.
    return (Fraction(ef**2,fail*(ef+ep)),
            Fraction(ef*passed,ef*passed+ep*fail),
            Fraction(ef**2,ep+fail-ef) if ep+fail-ef else math.inf,
            ef)


def metric(lo,hi,policy='mean'):
    if not lo:
        return (0.,0.,0.)
    if policy=='best':
        hi=lo
    elif policy=='worst':
        lo=hi
    ranks=range(lo,hi+1)
    return (sum(i<=1 for i in ranks)/len(ranks),sum(i<=3 for i in ranks)/len(ranks),
            math.fsum(1/i for i in ranks)/len(ranks))


def evaluate(lines,fault,fail,passed):
    ranked={n:scores(*v,fail,passed) for n,v in lines.items() if v[0]}
    output={}
    for i,method in enumerate(METHODS):
        order=sorted(ranked,key=lambda n:(-ranked[n][i],n))
        lo=hi=0
        if fault in ranked:
            lo=1+sum(v[i]>ranked[fault][i] for v in ranked.values())
            hi=sum(v[i]>=ranked[fault][i] for v in ranked.values())
        def show(v):
            if v==math.inf:return '∞'
            return round(math.sqrt(v) if i==0 else float(v),6)
        output[method]=dict(lo=lo,hi=hi,order=[[n,show(ranked[n][i])] for n in order])
    return output


def run_case(case_id,name,func,inputs,mutation):
    title,old,new=mutation
    source=inspect.getsource(func)
    if source.count(old)!=1 or '\n' in old+new:
        raise ValueError(case_id)
    fault=source[:source.index(old)].count('\n')+1
    changed=source.replace(old,new)
    ns={}
    # Only checked-in fixture definitions and literal substitutions from fixtures.py.
    exec(compile(changed,case_id,'exec'),ns)
    candidate=ns[func.__name__]
    tests=[]
    lines={}
    def collect(frame,event,arg):
        if frame.f_code is candidate.__code__:
            if event=='line':
                seen.add(frame.f_lineno)
            return collect
    for args in product(*inputs):
        expected=func(*args)
        seen=set()
        previous=sys.gettrace()
        try:
            sys.settrace(collect)
            actual=candidate(*args)
        finally:
            sys.settrace(previous)
        ok=actual==expected
        for n in seen:
            lines.setdefault(n,[0,0])[int(ok)]+=1
        tests.append(dict(args=args,expected=expected,actual=actual,ok=ok,lines=sorted(seen)))
    failures=sum(not t['ok'] for t in tests)
    if not 0<failures<len(tests):
        raise ValueError(f'{case_id} needs both groups')
    return dict(id=case_id,group=name,title=title,fault=fault,original=source.splitlines()[fault-1],
                code=changed.splitlines(),total=len(tests),fail=failures,lines=lines,
                ranks=evaluate(lines,fault,failures,len(tests)-failures)),tests


def generate():
    cases=[]
    raw={}
    for prefix,domain,func,inputs,mutations in FIXTURES:
        for j,mutation in enumerate(mutations,1):
            case,tests=run_case(prefix+str(j),domain,func,inputs,mutation)
            cases.append(case)
            raw[case['id']]=tests
    return cases,raw


def main():
    cases,raw=generate()
    print('faults',len(cases),'runs',sum(c['total'] for c in cases),'failures',sum(c['fail'] for c in cases))
    summary={}
    for policy in ('mean','worst','best'):
        summary[policy]={}
        for m in METHODS:
            values=[metric(c['ranks'][m]['lo'],c['ranks'][m]['hi'],policy) for c in cases]
            summary[policy][m]=[math.fsum(column)/len(values) for column in zip(*values)]
            print(policy,m,*[round(v,5) for v in summary[policy][m]])
    obj=dict(version='TL-SBFL 1.0',cases=cases,summary=summary)
    (ROOT/'results.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
    (ROOT/'traces.json').write_text(json.dumps(raw,ensure_ascii=False),encoding='utf8')
    with (ROOT/'ranks.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['id','group','fault_line','method','low','high','expected_top1','expected_top3','expected_rr'])
        for c in cases:
            for m,r in c['ranks'].items():
                writer.writerow([c['id'],c['group'],c['fault'],m,r['lo'],r['hi'],*metric(r['lo'],r['hi'])])

if __name__=='__main__':
    main()
