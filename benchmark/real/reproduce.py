"""Prepare pinned pure Python source snapshots. Does not install any upstream project."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
import io,json,os,sys,subprocess,tempfile,zipfile
HERE=Path(__file__).resolve().parent
WORK=HERE.parents[1]/'local'/'real'
CACHE=WORK/'replays'
CASES=json.loads((HERE/'manifest.json').read_text(encoding='utf8'))
def git(r,*args):
    return subprocess.check_output(['git','-C',str(WORK/r['project'].split('/')[1]),*args],timeout=35)

def prepare(r,slot,dest):
    test=git(r,'show',r['fix']+':'+r['test'])
    (dest/'test_case.py').write_bytes(test)
    pkg=r['package']
    zdata=git(r,'archive','--format=zip',r[slot])
    with zipfile.ZipFile(io.BytesIO(zdata)) as z:
        for name in z.namelist():
            if not (name.startswith(pkg+'/') or name==pkg+'.py') or not name.endswith('.py'):
                continue
            output=dest/'lib'/name.removeprefix('src/')
            output.parent.mkdir(exist_ok=True,parents=True)
            output.write_bytes(z.read(name))
    if pkg=='src/humanize':
        metadata=dest/'lib/humanize-0.0.dev0.dist-info'
        metadata.mkdir(exist_ok=True)
        (metadata/'METADATA').write_text('Name: humanize\nVersion: 0.0.dev0\n',encoding='utf8')
        info=dest/'lib/humanize/_version.py'
        if not info.exists():
            info.write_text('__version__ = "0.0.dev0"\n',encoding='utf8')

def run(r,slot):
    filename=r['id']+'-'+slot
    dest=CACHE/filename
    dest.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        sandbox=Path(tmp)
        prepare(r,slot,sandbox)
        return execute(r,slot,dest,sandbox,filename)


def execute(r,slot,dest,sandbox,filename):
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','TEMP','TMP','COMSPEC','LANG','SYSTEMDRIVE')}
    env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONUTF8='1',PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1')
    try:
        job=subprocess.run([sys.executable,'-B','-s',str(HERE/'worker.py'),r['selector']],cwd=sandbox,
                           capture_output=True,timeout=40,env=env)
        msg=(job.stdout+job.stderr).decode('utf8','replace')
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(filename+' timed out') from exc
    import shutil
    run_data=sandbox/'actual.json'
    if not run_data.exists() or job.returncode not in (0,1,2,5):
        raise RuntimeError(filename+' '+msg[-300:])
    (dest/'actual.json').write_bytes(run_data.read_bytes())
    # Cached sources must match the pinned run exactly.
    sources=sandbox/'lib'
    if (dest/'lib').exists():
        for f in (dest/'lib').rglob('*.py'):
            if not (sources/f.relative_to(dest/'lib')).exists():
                raise RuntimeError('Stale source file: '+str(f))
    shutil.copytree(sources,dest/'lib',dirs_exist_ok=True)
    (dest/'test.log').write_text(msg,encoding='utf8')
    return filename+' '+str(msg[-100:].strip().splitlines()[-1:])

if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=4) as ex:
        pending=[ex.submit(run,r,s) for r in CASES if len(sys.argv)==1 or r['id'] in sys.argv[1:] for s in ('fix','bug','base')]
        for f in as_completed(pending):
            print(f.result(),flush=True)
