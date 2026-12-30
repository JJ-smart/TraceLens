from fastapi.testclient import TestClient
import unittest
from pathlib import Path
import json
from api import app
from tracelens_sdk import fingerprint

class Integration(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        self.data=self.client.get('/api/shipping').json()
    def test_new_sdk(self):
        response=self.client.post('/api/semantic',json=self.data)
        self.assertEqual(response.status_code,200)
        r=response.json()
        self.assertEqual(len(r['info']['edges']),2)
        self.assertEqual(r['rows'][0]['line'],17)
        self.assertEqual(r['missing_sites'],0)
    def test_malformed_caller(self):
        r=self.data['cases'][0]
        r['candidate']['source']['children'][0]['called_from']=999
        del r['binding']
        r['binding']=fingerprint(r)
        self.assertEqual(self.client.post('/api/semantic',json=self.data).status_code,422)
    def test_no_contrast(self):
        self.data['cases']=self.data['cases'][:1]
        self.assertEqual(self.client.post('/api/semantic',json=self.data).status_code,422)
    def test_old_snapshot(self):
        for r in self.data['cases']:
            r.pop('binding')
            r.pop('context',None)
            def remove(node):
                node.pop('called_from',None)
                for child in node.get('children',[]):remove(child)
            for side in ('candidate','baseline'):remove(r[side]['source'])
            r['binding']=fingerprint(r)
        response=self.client.post('/api/semantic',json=self.data)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['info']['edges'],[])
        self.assertGreater(response.json()['missing_sites'],0)
    def test_context_bound(self):
        self.data['cases'][0]['context']='changed'
        self.assertEqual(self.client.post('/api/semantic',json=self.data).status_code,422)
    def test_empty_sources(self):
        d=self.client.get('/api/sample').json()
        self.assertEqual(self.client.post('/api/semantic',json=d).status_code,422)
