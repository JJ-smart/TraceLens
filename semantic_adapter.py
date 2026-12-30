"""Local adapter for user-supplied structured snapshots. Never imports or executes them."""
from collections import defaultdict
from difflib import SequenceMatcher
from benchmark.semantic.scoring import rank,terms
from compare import passes


class SparseFile(dict):
    """Translate one-based snapshot locations to sparse zero-based indexing."""
    def splitlines(self):
        return self


def adapt(batch):
    docs=defaultdict(SparseFile)
    baseline,tests={},{}
    snapshots={'baseline':{},'candidate':{}}
    seen_calls=missing_sites=0
    file_owner={}

    def visit(node,side,hit,owners,edges,parent=None):
        nonlocal seen_calls,missing_sites
        if ':' in node.file:
            raise ValueError('文件名不能带冒号')
        key=(node.file,node.function,node.start)
        found=snapshots[side].setdefault(key,node.lines)
        if found!=node.lines:
            raise ValueError('同一函数位置出现不同快照，请按版本拆分')
        name=f'{node.file}:{node.start}:{node.function}'
        if side=='candidate':
            for i,text in enumerate(node.lines,node.start):
                if docs[node.file].setdefault(i-1,text)!=text:
                    raise ValueError('同一文件行的源码不一致')
            for n in node.executed:
                if file_owner.setdefault((node.file,n),name)!=name:
                    raise ValueError('一行有多个归属函数，暂不支持重叠快照')
                hit.add((node.file,n))
                owners.add((node.file,n,name))
            if parent:
                seen_calls+=1
                if node.called_from is None:
                    missing_sites+=1
                else:
                    edges.add((parent,node.called_from,name))
        for child in node.children:
            visit(child,side,hit,owners,edges,name)

    for row in batch.cases:
        target=row.expected.model_dump()
        if not row.candidate.source or not row.baseline.source:
            raise ValueError('需要含有两版源码的 SDK 配对样本')
        hit,owners,edges=set(),set(),set()
        for side in ('baseline','candidate'):
            visit(getattr(row,side).source,side,hit,owners,edges)
        def outcome(obj):
            return 'passed' if passes(obj.model_dump(),target) else 'failed'
        baseline[row.id]={'status':outcome(row.baseline)}
        fields=[k for k in set(target['args'])|set(row.candidate.args)
                if target['args'].get(k)!=row.candidate.args.get(k)]
        query=terms(' '.join([row.id,target['tool'],*fields,row.context or '']))
        tests[row.id]=dict(status=outcome(row.candidate),hits=sorted(hit),owners=sorted(owners),
                           edges=sorted(edges),query=sorted(query),stack=[])
    changes=set()
    old=defaultdict(list)
    for (path,fn,start),code in snapshots['baseline'].items():
        old[path,fn].append((start,code))
    unknown=0
    for (path,fn,start),code in snapshots['candidate'].items():
        matches=old[path,fn]
        if len(matches)!=1:
            unknown+=1
            continue
        for action,_,_,a,b in SequenceMatcher(None,matches[0][1],code,autojunk=False).get_opcodes():
            if action!='equal':
                changes.update((path,start+j) for j in range(a,b))
    nfail=sum(t['status']=='failed' for t in tests.values())
    if not 0<nfail<len(tests):
        raise ValueError('需要同时包含通过和失败的用例')
    rows,info=rank(tests,baseline,docs,changes)
    if not rows:
        raise ValueError('失败记录没有执行行')
    ordered=sorted(rows.items(),key=lambda kv:(-kv[1]['scores']['Fusion'],kv[0]))
    return dict(info=info,missing_sites=missing_sites,unmatched=unknown,
                rows=[dict(file=p,line=n,code=docs[p][n-1],**e) for (p,n),e in ordered])
