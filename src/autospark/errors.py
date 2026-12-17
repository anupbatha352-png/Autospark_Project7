"""Recognize a lost local Spark connection without masking other failures."""
from py4j.protocol import Py4JNetworkError


def spark_connection_lost(error):
    pending = [error]
    seen = set()
    while pending:
        current = pending.pop()
        if id(current) in seen:
            continue
        seen.add(id(current))
        if isinstance(current, (ConnectionRefusedError, Py4JNetworkError)):
            return True
        pending.extend(e for e in (current.__cause__, current.__context__) if e is not None)
    return False


def processing_error_message(error, operation):
    if spark_connection_lost(error):
        return ('The connection to Spark’s background process has ended. Stop and restart AutoSpark, '
                'refresh this page, then analyse your dataset again. You may need to select your CSV again.')
    return f'{operation} could not finish. Your original CSV is unchanged. Open Error details to investigate.'
