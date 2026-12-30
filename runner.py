"""Native-only job runner. Projects are enrolled at the terminal by their owner."""
from pathlib import Path
from datetime import datetime, timezone
import json
import os
import subprocess
import sys
import threading
import uuid
import time
import tempfile
from job_process import run_owned

ROOT=Path(__file__).resolve().parent
STORE=ROOT/"local"/"runner"
CONFIG=STORE/"projects.json"


def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.'+uuid.uuid4().hex)
    tmp.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
    tmp.replace(path)


def projects():
    return json.loads(CONFIG.read_text(encoding='utf8')) if CONFIG.exists() else {}


def commits(repo):
    data=subprocess.check_output(['git','-C',str(repo),'log','-30','--first-parent',
                                  '--format=%H %s','HEAD'],timeout=12)
    return [dict(sha=line[:40],title=line[41:]) for line in data.decode('utf8','replace').splitlines()]


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('repo',help='Git root, or --demo via the reserved name :demo')
    parser.add_argument('--tests',default='.')
    args=parser.parse_args()
    if args.repo==':demo':
        from demo_local import create_demo
        STORE.mkdir(parents=True,exist_ok=True)
        repo=STORE/'parcel-demo'
        if not repo.exists():
            create_demo(repo)
    else:
        repo=Path(args.repo).resolve(strict=True)
    if not (repo/'.git').exists() or len(commits(repo))<2:
        parser.error('Select a Git root with at least two commits')
    tests=(repo/args.tests).resolve(strict=True).relative_to(repo)
    if str(tests).startswith('-'):
        parser.error('Invalid test directory')
    import pytest
    entries=projects()
    key=next((k for k,v in entries.items() if v['repo']==str(repo)),uuid.uuid4().hex)
    entries[key]=dict(repo=str(repo),python=sys.executable,tests=str(tests))
    write(CONFIG,entries)
    print('Registered',repo.name)
    sys.exit()


from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel


def local_only(request:Request):
    host=request.headers.get('host','')
    if request.client.host not in ('127.0.0.1','::1') or host.split(':')[0] not in ('localhost','127.0.0.1'):
        raise HTTPException(403,'仅限本机')
    if request.headers.get('origin','http://'+host)!='http://'+host or request.headers.get('x-tracelens')!='runner':
        raise HTTPException(403,'请使用本机工作台')


router=APIRouter(prefix='/api/local',dependencies=[Depends(local_only)])
lock=threading.Lock()
active=None
cancel=threading.Event()
started_clock=0.0


class Job(BaseModel):
    project:str
    base:str
    head:str
    verify:bool=True


@router.get('/projects')
def available():
    result=[]
    for key,p in projects().items():
        try:
            versions=commits(p['repo'])
        except (OSError,subprocess.SubprocessError):
            versions=[]
        result.append(dict(id=key,name=Path(p['repo']).name,commits=versions,tests=p['tests']))
    return result


def execute(folder,p,job,state):
    global active
    try:
        command=[p['python'],'-B',str(ROOT/'local_run.py'),p['repo'],'--base',job.base,
                 '--head',job.head,'--out',str(folder/'report.json'),'--progress',str(folder/'progress.txt'),
                 '--tests',p['tests']]
        if job.verify:
            command.append('--verify-all')
        env={k:v for k,v in os.environ.items() if k.upper() in (
            'PATH','SYSTEMROOT','WINDIR','COMSPEC','TEMP','TMP','SYSTEMDRIVE','LANG','USERPROFILE','HOME')}
        env.update(PYTHONUTF8='1',PYTHONDONTWRITEBYTECODE='1')
        env['PYTHONUNBUFFERED']='1'
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            env['TMPDIR']=env['TEMP']=env['TMP']=tmp
            with (folder/'run.log').open('w',encoding='utf8') as log:
                run_owned(command,folder,env,log,cancel)
        state['status']='done'
    except (OSError,subprocess.SubprocessError) as exc:
        state.update(status='error',error=f'{type(exc).__name__}，请查看 local/runner/{folder.name}/run.log')
    finally:
        with lock:
            if cancel.is_set():
                state['status']='cancelled'
                state.pop('error',None)
            state['elapsed']=round(time.monotonic()-started_clock,2)
            state['finished']=datetime.now(timezone.utc).isoformat()
            active=None
            write(folder/'state.json',state)


@router.post('/jobs',status_code=202)
def start(job:Job):
    global active,started_clock
    p=projects().get(job.project)
    if not p:
        raise HTTPException(404,'未登记项目')
    allowed={v['sha'] for v in commits(p['repo'])}
    if job.base==job.head or not {job.base,job.head}<=allowed:
        raise HTTPException(422,'请重新选择两个不同提交')
    with lock:
        if active:
            raise HTTPException(409,'已有任务正在执行')
        key=uuid.uuid4().hex
        folder=STORE/key
        state=dict(id=key,name=Path(p['repo']).name,status='running',started=datetime.now(timezone.utc).isoformat(),**job.model_dump())
        write(folder/'state.json',state)
        started_clock=time.monotonic()
        cancel.clear()
        active=key
        threading.Thread(target=execute,args=(folder,p,job,state.copy()),daemon=True).start()
    return state


@router.get('/jobs')
def history():
    with lock:
        rows=[]
        for path in STORE.glob('*/state.json'):
            state=json.loads(path.read_text(encoding='utf8'))
            if state['status']=='running' and state['id']!=active:
                state.update(status='error',error='服务重启，任务中断')
            rows.append(state)
    return sorted(rows,key=lambda r:r['started'],reverse=True)[:30]


@router.post('/jobs/{key}/cancel',status_code=202)
def cancel_job(key:uuid.UUID):
    with lock:
        if active!=key.hex:
            raise HTTPException(409,'此任务已结束或已切换')
        cancel.set()
    return {'status':'cancelling'}


@router.get('/jobs/{key}')
def read_job(key:uuid.UUID):
    folder=STORE/key.hex
    state=next((r for r in history() if r['id']==key.hex),None)
    if not state:
        raise HTTPException(404,'任务不可用')
    with lock:
        if active==key.hex:
            state['elapsed']=round(time.monotonic()-started_clock,2)
            state['cancelling']=cancel.is_set()
    logfile=folder/'run.log'
    if logfile.exists():
        with logfile.open('rb') as log:
            log.seek(max(0,os.fstat(log.fileno()).st_size-16000))
            state['log']=log.read(16000).decode('utf8','replace')
    progress=folder/'progress.txt'
    state['steps']=progress.read_text(encoding='utf8',errors='replace').splitlines() if progress.exists() else []
    if state['status']=='done':
        state['report']=json.loads((folder/'report.json').read_text(encoding='utf8'))
    return state
