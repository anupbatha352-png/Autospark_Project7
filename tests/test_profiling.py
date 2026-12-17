import unittest
from pathlib import Path
from autospark.profiling import validate_csv, profile_csv, CSVValidationError, MAX_BYTES
from autospark.spark import create_session


class ValidationTests(unittest.TestCase):
    def test_invalid_inputs(self):
        for content in [b'', b'a,b\n', b'a,a\n1,2', b'a,A\n1,2', b'a,\n1,2',
                        b'a,b\n1,2,3', b'a\n"unfinished', b'\xff', b'a\n\x00', b'x' * (MAX_BYTES + 1)]:
            with self.subTest(content=content[:30]):
                with self.assertRaises(CSVValidationError):
                    validate_csv(content)

    def test_bom_quotes_and_blank_lines(self):
        self.assertEqual(validate_csv(b'\xef\xbb\xbf a,b\n"hello, world",2\n\n'), ['a', 'b'])


class SparkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = create_session('Profiling tests')

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()

    def test_sample(self):
        result = profile_csv(self.spark, Path('data/sample/sales.csv').read_bytes())
        self.assertEqual([result[k] for k in ['rows', 'column_count', 'missing_cells', 'duplicate_rows']], [5, 3, 1, 1])
        amount = result['statistics'][0]
        self.assertEqual([amount[k] for k in ['count', 'mean', 'min', 'max']], [4, 15, 10, 20])

    def test_special_headers_multiline_and_whitespace(self):
        result = profile_csv(self.spark, b'a.b,`name`,value\n"two\nlines",x,2\n ,y,4\n')
        self.assertEqual(result['rows'], 2)
        self.assertEqual(result['missing_cells'], 1)
        self.assertEqual(result['preview'][0]['a.b'], 'two\nlines')

    def test_bounded_preview_and_duplicates(self):
        result = profile_csv(self.spark, b'number\n' + b'1\n' * 60)
        self.assertEqual(len(result['preview']), 50)
        self.assertEqual(result['duplicate_rows'], 59)

    def test_text_only(self):
        result = profile_csv(self.spark, b'name\nAlice\nBob\n')
        self.assertEqual(result['statistics'], [])

    def test_numeric_nan(self):
        result = profile_csv(self.spark, b'value\n1.5\nNaN\n3.5\n')
        self.assertEqual(result['missing_cells'], 1)
        self.assertEqual(result['statistics'][0]['mean'], 2.5)


if __name__ == '__main__':
    unittest.main()
