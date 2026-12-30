"""Offline invariants. Works on the exported measurements without importing upstream packages."""
from collections import Counter
import itertools,json,math,unittest
from benchmark.real.evaluate import HERE,measure,ranking,summarize

class HistoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((HERE/'results.json').read_text(encoding='utf8'))
        cls.traces=json.loads((HERE/'traces.json').read_text(encoding='utf8'))
        cls.kept=[r for r in cls.data['rows'] if not r['reason']]

    def test_partition(self):
        self.assertEqual(len(self.data['rows']),23)
        self.assertEqual(len(self.kept),17)
        self.assertEqual(sum(c['reproduced'] for c in self.data['rows']),22)
        self.assertEqual(len(set(c['fix'] for c in self.data['rows'])),23)
        self.assertEqual({r['id'] for r in self.data['rows'] if r['reason']},{'S01','S02','S04','H06','H07','M09'})

    def test_red_green(self):
        for r in self.kept:
            t=self.traces[r['id']]
            self.assertEqual(t['base'].keys(),t['bug'].keys())
            self.assertEqual(t['bug'].keys(),t['fix'].keys())
            self.assertTrue(all(x['status']=='passed' for x in t['fix'].values()))
            failed=[k for k,x in t['bug'].items() if x['status']=='failed']
            self.assertTrue(0<len(failed)<len(t['bug']))
            self.assertEqual(r['fresh'],sum(t['base'][k]['status']=='passed' for k in failed))
            self.assertTrue(r['labels'])

    def test_group_scores(self):
        self.assertEqual(self.data['summary']['all'],summarize(self.kept))
        self.assertEqual(sum(r['total'] for r in self.kept),384)
        self.assertEqual(sum(r['fails'] for r in self.kept),40)
        self.assertEqual(sum(r['fresh']>0 for r in self.kept),2)

    def test_ochiai_from_raw(self):
        for r in self.kept:
            t=self.traces[r['id']]
            scores,_,_=ranking(t['bug'],t['base'],set())
            gold=set(map(tuple,r['labels']))
            values={n:s['Ochiai'] for n,s in scores.items()}
            self.assertEqual(measure(values,gold),r['results']['Ochiai'])
            if not r['fresh']:
                self.assertEqual(r['results']['Adaptive'],r['results']['Ochiai'])

    def test_multiple_gold_uniform(self):
        values={0:9,1:3,2:3,3:3,4:3,5:1}
        ranks=[2+min(q.index(1),q.index(2)) for q in itertools.permutations([1,2,3,4])]
        d=measure(values,{1,2,5})
        self.assertEqual((d['lo'],d['hi']),(2,4))
        for x,y in zip(d['metrics'],[0,sum(n<=3 for n in ranks)/24,sum(1/n for n in ranks)/24]):
            self.assertAlmostEqual(x,y)
        self.assertEqual(measure(values,{7})['metrics'],[0.,0.,0.])

    def test_window(self):
        info=json.loads((HERE/'windows.json').read_text(encoding='utf8'))
        for key,d in [('10',info['short']),('30',self.kept),('60',info['long'])]:
            self.assertEqual(summarize([r for r in d if r['id'] in info['common']]),info['summary'][key])
