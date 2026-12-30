import json
import unittest
from benchmark.semantic.holdout import verify,summary,mean_project,read,compare,HERE
from benchmark.semantic.scoring import rank,spread,semantic,terms
from benchmark.real.evaluate import measure
from benchmark.semantic.replay import DEV

class ScoringTests(unittest.TestCase):
    def test_frozen(self):
        verify()
    def test_tokens(self):
        self.assertEqual(terms('getItems_forOrder'),{'get','item','order'})
        self.assertGreater(semantic({1:{'a'},2:{'b'}},{'b'})[2],0)
        self.assertEqual(semantic({1:set()},set())[1],0)
    def test_graph_propagation(self):
        out=spread({'a':0,'b':1,'c':0,'isolated':1},{('a','b'):2,('b','c'):1})
        self.assertGreater(out['a'],0)
        self.assertGreater(out['b'],out['a'])
        self.assertNotIn('isolated',out)
    def test_missing_contrast(self):
        with self.assertRaises(ValueError):
            rank({}, {}, {}, set())

class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=read(HERE/'results.json')
        cls.rows=[r for r in cls.data['rows'] if not r['reason']]
        cls.traces=read(HERE/'traces.json')
    def test_disjoint(self):
        self.assertFalse({d['project'] for d in DEV}&{r['project'] for r in self.rows})
        self.assertEqual(len(self.rows),26)
        self.assertEqual(len({r['project'] for r in self.rows}),5)
        self.assertEqual(sum(len(r['labels'])==1 for r in self.rows),11)
    def test_groups(self):
        self.assertEqual(self.data['summary']['all'],summary(self.rows))
        self.assertEqual(self.data['summary']['project'],mean_project(self.rows))
        self.assertEqual(self.data['pairs']['Adaptive'],compare(self.rows,'Fusion','Adaptive'))
    def test_tests_aligned(self):
        for r in self.rows:
            raw=self.traces[r['id']]
            self.assertEqual(raw['base'].keys(),raw['bug'].keys())
            self.assertEqual(raw['fix'].keys(),raw['bug'].keys())
            self.assertTrue(all(v['status']=='passed' for v in raw['fix'].values()))
            self.assertEqual(r['fail'],sum(v['status']=='failed' for v in raw['bug'].values()))
            self.assertEqual(r['fresh'],sum(v['status']=='failed' and raw['base'][k]['status']=='passed' for k,v in raw['bug'].items()))
    def test_coverage_rebuild(self):
        for r in self.rows:
            raw=self.traces[r['id']]
            empty={k:{**v,'query':[],'stack':[],'edges':[]} for k,v in raw['bug'].items()}
            # No source text needed for ablated coverage/Adaptive.
            files={f for v in empty.values() for f,n in v['hits']}
            sources={f:'\n'*max(n for v in empty.values() for p,n in v['hits'] if p==f) for f in files}
            values,_=rank(empty,raw['base'],sources,set(map(tuple,r['changes'])))
            gold=set(map(tuple,r['labels']))
            for method in ('Ochiai','Adaptive'):
                v=measure({n:x['scores'][method] for n,x in values.items()},gold)
                self.assertEqual(v,r['results'][method])
            self.assertTrue(all(v['scores']['Adaptive']==v['scores']['Fusion'] for v in values.values()))
    def test_scores(self):
        for r in self.rows:
            for p in r['points']:
                base=p['scores']['Adaptive']
                self.assertAlmostEqual(base*(1+.3*p['semantic']+.25*p['graph']),p['scores']['Fusion'],delta=1e-6)
                self.assertTrue(0<=p['graph']<=1 and 0<=p['semantic']<=1)
    def test_miss_counts(self):
        r=next(r for r in self.rows if r['id']=='D06')
        self.assertEqual(r['results']['Fusion']['metrics'],[0,0,0])
