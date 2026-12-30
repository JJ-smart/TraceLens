import unittest
from fastapi.testclient import TestClient
from api import app

class Checks(unittest.TestCase):
    def setUp(self):
        self.http=TestClient(app)
        self.data=self.http.get("/api/sample").json()

    def post(self):
        return self.http.post("/api/compare", json=self.data)

    def test_history(self):
        r=self.post().json()
        self.assertEqual(r["counts"],{"改善":2,"退步":4,"保持正确":4,"仍有错误":0})
        self.assertEqual(r["cases"][2]["first_difference"]["stage"],"规则解析")

    def test_new_case(self):
        expected=dict(tool="search",args={"n":7},missing=[])
        ok=dict(expected,trace=dict(rule=None,merge=None))
        bad=dict(ok,args={"n":5},ok=True)
        self.data={"cases":[dict(id="S"+str(i),expected=expected,baseline=a,candidate=b)
                            for i,(a,b) in enumerate([(ok,bad),(bad,ok),(ok,ok),(bad,bad)])]}
        rows=self.post().json()["cases"]
        self.assertEqual([r["status"] for r in rows],["退步","改善","保持正确","仍有错误"])
        self.assertEqual(rows[0]["first_difference"]["stage"],"最终参数")
        self.assertIsNone(rows[2]["first_difference"])

    def test_duplicate(self):
        self.data["cases"].append(self.data["cases"][0])
        self.assertEqual(self.post().status_code,422)

    def test_invalid(self):
        del self.data["cases"][0]["expected"]
        self.assertEqual(self.post().status_code,422)
        self.data={"cases":[]}
        self.assertEqual(self.post().status_code,422)

    def test_pages(self):
        for path in ["/","/docs","/README.md","/evidence/results.json"]:
            self.assertEqual(self.http.get(path).status_code,200)
        self.assertEqual(self.http.get("/local/debugx/results.sqlite").status_code,404)

class History(unittest.TestCase):
    def test_roundtrip(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp, patch('api.DB',Path(tmp)/'test.sqlite'):
            with TestClient(app) as client:
                sample=client.get('/api/sample').json()
                sample['name']='演示'
                self.assertEqual(client.post('/api/runs',json=sample).status_code,201)
                sample['name']='  '
                self.assertEqual(client.post('/api/runs',json=sample).status_code,422)
            with TestClient(app) as client:
                self.assertEqual(len(client.get('/api/runs').json()),1)
                self.assertEqual(client.get('/api/runs/1').json()['result']['counts']['退步'],4)
                self.assertEqual(client.get('/api/runs/2').status_code,404)
