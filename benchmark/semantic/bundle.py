"""Bundle only project-authored experiments and measured data. Exclude environments and clones."""
from pathlib import Path
import csv,json,shutil,subprocess,sys,tempfile,zipfile
from benchmark.semantic.holdout import verify
from benchmark.semantic.assess import HERE

def deliver(out):
    verify()
    out.mkdir(parents=True,exist_ok=True)
    root=HERE.parents[1]
    package=out/'TraceLens-3.0-Evaluation.zip'
    with zipfile.ZipFile(package,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for section in ('semantic','real'):
            for file in sorted((root/'benchmark'/section).iterdir()):
                if file.is_file() and file.suffix in {'.py','.json','.csv','.md','.txt','.sha256','.html'}:
                    z.write(file,file.relative_to(root).as_posix())
        for name in ('__init__','run','fixtures','adaptive','adaptive_fixtures','hybrid','hybrid_fixtures'):
            z.write(root/'benchmark'/(name+'.py'),'benchmark/'+name+'.py')
        for name in ('test_real.py','test_semantic.py'):
            z.write(root/name,name)
        z.write(HERE/'README.md','README.md')
        z.write(HERE/'report.html','report.html')
    with zipfile.ZipFile(package) as z,tempfile.TemporaryDirectory() as tmp:
        assert z.testzip() is None
        z.extractall(tmp)
        for args in (['unittest','test_semantic','test_real'],['benchmark.semantic.offline']):
            subprocess.run([sys.executable,'-B','-m',*args],cwd=tmp,check=True,timeout=60)
    for name,target in [('report.html','TraceLens-3.0.html'),('metrics.csv','TraceLens-3.0.csv'),('README.md','TraceLens-3.0.md')]:
        shutil.copy2(HERE/name,out/target)
    print(package,package.stat().st_size)
if __name__=='__main__':deliver(Path(sys.argv[1]))
