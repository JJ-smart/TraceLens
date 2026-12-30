import json
import math
import unittest
from benchmark.run import generate, evaluate, metric, scores, ROOT, METHODS

class BenchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases,cls.traces=generate()

    def test_both_groups(self):
        self.assertEqual(len(set(c['id'] for c in self.cases)),24)
        for c in self.cases:
            self.assertTrue(0<c['fail']<c['total'])
            self.assertNotEqual(c['original'],c['code'][c['fault']-1])
            self.assertTrue(all(c['fault'] in t['lines'] for t in self.traces[c['id']] if not t['ok']))

    def test_exact_scores(self):
        o,t,d,f=scores(2,1,3,6)
        self.assertAlmostEqual(math.sqrt(o),2/3)
        self.assertAlmostEqual(t,0.8)
        self.assertEqual(d,2)
        self.assertEqual(f,2)
        self.assertTrue(math.isinf(scores(2,0,2,4)[2]))

    def test_tie(self):
        for r in evaluate({2:[1,1],9:[1,1],14:[1,1],7:[1,1]},9,1,1).values():
            self.assertEqual((r['lo'],r['hi']),(1,4))
        self.assertEqual(metric(1,4)[:2],(.25,.75))
        self.assertAlmostEqual(metric(1,4)[2],(1+.5+1/3+.25)/4)
        self.assertEqual(metric(1,4,'best'),(1,1,1))
        self.assertEqual(metric(1,4,'worst'),(0,0,.25))

    def test_uncaptured(self):
        for r in evaluate({1:[0,1],3:[1,0]},1,1,1).values():
            self.assertEqual(metric(r['lo'],r['hi']),(0,0,0))

    def test_summaries(self):
        saved=json.loads((ROOT/'results.json').read_text(encoding='utf8'))
        self.assertEqual(saved['cases'],json.loads(json.dumps(self.cases)))
        for m in METHODS:
            for idx in range(3):
                low,mid,hi=[saved['summary'][p][m][idx] for p in ('worst','mean','best')]
                self.assertTrue(0<=low<=mid<=hi<=1)
        self.assertEqual(sum(c['total'] for c in self.cases),984)
