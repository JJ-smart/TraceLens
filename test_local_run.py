import unittest
from local_run import changes,plan

class Selection(unittest.TestCase):
    def test_edit(self):
        a={'a.py':'x = 1\ny = 3'}
        old,new,files,reasons=changes(a,{'a.py':'x = 2\ny = 3'})
        tests={'a':dict(hits=[('a.py',1)],status='passed'),'b':dict(hits=[('a.py',2)],status='passed'),'c':dict(hits=[],status='failed')}
        self.assertEqual(plan(tests,old,reasons)[0],['a','c'])
        self.assertEqual(new,{('a.py',1)})
        self.assertEqual(len(plan(tests,{('a.py',99)},[])[0]),3)

    def test_added_lines(self):
        old,_,_,reasons=changes({'a.py':'x=1'},{'a.py':'x=1\ny=2'})
        self.assertTrue(reasons)
        self.assertFalse(old)
