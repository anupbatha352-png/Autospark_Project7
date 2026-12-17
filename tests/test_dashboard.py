"""Workflow regression for the dashboard presentation and result retention."""
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
import unittest
import streamlit as st
from streamlit.testing.v1 import AppTest
from autospark.spark import create_session


class Upload(BytesIO):
    name = 'outlier-check.csv'
    @property
    def size(self):return len(self.getvalue())


class DashboardTests(unittest.TestCase):
    def test_dead_spark_shows_restart_guidance(self):
        st.cache_resource.clear()
        try:
            with patch('autospark.spark.create_session', return_value=object()), patch('autospark.profiling.profile_csv', side_effect=ConnectionRefusedError(61, 'Connection refused')):
                app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run(timeout=60)
                next(b for b in app.button if b.label=='Analyse dataset').click().run(timeout=60)
                self.assertFalse(app.exception)
                self.assertTrue(any('Stop and restart AutoSpark' in e.value for e in app.error))
                self.assertFalse(any('smaller dataset' in e.value for e in app.error))
                self.assertTrue(any(e.label=='How to restart AutoSpark' for e in app.expander))
                self.assertNotIn('profile',app.session_state)
                self.assertTrue(any('scripts/run_app.sh' in c.value for c in app.code))
        finally:
            st.cache_resource.clear()

    def test_tabs_outlier_details_and_full_workflow(self):
        st.cache_resource.clear()
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run(timeout=60)
        self.assertFalse(app.exception)
        self.assertTrue(any('get started' in i.value for i in app.info))
        app.radio[0].set_value('Upload CSV').run(timeout=60)
        content=Path('data/sample/outliers.csv').read_bytes()+b'9,\n'
        def button(label):return next(b for b in app.button if b.label==label)
        def select(label):return next(s for s in app.selectbox if s.label==label)
        try:
            with patch('streamlit.file_uploader',return_value=Upload(content)):
                app.run(timeout=60);button('Analyse dataset').click().run(timeout=60)
                self.assertFalse(app.exception);self.assertFalse(app.error)
                labels=[t.label for t in app.tabs]
                for name in ['Overview','Cleaning','Charts','Insights','Potential outliers']:
                    self.assertIn(name,labels)
                compact=next(d.value for d in app.dataframe if list(d.value.columns)==['Column','Flagged values','Flagged %','Assessment'])
                self.assertEqual(compact.iloc[0]['Flagged values'],'Not assessed')
                self.assertEqual(compact.iloc[0]['Assessment'],'Skipped (ID)')
                self.assertEqual(compact.iloc[1]['Flagged values'],'1')
                self.assertEqual(compact.iloc[1]['Flagged %'],'12.50%')
                select('Column to inspect').select(1).run(timeout=60)
                details=next(d.value for d in app.dataframe if list(d.value.columns)==['Measure','Value'])
                self.assertEqual(details.loc[details['Measure']=='Upper threshold','Value'].iloc[0],'11.5')
                select('Fill missing numerical values with').select('Median')
                next(m for m in app.multiselect if m.label=='Numerical columns to fill').select('amount')
                button('Apply cleaning').click().run(timeout=60)
                self.assertFalse(app.exception);self.assertFalse(app.error)
                self.assertEqual(app.session_state['cleaned'][0]['missing_cells'],0)
                next(r for r in app.radio if r.label=='Data for insights').set_value('Cleaned dataset').run(timeout=60)
                self.assertTrue(any('1 of 9 finite observations (11.11%)' in t.value for t in app.text))
                next(r for r in app.radio if r.label=='Data for charts').set_value('Cleaned dataset').run(timeout=60)
                button('Generate recommendations').click().run(timeout=60)
                button('Create chart').click().run(timeout=60)
                self.assertFalse(app.exception);self.assertFalse(app.error)
                self.assertEqual(len(app.get('plotly_chart')),1)
                self.assertEqual(select('Fill missing numerical values with').value,'Median')
                button('Discard cleaning result').click().run(timeout=60)
                self.assertNotIn('cleaned',app.session_state)
                self.assertEqual(next(r for r in app.radio if r.label=='Data for insights').value,'Original dataset')
                self.assertEqual(next(r for r in app.radio if r.label=='Data for charts').value,'Original dataset')
                self.assertNotIn('chart_result',app.session_state)
                self.assertFalse(app.exception);self.assertFalse(app.error)
        finally:
            create_session().stop()
            st.cache_resource.clear()


if __name__=='__main__':unittest.main()
