import tempfile
import unittest
from pathlib import Path
from autospark.benchmark import generate_csv,pandas_workload,spark_workload,verify_equal
from autospark.spark import create_session


class BenchmarkTests(unittest.TestCase):
    def test_deterministic_generation(self):
        with tempfile.TemporaryDirectory() as temp:
            a=Path(temp)/'a.csv';b=Path(temp)/'b.csv'
            generate_csv(a,101);generate_csv(b,101)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            result=pandas_workload(a)
            self.assertEqual(result['rows'],101)
            self.assertEqual(result['duplicates'],2)
            self.assertEqual(result['missing'],6)

    def test_mismatch_detection(self):
        result=dict(rows=1,missing=0,duplicates=0,total=1.0,mean=1.0,groups={'A':1.0})
        verify_equal(result,result)
        for change in [dict(rows=2),dict(mean=2),dict(groups={'B':1})]:
            with self.assertRaises(AssertionError):verify_equal(result,{**result,**change})

    def test_known_workload_parity(self):
        spark=create_session('Benchmark parity test')
        try:
            with tempfile.TemporaryDirectory() as temp:
                path=Path(temp)/'data.csv'
                path.write_text('record_id,category,amount\n1,A,10\n2,B,20\n2,B,20\n3,A,\n')
                expected=dict(rows=4,missing=1,duplicates=1,total=50.,mean=50/3,groups={'A':10.,'B':40.})
                verify_equal(expected,pandas_workload(path));verify_equal(expected,spark_workload(spark,path))
        finally:spark.stop()


if __name__=='__main__':unittest.main()
