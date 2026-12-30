"""Run with a trusted project's Python and installed test dependencies."""
import argparse
import difflib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

HERE = Path(__file__).resolve()


def snapshot(repo, ref, dest):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], timeout=90)
    sha = git("rev-parse", "--verify", "--end-of-options", ref+"^{commit}").decode().strip()
    archive = dest.with_suffix(".zip")
    git("archive", "--format=zip", "--output="+str(archive), sha)
    with ZipFile(archive) as z:
        z.extractall(dest)
    return sha


def run_tests(root, selected, pytest_args):
    import pytest
    from benchmark.semantic import worker
    files = {str(p): p.relative_to(root).as_posix() for p in root.rglob("*.py")
             if not is_test(p.relative_to(root))}
    worker.files = files
    sys.path[:0] = [str(root),str(root/"src")]

    class Filter:
        def pytest_runtest_logstart(self,nodeid,location):
            print('RUN',nodeid,flush=True)

        def pytest_runtest_logreport(self,report):
            if report.when=='call':
                print(report.outcome.upper(),report.nodeid,round(report.duration,3),'s',flush=True)

        def pytest_collection_modifyitems(self, session, config, items):
            if selected is None:
                return
            found = {i.nodeid for i in items}
            if not selected.issubset(found):
                raise pytest.UsageError("Collected test IDs changed")
            keep = [i for i in items if i.nodeid in selected]
            config.hook.pytest_deselected(items=[i for i in items if i.nodeid not in selected])
            items[:] = keep

    status = pytest.main(["-q","-p","no:cacheprovider","--tb=short",*pytest_args],
                         plugins=[worker.Recorder(),Filter()])
    if status not in (0,1) or not worker.tests:
        raise SystemExit("pytest collection or run failed")
    if any(t.get("status") not in ("passed","failed") for t in worker.tests.values()):
        raise SystemExit("Skipped or incomplete tests. Narrow --tests to a runnable suite.")
    return worker.tests


def is_test(path):
    return ("tests" in path.parts or "test" in path.parts or path.name=="conftest.py"
            or path.name.startswith("test_") or path.name.endswith("_test.py"))


def execute(root, selected, tests):
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"run.json"
        path.write_text(json.dumps([selected,tests]),encoding="utf8")
        subprocess.run([sys.executable,"-B",str(HERE),"--worker",str(path)],
                       cwd=root,timeout=300,check=True)
        return json.loads(path.read_text(encoding="utf8"))


def changes(left,right):
    old=set()
    new=set()
    fallback=[]
    files={}
    for path in sorted(set(left)|set(right)):
        a,b=left.get(path,''),right.get(path,'')
        if a==b:
            continue
        files[path]=[]
        if is_test(Path(path)) or not path.endswith(".py"):
            fallback.append("测试或非 Python 文件变化")
            continue
        for tag,i,j,k,l in difflib.SequenceMatcher(None,a.splitlines(),b.splitlines(),autojunk=False).get_opcodes():
            if tag=='equal':
                continue
            if i==j:
                fallback.append("新增行缺少基准覆盖")
            old.update((path,n) for n in range(i+1,j+1))
            new.update((path,n) for n in range(k+1,l+1))
            files[path].append(dict(before=[i+1,j] if j>i else [],after=[k+1,l] if l>k else []))
    return old,new,files,fallback


def binary_digest(path):
    import hashlib
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def collect(root):
    return {p.relative_to(root).as_posix():(p.read_bytes().decode('utf8','replace') if p.suffix=='.py' else binary_digest(p))
            for p in root.rglob('*') if p.is_file()}


def plan(old,changed,reasons):
    hits={key: sorted(set(map(tuple,t['hits'])) & changed) for key,t in old.items()}
    covered={loc for values in hits.values() for loc in values}
    reasons=list(reasons)
    if changed-covered:
        reasons.append("基准未覆盖部分变更行")
    if not covered:
        reasons.append("没有可匹配的基准执行行")
    selected=[k for k,v in hits.items() if reasons or v or old[k]['status']=='failed']
    return selected,hits,sorted(set(reasons))


def compare(repo,base,head,tests,verify,progress=lambda message: None):
    from benchmark.semantic.scoring import rank
    started=time.monotonic()
    stages=[]
    notify=progress
    def progress(message):
        stages.append(dict(name=message,start=time.monotonic()-started))
        notify(message)
    with tempfile.TemporaryDirectory() as tmp:
        a,b=Path(tmp)/'before',Path(tmp)/'after'
        progress("导出两版 Git 快照")
        left,right=snapshot(repo,base,a),snapshot(repo,head,b)
        before,after=collect(a),collect(b)
        old_lines,new_lines,files,reasons=changes(before,after)
        progress("运行基准测试")
        previous=execute(a,None,tests)
        progress("根据变更行选择测试")
        selected,hits,reasons=plan(previous,old_lines,reasons)
        full=len(selected)==len(previous)
        progress("运行候选版选测")
        actual=execute(b,None if full else selected,tests)
        if not full and set(actual)!=set(selected):
            raise ValueError("选测编号不一致")
        if verify and not full:
            progress("全量复核候选版")
        audit=execute(b,None,tests) if verify and not full else actual if full else None
        if audit is not None and any(k not in audit or audit[k]['status']!=t['status'] for k,t in actual.items()):
            raise ValueError("选测和完整重跑结果不同，请排查顺序依赖")
        progress("汇总覆盖并定位故障")
        active=audit if audit is not None else actual
        paired={k:v for k,v in active.items() if k in previous}
        failed=[k for k,v in paired.items() if v['status']=='failed']
        ranking=[]
        if 0<len(failed)<len(paired):
            values,_=rank(paired,previous,after,new_lines)
            for (path,n),v in sorted(values.items(),key=lambda e:-e[1]['scores']['Fusion'])[:20]:
                ranking.append(dict(file=path,line=n,changed=v['changed'],scores=v['scores'],
                                    semantic=v['semantic'],graph=v['graph'],coverage=v['coverage']))
        def state(rows,key):
            return rows[key]['status'] if key in rows else None
        all_ids=sorted(set(previous)|set(active))
        cases=[dict(id=k,baseline=state(previous,k),selected=k in actual,
                    result=state(actual,k),audit=state(audit or {},k),hits=hits.get(k,[]),
                    error=active.get(k,{}).get('exc')) for k in all_ids]
        end=time.monotonic()-started
        for i,stage in enumerate(stages):
            next_time=stages[i+1]['start'] if i+1<len(stages) else end
            stage['seconds']=round(next_time-stage.pop('start'),4)
        return dict(stages=stages,seconds=round(end,3),schema='tracelens-local-1',project=repo.name,base=left,head=right,
                    changes=files,fallback=reasons,verified=audit is not None,cases=cases,ranking=ranking)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--progress',type=Path)
    parser.add_argument('--wait-start',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('repo',type=Path)
    parser.add_argument('--base',default='HEAD~1')
    parser.add_argument('--head',default='HEAD')
    parser.add_argument('--tests',nargs='+',default=['.'])
    parser.add_argument('--verify-all',action='store_true')
    parser.add_argument('--out',type=Path,default=Path('tracelens-run.json'))
    args=parser.parse_args()
    if args.wait_start and sys.stdin.buffer.read(1)!=b'1':
        raise SystemExit(2)
    if any(Path(x).is_absolute() or '..' in Path(x).parts or x.startswith('-') for x in args.tests):
        parser.error('测试路径必须位于仓库内')
    def progress(message):
        print('>>>',message,flush=True)
        if args.progress:
            with args.progress.open('a',encoding='utf8') as log:
                print(message,file=log)
    result=compare(args.repo.resolve(),args.base,args.head,args.tests,args.verify_all,progress)
    with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=args.out.parent,delete=False) as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
    os.replace(f.name,args.out)
    print(args.out, 'selected:',sum(c['selected'] for c in result['cases']), 'verified:',result['verified'])


if __name__=='__main__':
    if sys.argv[1:2]==['--worker']:
        path=Path(sys.argv[2])
        selected,params=json.loads(path.read_text(encoding='utf8'))
        result=run_tests(Path.cwd(),None if selected is None else set(selected),params)
        path.write_text(json.dumps(result),encoding='utf8')
    else:
        main()
