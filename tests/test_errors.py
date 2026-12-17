import unittest
from py4j.protocol import Py4JNetworkError
from autospark.errors import spark_connection_lost, processing_error_message


class ErrorTests(unittest.TestCase):
    def test_connection_failures_request_restart(self):
        for error in [ConnectionRefusedError(61,'Connection refused'),Py4JNetworkError('Answer from Java side is empty')]:
            self.assertTrue(spark_connection_lost(error))
            self.assertIn('Stop and restart AutoSpark',processing_error_message(error,'Analysis'))
            self.assertNotIn('smaller dataset',processing_error_message(error,'Analysis'))
    def test_wrapped_connection_and_cycles(self):
        outer=RuntimeError('Spark action failed');inner=ConnectionRefusedError()
        outer.__cause__=inner;inner.__context__=outer
        self.assertTrue(spark_connection_lost(outer))
        a=RuntimeError('a');b=RuntimeError('b');a.__cause__=b;b.__context__=a
        self.assertFalse(spark_connection_lost(a))
    def test_other_errors_are_not_misdiagnosed(self):
        error=ValueError('invalid numeric input')
        self.assertFalse(spark_connection_lost(error))
        self.assertIn('Error details',processing_error_message(error,'Cleaning'))
        self.assertNotIn('restart',processing_error_message(error,'Cleaning'))


if __name__=='__main__':unittest.main()
