import json, unittest, tempfile, sys
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import api
from shipping_demo import original
from tracelens_sdk import capture

class SDK(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(api.app)
        self.data=self.client.get('/api/shipping').json()
        self.data['name']='shipping'
    def test_capture(self):
        self.assertEqual(capture(original,9900)['args']['fee'],0)
        with self.assertRaises(TypeError):
            capture(original,None)
        self.assertIsNone(sys.gettrace())
    def test_saved(self):
        with tempfile.TemporaryDirectory() as tmp,patch('api.DB',Path(tmp)/'test.sqlite'):
            self.assertEqual(self.client.post('/api/runs',json=self.data).status_code,201)
            saved=self.client.get('/api/runs/1').json()
            self.assertEqual(saved['input'],self.data)
            self.assertEqual(saved['result']['counts']['退步'],1)
            self.assertEqual(self.client.post('/api/compare',json=saved['input']).status_code,200)
    def test_binding(self):
        self.data['cases'][0]['baseline']['args']['fee']=999
        self.assertEqual(self.client.post('/api/compare',json=self.data).status_code,422)
    def test_bounds(self):
        self.data['cases'][0]['candidate']['source']['executed']=[99999]
        self.assertEqual(self.client.post('/api/compare',json=self.data).status_code,422)

class TreeChecks(unittest.TestCase):
    def test_tree(self):
        from shipping_demo import snapshot,Legacy,Updated
        for fn,expected in [(Legacy.fee,0),(Updated.fee,800)]:
            r=snapshot(9900,fn)
            self.assertEqual(r['args']['fee'],expected)
            child=r['source']['children'][0]
            self.assertEqual(child['function'],'quote')
            self.assertEqual(child['children'][0]['function'],'fee')
            self.assertTrue(child['children'][0]['executed'])

    def test_nested_binding(self):
        d=api.shipping().model_dump()
        d['cases'][0]['candidate']['source']['children'][0]['lines'][0]='altered'
        self.assertEqual(TestClient(api.app).post('/api/compare',json=d).status_code,422)

    def test_legacy(self):
        data=json.loads(Path('shipping.json').read_text(encoding='utf8'))
        self.assertEqual(TestClient(api.app).post('/api/compare',json=data).status_code,200)

    def test_repeat_and_ignore(self):
        from tracelens_sdk import capture_tree
        def add(v):
            return v+1
        def process():
            return {'tool':'calc','args':{'n':add(add(0))}}
        r=capture_tree([add],process)
        self.assertEqual(len(r['source']['children']),2)
        self.assertNotIn('children',capture(process)['source'])
