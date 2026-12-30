"""Replays use original upstream tests. Import this module from the root."""
import json,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
from ..real import reproduce as original

HERE=Path(__file__).resolve().parent
CACHE=HERE.parents[1]/'local'/'semantic'
DEV=[r for r in json.loads((original.HERE/'results.json').read_text(encoding='utf8'))['rows'] if not r['reason']]


_prepare=original.prepare

def prepare(r,slot,dest):
    _prepare(r,slot,dest)
    if r['project']=='dateutil/dateutil' and b'from ._common import' in (dest/'test_case.py').read_bytes():
        (dest/'__init__.py').write_text('',encoding='utf8')
        helper=r['test'].rsplit('/',1)[0]+'/_common.py'
        (dest/'_common.py').write_bytes(original.git(r,'show',r['fix']+':'+helper))
    if r['project']=='dgilland/pydash':
        (dest/'__init__.py').write_text('',encoding='utf8')
        (dest/'helpers.py').write_bytes(original.git(r,'show',r['fix']+':tests/helpers.py'))
    if r['project']=='jmespath/jmespath.py':
        (dest/'tests').mkdir()
        (dest/'tests/__init__.py').write_bytes(original.git(r,'show',r['fix']+':tests/__init__.py'))


def run(records,slots):
    original.prepare=prepare
    original.CACHE=CACHE
    original.HERE=HERE
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(original.run,r,s) for r in records for s in slots]
        for job in as_completed(jobs):print(job.result(),flush=True)


if __name__=='__main__':
    if 'dev' in sys.argv:
        run(DEV,['bug'])
    else:
        records=json.loads((HERE/'manifest.json').read_text(encoding='utf8'))
        run([r for r in records if len(sys.argv)==1 or r['id'] in sys.argv[1:]],['base','bug','fix'])
