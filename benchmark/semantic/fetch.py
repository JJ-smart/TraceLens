"""Fetch only the public repositories pinned in the independent manifest."""
from .holdout import verify
from .replay import HERE
from ..real.reproduce import WORK,git
import subprocess,json

def main():
    verify()
    records=json.loads((HERE/'manifest.json').read_text(encoding='utf8'))
    WORK.mkdir(exist_ok=True,parents=True)
    for project in sorted({r['project'] for r in records}):
        folder=WORK/project.split('/')[1]
        if not folder.exists():
            subprocess.run(['git','clone','--no-checkout','https://github.com/'+project+'.git',str(folder)],check=True,timeout=420)
        for r in records:
            if r['project']==project:
                assert git(r,'rev-parse',r['fix']+'^1').decode().strip()==r['bug']
                assert git(r,'rev-parse',r['bug']+'~30').decode().strip()==r['base']
        print('OK',project)
if __name__=='__main__': main()
