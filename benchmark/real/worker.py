"""Run the upstream tests in a fresh interpreter, measuring application code only."""
from pathlib import Path
import json, sys, random
import pytest

root=Path.cwd()
lib=root/'lib'
sys.path.insert(0,str(lib))
files={str(f):f.relative_to(lib).as_posix() for f in lib.rglob('*.py')}
results={}
random.seed(1234)


class Measure:
    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_call(self,item):
        hits=set()
        def record(frame,event,arg):
            if event=='line':
                hits.add((files[frame.f_code.co_filename],frame.f_lineno))
            return record
        def select(frame,event,arg):
            if frame.f_code.co_filename in files:
                return record
        old=sys.gettrace()
        sys.settrace(select)
        try:
            yield
        finally:
            sys.settrace(old)
        results[item.nodeid]={'hits':sorted(hits)}

    def pytest_runtest_logreport(self,report):
        d=results.setdefault(report.nodeid,{})
        if report.when=='call' or report.outcome!='passed':
            d['status']=report.outcome if report.when=='call' else report.when+'-'+report.outcome
            if report.failed:
                d['exception']=report.longreprtext.splitlines()[-1].split(':')[-1][:90]


if __name__=='__main__':
    code=pytest.main(['-q','--disable-warnings','--noconftest','-p','no:cacheprovider','--tb=short',
                      'test_case.py','-k',sys.argv[1]],plugins=[Measure()])
    (root/'actual.json').write_text(json.dumps(results,ensure_ascii=False),encoding='utf8')
    sys.exit(code)
