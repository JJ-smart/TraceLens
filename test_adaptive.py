import unittest,json
from fractions import Fraction
from benchmark.adaptive import weight,ROOT,WEIGHT,summarize
class CheckAdaptive(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(weight([]),0)
        self.assertEqual(weight([(True,True),(False,True)]),0)
        self.assertEqual(weight([(False,False)]),0)
        self.assertEqual(weight([(True,False)]),WEIGHT)
        self.assertEqual(weight([(True,False),(False,False),(False,True)]),WEIGHT/2)

    def test_recount(self):
        raw=json.loads((ROOT/'adaptive_traces.json').read_text(encoding='utf8'))
        output=json.loads((ROOT/'adaptive.json').read_text(encoding='utf8'))
        self.assertEqual(len(raw),16)
        self.assertEqual(len(output['cases']),80)
        for c in output['cases']:
            tests=raw[c['id']]
            old=c['group']
            failed=[t for t in tests if t['expected']!=t['actual']]
            n=sum(t['expected']==t['old'][old] for t in failed)
            self.assertEqual((len(failed),n),(c['fail'],c['regress']))
            self.assertAlmostEqual(c['weight'],.35*n/len(failed))
            self.assertEqual(c['fault'] in c['changed'],old not in ['legacy','unmasked'])
            if old=='legacy':self.assertEqual(c['ranks']['Adaptive'],c['ranks']['Ochiai'])
            if old=='new':self.assertEqual(c['ranks']['Adaptive'],c['ranks']['Hybrid'])
        self.assertEqual(summarize(output['cases']),output['summary']['all'])

    def test_mixed(self):
        d=json.loads((ROOT/'adaptive.json').read_text(encoding='utf8'))
        mixed=[c for c in d['cases'] if 0<c['regress']<c['fail']]
        self.assertEqual(len(mixed),48)
        self.assertEqual({Fraction(c['regress'],c['fail']) for c in mixed},{Fraction(1,4),Fraction(1,2),Fraction(3,4)})
        self.assertEqual(summarize(mixed),d['summary']['mixed'])
