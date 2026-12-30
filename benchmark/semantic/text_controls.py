"""Post-hoc text controls. Outputs are separate and never select weights."""
from .assess import HERE,CACHE,read,summary
from .scoring import terms,rank
from ..real.evaluate import sources,measure
import json,statistics,random

def run():
    raw=read(HERE/'traces.json')
    rows=[r for r in read(HERE/'results.json')['rows'] if not r['reason']]
    corpus=[]
    for r in rows:
        t=raw[r['id']]
        names=set()
        for key,v in t['bug'].items():
            if v['status']=='failed':
                names.update(terms(key.split('[')[0].replace('test_case.py','')))
        query=set(r['query'])
        corpus.append((r,t,sources(CACHE/(r['id']+'-bug')),names,query))
    def score(item,query):
        r,t,src,names,words=item
        tests={k:{**v,'query':list(query)} for k,v in t['bug'].items()}
        results,_=rank(tests,t['base'],src,set(map(tuple,r['changes'])))
        return measure({k:v['scores']['Fusion'] for k,v in results.items()},set(map(tuple,r['labels'])))['metrics']
    def avg(xs):return [statistics.fmean(col) for col in zip(*xs)]
    no_names=[]
    names_only=[]
    # Use original tokens: plural stemming must be applied once.
    def original(item):
        return sorted({w for v in item[1]['bug'].values() if v['status']=='failed' for w in v['query']})
    for item in corpus:
        assert score(item,original(item))==item[0]['results']['Fusion']['metrics']
        no_names.append(score(item,[w for w in original(item) if not terms(w)&item[3]]))
        names_only.append(score(item,[w for w in original(item) if terms(w)&item[3]]))
    # All cyclic non-identity offsets, pairs of different cases; some pairs share a repo.
    scores=[]
    for jump in range(1,len(corpus)):
        scores.append(avg([score(item,original(corpus[(i+jump)%len(corpus)])) for i,item in enumerate(corpus)]))
    out=dict(remove_name_overlap=avg(no_names),name_overlap_only=avg(names_only),
             unrelated_query_mean=avg(scores),unrelated_query_shifts=scores)
    (HERE/'text_controls.json').write_text(json.dumps(out,indent=2),encoding='utf8')
    print({k:v for k,v in out.items() if 'shifts' not in k})
if __name__=='__main__':run()
