"""Local integration checks against a private, temporary two-commit Git repository."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from demo_local import create_demo

def state(repo):
    def git(*args):
        return subprocess.check_output(['git','-C',str(repo),*args])
    return (git('rev-parse','HEAD'),git('status','--porcelain'),git('show-ref'),
            {p.name:p.read_bytes() for p in repo.iterdir() if p.is_file()})

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    repo=root/'parcel-demo'
    create_demo(repo)
    (repo/'untouched.txt').write_text('dirty worktree',encoding='utf8')
    original=state(repo)
    def run(name,base,head,expected,test='.'):
        out=root/name
        proc=subprocess.run([sys.executable,'-B','pr_analysis.py',str(repo),'--base',base,
                             '--head',head,'--out',str(out),'--tests',test],capture_output=True,timeout=60)
        assert proc.returncode==expected,(proc.returncode,proc.stderr)
        assert state(repo)==original
        print(name,expected)
        return out
    bad=run('regression','HEAD~1','HEAD',1)
    report=json.loads((bad/'report.json').read_text(encoding='utf8'))
    assert report['verified'] and len(report['cases'])==6
    assert sum(c['selected'] for c in report['cases'])==3
    assert report['ranking'][0]['line']==2
    assert '|6|3|1|1|0|0|0|' in (bad/'summary.md').read_text(encoding='utf8')
    good=run('recovery','HEAD','HEAD~1',0)
    assert '|6|3|0|0|1|0|0|' in (good/'summary.md').read_text(encoding='utf8')
    for name,ref,tests in [('invalid','missing','.'),('identical','HEAD','.'),('collect','HEAD~1','missing_tests')]:
        out=run(name,ref,'HEAD',2,tests)
        assert (out/'summary.md').exists() and not (out/'report.json').exists()
    run('regression','HEAD','HEAD~1',2)
    assert json.loads((bad/'report.json').read_text(encoding='utf8'))==report
    print('read-only checks passed')
