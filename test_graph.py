from repo_graph import index
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
import api


class GraphChecks(TestCase):
    def test_aliases(self):
        files={'src/pkg/a.py':'from .b import f as run\nimport pkg.b as lib\ndef a(): run()\ndef b(): lib.f()\ndef c(run): run()', 'src/pkg/b.py':'def f(): pass'}
        nodes,edges=index(files)
        self.assertEqual(edges,[('src/pkg/a.py:3','src/pkg/b.py:1'),('src/pkg/a.py:4','src/pkg/b.py:1')])

    def test_methods(self):
        _,edges=index({'a.py':'class C:\n def f(self): self.g()\n def g(self): pass\n @classmethod\n def h(cls): cls.g()'})
        self.assertEqual(edges,[('a.py:2','a.py:3'),('a.py:5','a.py:3')])

    def test_reopen(self):
        obj=dict(repo='example/repo',sha='a'*40,files=1,nodes=[],edges=[])
        with TemporaryDirectory() as tmp,patch.object(api,'DB',Path(tmp)/'temp.sqlite'),patch('repo_graph.import_repo',return_value=obj):
            with TestClient(api.app) as client:
                for _ in range(2):
                    self.assertEqual(client.post('/api/repos/graph',json={'repo':obj['repo']}).json(),obj)
                history=client.get('/api/repos/history').json()
                self.assertEqual(len(history),1)
                self.assertEqual(client.get('/api/repos/history/1').json(),obj)
                self.assertEqual(client.get('/api/repos/history/2').status_code,404)

    def test_test_import(self):
        nodes,edges=index({'src/pkg/__init__.py':'from .mod import double','src/pkg/mod.py':'def double(x):return 2*x'},
                          {'tests/test_math.py':'import pkg\ndef test_double():assert pkg.double(2)==4'})
        self.assertEqual(edges,[('tests/test_math.py:2','src/pkg/mod.py:1')])
