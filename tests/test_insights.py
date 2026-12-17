import unittest
from copy import deepcopy
from autospark.insights import generate_insights, insight_text, number


def fixture():
    return dict(rows=320, column_count=10, missing_cells=16, duplicate_rows=0,
                columns=[dict(column='compensation_amount',missing=16)],
                statistics=[dict(column='resolution_days',count=320,mean=7.9281,min=1,max=25)],fill_values={})


class InsightTests(unittest.TestCase):
    def test_denominators_and_numerical_facts(self):
        report=generate_insights(fixture())
        text=insight_text(report)
        self.assertIn('16 of 3,200 cells',text)
        self.assertIn('0.50% of all cells',text)
        self.assertIn('16 missing values among 320 rows (5.00%)',text)
        self.assertIn('approximately 7.93',text)
        self.assertIn('320 non-missing numerical values',text)
        self.assertIn('No duplicate rows',text)
        self.assertEqual(report['source'],'Original dataset')

    def test_cleaned_comparison_and_estimates(self):
        original=fixture(); cleaned=deepcopy(original)
        cleaned.update(missing_cells=0,columns=[dict(column='compensation_amount',missing=0)],fill_values={'compensation_amount':20.2572})
        text=insight_text(generate_insights(cleaned,'Cleaned dataset',original))
        self.assertIn('Cleaned dataset',text)
        self.assertIn('missing cells from 16 to 0',text)
        self.assertIn('approximately 20.26',text)
        self.assertIn('estimates, not newly observed',text)
        self.assertEqual(original['missing_cells'],16)

    def test_zero_rows_and_no_numeric(self):
        data=fixture();data.update(rows=0,missing_cells=0,statistics=[],columns=[])
        text=insight_text(generate_insights(data))
        self.assertIn('No rows remain',text)
        self.assertNotIn('%',text)
        self.assertNotIn('average',text)

    def test_all_missing_and_nonfinite(self):
        data=fixture();data['statistics']=[dict(column='empty',count=0),dict(column='infinite',count=2,mean=float('inf'),min=1,max=float('inf'))]
        text=insight_text(generate_insights(data))
        self.assertIn('no non-missing numerical values',text)
        self.assertIn('non-finite numerical summary',text)
        self.assertNotIn('average of',text)

    def test_identifier_exclusion_and_statement_bounds(self):
        data=fixture(); data['columns']=[dict(column=f'col{i}',missing=1) for i in range(20)]
        data['statistics']=[dict(column='customer_id',count=2,mean=1,min=1,max=1)] + [dict(column=f'value{i}',count=2,mean=1,min=1,max=1) for i in range(20)]
        text=insight_text(generate_insights(data))
        self.assertNotIn('customer_id',text)
        self.assertIn('15 additional columns with missing',text)
        self.assertIn('15 additional numerical columns',text)

    def test_duplicates_and_rounding(self):
        data=fixture();data['duplicate_rows']=16
        text=insight_text(generate_insights(data))
        self.assertIn('16 duplicate rows beyond the first occurrence (5.00% of rows)',text)
        self.assertEqual(number(0),'0')
        self.assertEqual(number(0.000001),'1e-06')
        self.assertEqual(number(-12.5),'-12.5')
        self.assertIsNone(number(float('nan')))


if __name__ == '__main__': unittest.main()
