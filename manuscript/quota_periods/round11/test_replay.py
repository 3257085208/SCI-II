import unittest
import pandas as pd
from evaluate import compare
from replay import BASE,Selector,plan,CANDIDATES

class TestReplay(unittest.TestCase):
    def test_plan(self):
        d=pd.DataFrame(plan())
        self.assertEqual(len(d),60)
        self.assertEqual(d.groupby('block').first()['first'].value_counts().to_dict(),dict(burst=5,closed=5))
        for _,g in d.groupby('block'):
            self.assertEqual(set(g.arm),set(CANDIDATES)|{'APC'})
            self.assertEqual(g.offset.nunique(),1)
            self.assertEqual(g['first'].nunique(),1)
    def test_policy(self):
        s=Selector(BASE)
        self.assertEqual([s.step('burst') for _ in range(2)],['H5','H100'])
        self.assertEqual(s.step('burst',True),'H5')
        self.assertEqual([s.step('burst') for _ in range(7)],['H5']*6+['H100'])
        self.assertEqual(s.step('unknown'),'H5')
    def test_compare(self):
        rows=[]
        for c in plan():
            for j in range(4):
                mode=['burst','closed'][j%2]
                lat=1 if (c['arm']=='APC' and mode=='burst') else 4
                rows.append(dict(**c,stage=j,mode=mode,p99=lat,p999=lat,rps=1))
        df=pd.DataFrame(rows)
        x=compare(df)
        r=x[(x.metric=='p99')&(x.arm=='APC')&(x['mode']=='both')].iloc[0]
        self.assertAlmostEqual(r.ratio_to_H5,.5)
        self.assertAlmostEqual(r.hi,.5)
        with self.assertRaises(ValueError):compare(df.iloc[1:])

if __name__=='__main__':unittest.main()
