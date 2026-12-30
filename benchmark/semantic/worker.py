"""Isolated pytest instrumentation. Collect no frame locals or model outputs."""
import inspect
import json
from pathlib import Path
import random
import re
import sys
import traceback
import pytest

root=Path.cwd()
lib=root/'lib'
sys.path.insert(0,str(lib))
files={str(f):f.relative_to(lib).as_posix() for f in lib.rglob('*.py')}
tests={}
random.seed(1234)


def tokens(s):
    chunks=re.sub(r'([a-z])([A-Z])',r'\1 \2',str(s))
    return sorted(set(re.findall(r'[a-z]{2,}',chunks.lower())))


def function(frame):
    code=frame.f_code
    return f'{files[code.co_filename]}:{code.co_firstlineno}:{code.co_qualname}'


class Recorder:
    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_call(self,item):
        owners=set()
        edges=set()
        roots=set()
        def record(frame,event,arg):
            if event=='line':
                owners.add((files[frame.f_code.co_filename],frame.f_lineno,function(frame)))
            return record
        def select(frame,event,arg):
            if frame.f_code.co_filename not in files:
                return
            caller=frame.f_back
            if caller and caller.f_code.co_filename in files:
                edges.add((function(caller),caller.f_lineno,function(frame)))
            else:
                roots.add(function(frame))
            return record
        previous=sys.gettrace()
        sys.settrace(select)
        try:
            yield
        finally:
            sys.settrace(previous)
        tests[item.nodeid]=dict(hits=sorted({(p,n) for p,n,_ in owners}),owners=sorted(owners),
                                 edges=sorted(edges),roots=sorted(roots))

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_makereport(self,item,call):
        outcome=yield
        report=outcome.get_result()
        if report.when!='call' and report.passed:
            return
        d=tests.setdefault(item.nodeid,{})
        d['status']=report.outcome if report.when=='call' else report.when+'-'+report.outcome
        if not report.failed or not call.excinfo:
            return
        exc=call.excinfo.value
        contexts=[item.nodeid.split('[')[0].replace('test_case.py',''),type(exc).__name__]
        message=str(exc).splitlines()
        if message:
            contexts.append(message[0][:250])
        stack=[]
        for frame,n in traceback.walk_tb(exc.__traceback__):
            src=frame.f_code.co_filename
            if src in files:
                stack.append((function(frame),n))
            elif Path(src).name=='test_case.py':
                lines=(root/'test_case.py').read_text(encoding='utf8').splitlines()
                if 0<n<=len(lines):
                    contexts.append(lines[n-1][:300])
        d['query']=tokens(' '.join(contexts))
        d['stack']=stack
        d['exc']=type(exc).__name__


if __name__=='__main__':
    code=pytest.main(['-q','--disable-warnings','--noconftest','-p','no:cacheprovider','--tb=short',
                      'test_case.py','-k',sys.argv[1]],plugins=[Recorder()])
    (root/'actual.json').write_text(json.dumps(tests,ensure_ascii=False),encoding='utf8')
    sys.exit(code)
