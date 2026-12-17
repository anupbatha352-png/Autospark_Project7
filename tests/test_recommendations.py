import unittest
from autospark.recommendations import recommend, identifier, find_recommendations, chart_data
from autospark.cleaning import CleaningPlan
from autospark.spark import create_session


class RuleTests(unittest.TestCase):
    def test_exclusions(self):
        self.assertTrue(identifier('customerId'))
        columns = [dict(name='customer_id',kind='numeric',distinct=50), dict(name='constant',kind='numeric',distinct=1), dict(name='notes',kind='category',distinct=21)]
        self.assertEqual(recommend(columns), [])

    def test_explanations_and_bounds(self):
        columns = [dict(name=f'value_{i}',kind='numeric',distinct=100) for i in range(200)]
        result = recommend(columns)
        self.assertEqual(len(result), 5)
        self.assertTrue(all(c['reason'] for c in result))
        self.assertEqual(sum(c['kind'] == 'Scatter' for c in result), 2)


class ChartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = create_session('Chart tests')
        cls.data = b'event_id,date,category,amount,duration\n1,2026-01-01,A,10,1\n2,2026-01-01,A,20,2\n3,2026-01-02,B,30,3\n4,2026-01-02,B,,4\n'

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def choice(self, kind):
        return next(c for c in find_recommendations(self.spark, self.data) if c['kind'] == kind and (kind == 'Category counts' or 'amount' in (c['x'],c['y'])))

    def test_all_chart_families_and_identifier_exclusion(self):
        choices = find_recommendations(self.spark, self.data)
        self.assertEqual({c['kind'] for c in choices}, {'Histogram','Category counts','Category mean','Daily trend','Scatter'})
        self.assertTrue(all('event_id' not in (c['x'], c['y']) for c in choices))

    def test_histogram_total_and_empty_bins(self):
        result = chart_data(self.spark, self.data, self.choice('Histogram'))
        self.assertEqual(len(result['records']), 20)
        self.assertEqual(sum(r['y'] for r in result['records']), 3)
        self.assertTrue(any(r['y'] == 0 for r in result['records']))

    def test_category_and_daily_mean(self):
        result = chart_data(self.spark, self.data, self.choice('Category mean'))
        self.assertEqual({r['x']:r['y'] for r in result['records']}, {'A':15.0,'B':30.0})
        counts = chart_data(self.spark, self.data, self.choice('Category counts'))
        self.assertEqual(sum(r['y'] for r in counts['records']),4)
        daily = chart_data(self.spark, self.data, self.choice('Daily trend'))
        self.assertEqual([r['y'] for r in daily['records']], [15.0,30.0])

    def test_scatter_and_cleaned_input(self):
        choice = self.choice('Scatter')
        original = chart_data(self.spark, self.data, choice)
        cleaned = chart_data(self.spark, self.data, choice, CleaningPlan(fill_columns=('amount',), fill_strategy='Mean'))
        self.assertEqual(len(original['records']),3)
        self.assertEqual(len(cleaned['records']),4)

    def test_scatter_bound_and_special_header(self):
        data = b'a.b,duration\n' + b''.join(f'{i},{i+1}\n'.encode() for i in range(1100))
        choice = next(c for c in find_recommendations(self.spark, data) if c['kind']=='Scatter')
        result = chart_data(self.spark, data, choice)
        self.assertEqual(result['usable_rows'],1100)
        self.assertEqual(len(result['records']),1000)
        self.assertEqual(result['records'][-1]['x'],999)

    def test_empty_and_all_missing(self):
        self.assertEqual(find_recommendations(self.spark,b'a,b\n,\n,\n'),[])
        self.assertEqual(find_recommendations(self.spark,self.data,CleaningPlan(drop_columns=('category',))),find_recommendations(self.spark,self.data))


if __name__ == '__main__':
    unittest.main()
