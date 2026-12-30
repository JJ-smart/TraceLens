import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from api import app
import runner


class LocalJobs(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)
        for change in [patch.object(runner,'STORE',self.path),
                       patch.object(runner,'CONFIG',self.path/'projects.json'),
                       patch.object(runner,'active',None),
                       patch.object(runner,'commits',return_value=[{'sha':'a'*40},{'sha':'b'*40}])]:
            change.start()
            self.addCleanup(change.stop)
        runner.write(runner.CONFIG,{'local':{'repo':'example','tests':'.'}})
        self.client=TestClient(app,base_url='http://localhost',client=('127.0.0.1',35000))
        self.url='/api/local/jobs'
        self.headers={'X-TraceLens':'runner'}
        self.params=dict(project='local',base='a'*40,head='b'*40,verify=True)

    def test_access(self):
        self.assertEqual(self.client.get(self.url).status_code,403)
        self.assertEqual(self.client.get(self.url,headers={**self.headers,'Origin':'https://example.org'}).status_code,403)

    def test_invalid(self):
        for change,status in [({'project':'unlisted'},404),({'base':'x'},422),({'base':'b'*40},422)]:
            self.assertEqual(self.client.post(self.url,json={**self.params,**change},headers=self.headers).status_code,status)

    def test_double_submit_and_interruption(self):
        with patch.object(runner,'threading') as threads:
            response=self.client.post(self.url,json=self.params,headers=self.headers)
            self.assertEqual(response.status_code,202)
            duplicate=self.client.post(self.url,json=self.params,headers=self.headers)
            self.assertEqual(duplicate.status_code,409)
            threads.Thread.return_value.start.assert_called_once()
        runner.active=None
        url=self.url+'/'+response.json()['id']
        self.assertEqual(self.client.get(url,headers=self.headers).json()['status'],'error')

    def test_cancel_targets_active_job_only(self):
        with patch.object(runner,'threading'):
            key=self.client.post(self.url,json=self.params,headers=self.headers).json()['id']
            try:
                url=self.url+'/'+key
                self.assertEqual(self.client.post(self.url+'/'+'0'*32+'/cancel',headers=self.headers).status_code,409)
                self.assertFalse(runner.cancel.is_set())
                self.assertEqual(self.client.post(url+'/cancel',headers=self.headers).status_code,202)
                self.assertTrue(self.client.get(url,headers=self.headers).json()['cancelling'])
            finally:
                runner.cancel.clear()
