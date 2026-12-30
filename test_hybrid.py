import unittest,json
from fractions import Fraction
from benchmark.hybrid import generate,summary,changed_lines,git_diff,ROOT,score_lines,assess

class TestHybrid(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows,cls.raw=generate()

    def test_hunks(self):
        self.assertEqual(changed_lines(git_diff('a\nb\nc\nd\n','x\na\nb\ny\nz\nd\n')),{1,4,5})
        self.assertFalse(changed_lines(git_diff('a\nb\n','a\n')))
        self.assertFalse(changed_lines(git_diff('abc','abc')))

    def test_paired(self):
        self.assertEqual(len(self.rows),36)
        self.assertEqual(len(self.raw),18)
        for new,legacy in zip(self.rows[::2],self.rows[1::2]):
            for k in ('code','id','lines','fault','total','fail'):
                self.assertEqual(new[k],legacy[k])
            self.assertEqual(new['ranks']['Ochiai'],legacy['ranks']['Ochiai'])
            self.assertEqual(set(new['changed'])-set(legacy['changed']),{new['fault']})
            self.assertEqual(len(legacy['changed']),3)

    def test_bound(self):
        for r in self.rows:
            for line,(o,h) in r['scores'].items():
                self.assertAlmostEqual(h/o,1.35 if line in r['changed'] else 1.)
            vals=score_lines(r['lines'],r['fail'],r['changed'],Fraction(0))
            self.assertEqual(assess(vals,r['fault'])['Hybrid'],r['ranks']['Ochiai'])

    def test_ablation(self):
        a=score_lines({17:[1,2],19:[1,1],6:[0,3]},1,{17,6})
        self.assertNotIn(6,a)
        self.assertEqual(assess(a,17)['Hybrid'],{'lo':1,'hi':1})
        self.assertEqual(assess(a,17)['Ochiai'],{'lo':2,'hi':2})

    def test_reproducible(self):
        saved=json.loads((ROOT/'hybrid.json').read_text(encoding='utf8'))
        for mode in ('new','legacy','all'):
            self.assertEqual(saved['summary'][mode],summary([r for r in self.rows if mode=='all' or r['mode']==mode]))
        self.assertEqual(sum(map(len,self.raw.values())),798)
