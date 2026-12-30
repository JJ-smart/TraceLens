"""Rebuild all holdout scores with sorted word bags, no upstream code execution."""
import re,sys,json,math
from .assess import HERE,CACHE,read
from ..real.evaluate import sources,measure
from .scoring import rank
from .holdout import verify

class Bag(dict):
    def splitlines(self):
        return self

def export(words,traces,r):
    src={p:s.splitlines() for p,s in sources(CACHE/(r['id']+'-bug')).items()}
    out={}
    for v in traces['bug'].values():
        if v['status']!='failed':continue
        for f,n in v['hits']:
            # Keep only alphabetic components, never program text or constants.
            line=src[f][n-1].split('#',1)[0]
            parts=re.sub(r'([a-z])([A-Z])',r'\1 \2',line)
            out.setdefault(f,{})[str(n)]=sorted(set(re.findall('[a-z]{2,}',parts.lower())))
    words[r['id']]=out

def replay(generate=False):
    verify()
    path=HERE/'lexicon.json'
    data=read(HERE/'results.json')
    traces=read(HERE/'traces.json')
    bags={} if generate else read(path)
    count=0
    for row in data['rows']:
        if row['reason']:continue
        key=row['id']
        t=traces[key]
        if generate:export(bags,t,row)
        src={path:Bag({int(n)-1:' '.join(words) for n,words in loc.items()}) for path,loc in bags[key].items()}
        values,meta=rank(t['bug'],t['base'],src,set(map(tuple,row['changes'])))
        gold=set(map(tuple,row['labels']))
        for method,reference in row['results'].items():
            observed=measure({n:v['scores'][method] for n,v in values.items()},gold)
            if observed!=reference:raise ValueError((key,method,observed,reference))
            count+=1
        for point in row['points']:
            found=values[point['file'],point['line']]
            if point['scores']!=found['scores']:raise ValueError(key)
    if generate:
        path.write_text(json.dumps(bags,ensure_ascii=False,sort_keys=True),encoding='utf8')
    print('Reproduced',count,'method/case evaluations without importing external projects.')
    return count

if __name__=='__main__':replay('--export' in sys.argv)
