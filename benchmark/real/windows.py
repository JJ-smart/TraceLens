"""Exploratory window sensitivity; never replaces the predeclared 30-commit experiment."""
from concurrent.futures import ThreadPoolExecutor
import json,sys,subprocess
from .reproduce import HERE,git,run,CASES
from .evaluate import analyze,summarize

def window(k):
    slot='prior'+str(k)
    accepted=json.loads((HERE/'results.json').read_text(encoding='utf8'))['rows']
    def one(m):
        try:
            base=git(m,'rev-parse','--verify',m['bug']+'~'+str(k)).decode().strip()
        except subprocess.CalledProcessError:
            return dict(id=m['id'],reason='无此祖先')
        r={**m,slot:base,'base':base}
        run(r,slot)
        row,_=analyze(r,slot)
        return {key:row[key] for key in ['id','base','reason','fresh','edits','results'] if key in row}
    with ThreadPoolExecutor(max_workers=4) as ex:
        return list(ex.map(one,[m for m,r in zip(CASES,accepted) if not r['reason']]))

if __name__=='__main__':
    groups={'10':window(10),'30':[r for r in json.loads((HERE/'results.json').read_text(encoding='utf8'))['rows'] if not r['reason']],'60':window(60)}
    ids=sorted(set.intersection(*[{r['id'] for r in group if not r['reason']} for group in groups.values()]))
    summary={k:summarize([r for r in g if r['id'] in ids]) for k,g in groups.items()}
    print(ids,summary)
    (HERE/'windows.json').write_text(json.dumps(dict(common=ids,summary=summary,short=groups['10'],long=groups['60']),ensure_ascii=False,indent=2),encoding='utf8')
