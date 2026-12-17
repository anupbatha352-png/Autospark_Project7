"""Readable dashboard presentation; analytical values are unchanged."""
from pathlib import Path
from shlex import quote

import streamlit as st


def show_outliers(records, key):
    if records is None:
        st.info('Analyse the dataset again to calculate potential outliers.')
        return
    if not records:
        st.info('No numerical columns are available for outlier assessment.')
        return
    assessed = [r for r in records if r['potential_outliers'] is not None]
    flagged = sum(r['potential_outliers'] for r in assessed)
    a, b, c = st.columns(3)
    a.metric('Columns assessed', len(assessed))
    b.metric('Flagged values', flagged)
    c.metric('Columns not assessed', len(records) - len(assessed))
    st.caption('Flagged values are counted per column, not as distinct rows. Values remain in your dataset.')
    summary = []
    for row in records:
        status = ('Skipped (ID)' if row['status'].startswith('Skipped') else
                  'Not assessed' if row['potential_outliers'] is None else
                  'Review zero IQR' if row['iqr'] == 0 else 'Assessed')
        summary.append({'Column': row['column'],
                        'Flagged values': str(row['potential_outliers']) if row['potential_outliers'] is not None else 'Not assessed',
                        'Flagged %': f"{row['outlier_percent']:.2f}%" if row['outlier_percent'] is not None else '—',
                        'Assessment': status})
    st.dataframe(summary, hide_index=True, width='stretch',
                 column_config={'Column': st.column_config.TextColumn(width='medium')})
    if not assessed:
        st.info('No columns met the assessment criteria. Open the details below to see why.')
    elif not flagged:
        st.success('No potential outliers were flagged in the assessed columns.')
    with st.expander('Thresholds and assessment details'):
        index = st.selectbox('Column to inspect', range(len(records)),
                            format_func=lambda i: records[i]['column'], key=f'outlier_detail_{key}')
        row = records[index]
        st.text(row['status'])
        if row['potential_outliers'] is None:
            st.info('Not assessed does not mean zero outliers. Identifier-like names are skipped; other numerical columns need at least four finite values and finite thresholds.')
        fields = {'finite_count':'Finite observations', 'excluded_count':'Excluded values', 'q1':'Q1 (25th percentile)',
                  'q3':'Q3 (75th percentile)', 'iqr':'IQR', 'lower_bound':'Lower threshold', 'upper_bound':'Upper threshold'}
        details = []
        for name, label in fields.items():
            value = row[name]
            text = 'Not assessed' if value is None else f'{value:,}' if isinstance(value, int) else f'{value:,.6g}'
            details.append({'Measure':label, 'Value':text})
        st.dataframe(details, hide_index=True, width='stretch')
        st.caption('IQR = Q3 − Q1. Flagged values fall strictly below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR. Exact interpolated quartiles are calculated in Spark. Displayed thresholds are rounded; comparisons use the unrounded values.')
    st.caption('Percentages use finite observations in each column. Null, NaN and infinite values are excluded. Flags are exploratory and do not prove data errors; zero IQR and repeated values need particular care.')


def show_processing_error(error, operation):
    from autospark.errors import processing_error_message, spark_connection_lost
    st.error(processing_error_message(error, operation))
    if spark_connection_lost(error):
        with st.expander('How to restart AutoSpark', expanded=True):
            st.write('Desktop app: quit AutoSpark Analytics with Command-Q and reopen it. If you launched from Terminal instead, press Control-C there and run the commands below. Restarting clears temporary session results; select your CSV again. The original file is unchanged.')
            project_root = Path(__file__).resolve().parents[2]
            st.code(f'cd {quote(str(project_root))}\n./scripts/run_app.sh', language='bash')
    with st.expander('Error details'):
        st.code(f'{type(error).__name__}: {error}')
