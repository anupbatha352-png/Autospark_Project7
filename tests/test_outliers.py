import unittest
from autospark.spark import create_session
from autospark.profiling import profile_csv
from autospark.cleaning import CleaningPlan
from autospark.insights import generate_insights, insight_text


class OutlierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.spark=create_session('Outlier tests')
    @classmethod
    def tearDownClass(cls):cls.spark.stop()
    def amounts(self,values,plan=None):
        data=('label,amount\n'+'\n'.join(f'r{i},{v}' for i,v in enumerate(values))+'\n').encode()
        return profile_csv(self.spark,data,plan)
    def test_known_interpolated_quartiles(self):
        profile=self.amounts([1,2,3,4,5,6,7,100]);r=profile['outliers'][0]
        self.assertEqual((r['q1'],r['q3'],r['iqr']), (2.75,6.25,3.5))
        self.assertEqual((r['lower_bound'],r['upper_bound']),(-2.5,11.5))
        self.assertEqual((r['potential_outliers'],r['outlier_percent']),(1,12.5))
        self.assertIn('1 of 8 finite observations (12.50%) as potential outliers',insight_text(generate_insights(profile)))
    def test_excludes_null_nan_and_infinity(self):
        r=self.amounts([1,2,3,4,5,6,7,100,'','NaN','Infinity','-Infinity'])['outliers'][0]
        self.assertEqual((r['finite_count'],r['excluded_count'],r['potential_outliers']),(8,4,1))
    def test_small_sample_and_zero_iqr(self):
        r=self.amounts([1,2,100])['outliers'][0]
        self.assertIsNone(r['potential_outliers']);self.assertIn('fewer than 4',r['status'])
        r=self.amounts([5]*8)['outliers'][0]
        self.assertEqual(r['potential_outliers'],0);self.assertIn('zero IQR',r['status'])
        r=self.amounts([5]*7+[100])['outliers'][0]
        self.assertEqual((r['iqr'],r['potential_outliers']),(0,1))
    def test_identifiers_and_text(self):
        p=profile_csv(self.spark,b'record_id,name\n1,A\n2,B\n3,C\n100,D\n')
        self.assertEqual(len(p['outliers']),1)
        self.assertIsNone(p['outliers'][0]['potential_outliers'])
        self.assertIn('identifier',p['outliers'][0]['status'])
        self.assertEqual(profile_csv(self.spark,b'name\nAlice\nBob\n')['outliers'],[])
    def test_empty_cleaned_and_filled_profiles(self):
        r=self.amounts(['','',1,2],CleaningPlan(drop_columns=('amount',)))['outliers'][0]
        self.assertEqual(r['finite_count'],2);self.assertIsNone(r['potential_outliers'])
        r=self.amounts([1,2,3,4,5,6,7,100,''],CleaningPlan(fill_columns=('amount',),fill_strategy='Median'))['outliers'][0]
        self.assertEqual(r['finite_count'],9)
        self.assertEqual(r['potential_outliers'],1)
        p=profile_csv(self.spark,b'group,amount\n ,1\n ,2\n',CleaningPlan(drop_columns=('group',)))
        self.assertEqual(p['outliers'][0]['finite_count'],0)
    def test_strict_boundaries(self):
        # Q1=0, Q3=2, fences -3 and 5: exact boundary observations are retained.
        r=self.amounts([-3,0,0,0,1,2,2,2,5])['outliers'][0]
        self.assertEqual((r['lower_bound'],r['upper_bound'],r['potential_outliers']),(-3.,5.,0))


if __name__=='__main__':unittest.main()
