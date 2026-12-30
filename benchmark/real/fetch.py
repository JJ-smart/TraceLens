"""Fetch public repositories with no checkout. Never installs upstream packages."""
import subprocess
from .reproduce import CASES,WORK,git

def main():
    WORK.mkdir(parents=True,exist_ok=True)
    for project in sorted({r['project'] for r in CASES}):
        folder=WORK/project.split('/')[1]
        if not folder.exists():
            subprocess.run(['git','clone','--no-checkout','https://github.com/'+project+'.git',str(folder)],check=True,timeout=360)
        for row in CASES:
            if row['project']!=project:continue
            for key in ('fix','bug','base'):
                git(row,'cat-file','-e',row[key]+'^{commit}')
            assert git(row,'rev-parse',row['fix']+'^1').decode().strip()==row['bug']
            assert git(row,'rev-parse',row['bug']+'~30').decode().strip()==row['base']
        print('OK',project)

if __name__=='__main__':main()
