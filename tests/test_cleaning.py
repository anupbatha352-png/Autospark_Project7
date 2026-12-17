import unittest
from pathlib import Path
from autospark.cleaning import CleaningPlan, CleaningError
from autospark.profiling import profile_csv
from autospark.spark import create_session


class CleaningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = create_session('Cleaning tests')
        cls.sample = Path('data/sample/sales.csv').read_bytes()

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def test_remove_duplicates_and_preserve_original(self):
        result = profile_csv(self.spark, self.sample, CleaningPlan(remove_duplicates=True))
        self.assertEqual((result['rows'], result['duplicate_rows'], result['missing_cells']), (4, 0, 1))
        self.assertEqual(profile_csv(self.spark, self.sample)['rows'], 5)

    def test_drop_missing(self):
        result = profile_csv(self.spark, self.sample, CleaningPlan(drop_columns=('amount',)))
        self.assertEqual((result['rows'], result['missing_cells']), (4, 0))

    def test_fractional_mean_and_exact_median(self):
        data = b'label,value\na,1\nb,2\nc,9\nd,\n'
        mean = profile_csv(self.spark, data, CleaningPlan(fill_columns=('value',), fill_strategy='Mean'))
        median = profile_csv(self.spark, data, CleaningPlan(fill_columns=('value',), fill_strategy='Median'))
        self.assertEqual(mean['fill_values']['value'], 4.0)
        self.assertEqual(median['fill_values']['value'], 2.0)
        self.assertEqual(mean['missing_cells'], 0)
        fractional = profile_csv(self.spark, b'label,value\na,1\nb,2\nc,\n', CleaningPlan(fill_columns=('value',), fill_strategy='Mean'))
        self.assertEqual(fractional['preview'][2]['value'], 1.5)

    def test_combined_order(self):
        data = b'group,value\na,1\na,\n ,100\n'
        result = profile_csv(self.spark, data, CleaningPlan(drop_columns=('group',), fill_columns=('value',), fill_strategy='Mean', remove_duplicates=True))
        self.assertEqual(result['fill_values'], {'value': 1.0})
        self.assertEqual(result['rows'], 1)

    def test_empty_result(self):
        result = profile_csv(self.spark, b'group,value\n ,1\n ,2\n', CleaningPlan(drop_columns=('group',)))
        self.assertEqual((result['rows'], result['missing_cells']), (0, 0))
        self.assertTrue(all(c['missing_percent'] == 0 for c in result['columns']))

    def test_nan_fill_and_special_header(self):
        result = profile_csv(self.spark, b'a.b\n1.0\nNaN\n3.0\n', CleaningPlan(fill_columns=('a.b',), fill_strategy='Median'))
        self.assertEqual(result['fill_values'], {'a.b': 2.0})
        self.assertEqual(result['missing_cells'], 0)

    def test_invalid_choices_and_no_remaining_values(self):
        cases = [CleaningPlan(fill_columns=('amount',)), CleaningPlan(fill_strategy='Mean'),
                 CleaningPlan(fill_columns=('category',), fill_strategy='Mean'),
                 CleaningPlan(drop_columns=('unknown',)),
                 CleaningPlan(drop_columns=('category',), fill_columns=('amount',), fill_strategy='Mean')]
        for plan in cases[:-1]:
            with self.subTest(plan=plan):
                with self.assertRaises(CleaningError):
                    profile_csv(self.spark, self.sample, plan)
        with self.assertRaises(CleaningError):
            profile_csv(self.spark, b'category,amount\n ,1\n ,2\n', cases[-1])


if __name__ == '__main__':
    unittest.main()
