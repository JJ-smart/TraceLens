"""Local-only hybrid experiment. No remote repository, model, or network needed."""
import csv
import inspect
import json
import math
import re
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path
from .run import ROOT, run_case, metric
from .hybrid_fixtures import SUITE

WEIGHT = Fraction(35, 100)
METHODS = ('Ochiai','Diff','TieBreak','Hybrid')


def changed_lines(diff):
    """Extract non-empty candidate ranges. Git -U0 hunks omit context."""
    changed = set()
    for line in diff.splitlines():
        m = re.match(r'^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@', line)
        if m:
            start = int(m[1])
            changed.update(range(start, start + int(m[2] or 1)))
    return changed


def git_diff(old, new):
    with tempfile.TemporaryDirectory() as tmp:
        for name,text in [('old.py',old),('new.py',new)]:
            Path(tmp,name).write_text(text,encoding='utf8',newline='\n')
        proc=subprocess.run(['git','-c','core.autocrlf=false','diff','--no-index','--no-ext-diff',
                             '--no-textconv','--no-color','-U0','--','old.py','new.py'],
                            cwd=tmp,timeout=15,capture_output=True,encoding='utf8')
        if proc.returncode not in (0,1):
            raise RuntimeError(proc.stderr)
        return proc.stdout


def score_lines(counts, failures, changed, weight=WEIGHT):
    """Inputs contain neither fault locations nor the correct reference implementation."""
    values={}
    for n,(f,p) in counts.items():
        if not f:
            continue
        base=Fraction(f*f,failures*(f+p))
        flag=int(n in changed)
        values[n]={'Ochiai':base,'Diff':flag,'TieBreak':(base,flag),
                   'Hybrid':base*(1+weight*flag)**2}
    return values


def assess(values,gold):
    out={}
    for m in METHODS:
        if gold not in values:
            out[m]=dict(lo=0,hi=0)
        else:
            goal=values[gold][m]
            out[m]=dict(lo=1+sum(v[m]>goal for v in values.values()),
                        hi=sum(v[m]>=goal for v in values.values()))
    return out


def generate():
    rows,raw=[],{}
    for prefix,group,func,inputs,edits,bugs in SUITE:
        for j,bug in enumerate(bugs,1):
            key=prefix+str(j)
            c,tests=run_case(key,group,func,inputs,bug)
            raw[key]=tests
            candidate='\n'.join(c['code'])+'\n'
            for mode in ('new','legacy'):
                old=inspect.getsource(func) if mode=='new' else candidate
                for a,b in edits:
                    assert old.count(a)==1
                    old=old.replace(a,b)
                # Verify neutral edits preserve intended behavior on the complete test grid.
                ns={}
                exec(compile(old,'fixture_'+key,'exec'),ns)
                for t in tests:
                    assert ns[func.__name__](*t['args']) == t['expected' if mode=='new' else 'actual']
                patch=git_diff(old,candidate)
                changed=changed_lines(patch)
                assert (c['fault'] in changed)==(mode=='new')
                values=score_lines(c['lines'],c['fail'],changed)
                rows.append({**c,'mode':mode,'patch':patch,'changed':sorted(changed),
                             'ranks':assess(values,c['fault']),
                             'scores':{n:[math.sqrt(v['Ochiai']),math.sqrt(v['Hybrid'])] for n,v in values.items()}})
    return rows,raw


def summary(rows):
    return {method:[math.fsum(col)/len(rows) for col in zip(*[
        metric(**r['ranks'][method]) for r in rows])] for method in METHODS}


if __name__=='__main__':
    rows,raw=generate()
    totals={}
    for mode in ('new','legacy','all'):
        group=[r for r in rows if mode=='all' or r['mode']==mode]
        totals[mode]=summary(group)
        print(mode,len(group),{k:[round(v,6) for v in vals] for k,vals in totals[mode].items()})
        print('MRR changes',[(r['id'],round(metric(**r['ranks']['Hybrid'])[2]-metric(**r['ranks']['Ochiai'])[2],3)) for r in group if r['ranks']['Hybrid']!=r['ranks']['Ochiai']])
    print('runs',sum(len(t) for t in raw.values()))
    (ROOT/'hybrid.json').write_text(json.dumps(dict(weight=float(WEIGHT),cases=rows,summary=totals),ensure_ascii=False,indent=2),encoding='utf8')
    (ROOT/'hybrid_traces.json').write_text(json.dumps(raw,ensure_ascii=False),encoding='utf8')
    with (ROOT/'hybrid.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['id','scenario','method','fault_line','rank_min','rank_max','top1','top3','rr'])
        for r in rows:
            for m,rank in r['ranks'].items():
                w.writerow([r['id'],r['mode'],m,r['fault'],rank['lo'],rank['hi'],*metric(**rank)])
