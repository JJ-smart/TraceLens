"""Build a temporary standalone repository and measure a boundary regression."""
from pathlib import Path
import subprocess
import tempfile
import sys


import json

def create_demo(root):
    root.mkdir()
    def git(*args):
        subprocess.run(['git','-c','user.name=TraceLens','-c','user.email=demo@example.invalid',
                        '-c','commit.gpgsign=false',*args],cwd=root,check=True)
    git('init','-q')
    (root/'test_shop.py').write_text("""import pytest
from shop import quote, credits

@pytest.mark.parametrize('amount,fee', [(9899,800),(9900,0),(9901,0)])
def test_delivery(amount,fee):
    assert quote(amount)==fee

@pytest.mark.parametrize('amount', [100,300,500])
def test_credits(amount):
    assert credits(amount)==amount//100
""",encoding='utf8')
    for op in ['>=','>']:
        (root/'shop.py').write_text(f"""def fee(amount):
    if amount {op} 9900:
        return 0
    return 800

def quote(amount):
    return fee(amount)

def credits(amount):
    return amount//100
""",encoding='utf8')
        git('add','shop.py','test_shop.py')
        git('commit','-qm','delivery '+op)
if __name__=='__main__':
    temporary=tempfile.TemporaryDirectory()
    root=Path(temporary.name)/'parcel-demo'
    create_demo(root)
    output=root.parent/'report.json'
    subprocess.run([sys.executable,'-B','local_run.py',str(root),'--verify-all','--out',str(output)],check=True)
    result=json.loads(output.read_text(encoding='utf8'))
    assert len(result['cases'])==6 and result['verified']
    assert sum(c['selected'] for c in result['cases'])==3
    assert [c['id'] for c in result['cases'] if c['result']=='failed']==['test_shop.py::test_delivery[9900-0]']
    assert not any(c['audit']=='failed' and not c['selected'] for c in result['cases'])
    assert result['ranking'][0]['line']==2
    if '--update-demo' in sys.argv:
        Path('frontend/local-demo.json').write_bytes(output.read_bytes())
    print('TraceLens demo verified')
