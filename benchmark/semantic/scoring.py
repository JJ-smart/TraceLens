"""TraceLens 3.0. Deterministic, label-free ranking of actually executed lines."""
from collections import defaultdict,Counter
import math,re

STOP=set('the this that return if elif else with from class for and or not to in is it as of by on no an at from def try except import true false none self cls test tests case assert assertion error expected actual args input output value result equal should must got was are using use can'.split())
W_SEM=0.30
W_GRAPH=0.25


def terms(text):
    parts=re.findall('[a-z]{2,}',re.sub(r'([a-z])([A-Z])',r'\1 \2',text).lower())
    return {s[:-1] if s.endswith('s') and len(s)>4 and not s.endswith('ss') else s
            for s in parts if s not in STOP}


def semantic(documents,query):
    # Binary term frequency, IDF only over this failure's candidates.
    count=Counter(t for doc in documents.values() for t in doc)
    weights={t:(1+math.log((1+len(documents))/(1+n)))**2 for t,n in count.items()}
    def mass(words):
        return math.fsum(weights.get(t,0) for t in words)
    q=mass(query)
    return {loc:mass(doc&query)/math.sqrt(q*mass(doc)) if q and doc else 0.
            for loc,doc in documents.items()}


def spread(anchors,edges):
    """Two propagation rounds. Skip isolated nodes, favor caller ← callee."""
    neighbors=defaultdict(dict)
    for (caller,callee),n in sorted(edges.items()):
        if caller==callee:continue
        for a,b,factor in [(caller,callee,1.),(callee,caller,.5)]:
            neighbors[a][b]=neighbors[a].get(b,0)+n*factor
    state=dict(anchors)
    for _ in range(2):
        state={a:0.60*anchors.get(a,0)+0.40*math.fsum(state.get(b,0)*n for b,n in adj.items())/sum(adj.values())
               for a,adj in neighbors.items()}
    return state


def rank(tests,baseline,source,changes):
    """Only accepts buggy source, earlier statuses, earlier diff and observed tests."""
    source={p:s.splitlines() for p,s in source.items()}
    counts=defaultdict(lambda:[0,0])
    function_counts=defaultdict(lambda:[0,0])
    owners=defaultdict(set)
    edges=Counter()
    calls=defaultdict(set)
    stack=Counter()
    words=set()
    fail=fresh=0
    for key,item in tests.items():
        passed=item['status']=='passed'
        for loc in set(map(tuple,item['hits'])):
            counts[loc][int(passed)]+=1
        for fn in {fn for path,n,fn in item['owners']}:
            function_counts[fn][int(passed)]+=1
        if passed:continue
        fail+=1
        fresh+=baseline[key]['status']=='passed'
        words.update(terms(' '.join(item['query'])))
        for path,n,fn in item['owners']:
            owners[path,n].add(fn)
        for a,n,b in item['edges']:
            calls[a.split(':',1)[0],n].add(b)
        edges.update({(a,b) for a,n,b in item['edges']})
        stack.update({(fn.split(':',1)[0],n) for fn,n in item['stack']})
    if not fail or fail==len(tests):raise ValueError('Missing contrast')
    def och(pair):
        f,p=pair
        return f/math.sqrt(fail*(f+p))
    line_terms={loc:terms(source[loc[0]][loc[1]-1].split('#',1)[0]) for loc in owners}
    fn_terms={fn:terms(fn.split(':',2)[-1]) for fn,(f,p) in function_counts.items() if f}
    sim=semantic(line_terms,words)
    fsim=semantic(fn_terms,words)
    anchor={fn:och(function_counts[fn]) for fn in fn_terms}
    related=spread(anchor,edges)
    result={}
    for loc in sorted(owners):
        sem=.75*sim[loc]+.25*max(fsim[o] for o in owners[loc])
        context=max((related.get(o,0) for o in owners[loc]),default=0)
        link=max((related.get(o,0) for o in calls[loc]),default=0)
        graph=.45*context+.30*link+.25*stack[loc]/fail
        base=och(counts[loc])
        prior=base*(1+(.35*fresh/fail if loc in changes else 0))
        scores={'Ochiai':base,'Adaptive':prior,'Text':prior*(1+W_SEM*sem),
                'Graph':prior*(1+W_GRAPH*graph),'Fusion':prior*(1+W_SEM*sem+W_GRAPH*graph)}
        result[loc]=dict(scores={m:round(v,12) for m,v in scores.items()},
                         tokens=sorted(line_terms[loc]&words),owners=sorted(owners[loc]),
                         calls=sorted(calls[loc]),coverage=counts[loc],changed=loc in changes,
                         stack=stack[loc],semantic=round(sem,6),graph=round(graph,6))
    return result,dict(query=sorted(words),fail=fail,fresh=fresh,
                       edges=[[a,b,n] for (a,b),n in sorted(edges.items())])

