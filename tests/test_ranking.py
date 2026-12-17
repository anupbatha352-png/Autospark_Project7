from pathlib import Path
import unittest
import streamlit as st
from streamlit.testing.v1 import AppTest
from autospark.cleaning import CleaningPlan
from autospark.profiling import profile_csv
from autospark.ranking import candidates, explain, ranked
from autospark.recommendations import chart_data, find_recommendations
from autospark.spark import create_session


def field(name, usable=1, kind='numeric', distinct=3, filled=0, flag_rate=None):
    return dict(name=name, kind=kind, usable=usable, distinct=distinct,
                filled=filled, flag_rate=flag_rate)


class RankingTests(unittest.TestCase):
    def test_order_and_focus(self):
        meta = [field('z'), field('b'), field('a', .8), field('group', kind='category')]
        self.assertEqual(ranked(meta), ranked(meta[::-1]))
        self.assertEqual(ranked(meta, 'Histogram')[0]['x'], 'b')
        self.assertEqual(ranked(meta, 'Category mean', 'a')[0]['y'], 'a')
        self.assertEqual(ranked(meta, 'Scatter', 'group'), [])

    def test_terms_and_unknown(self):
        meta = [field('x', .8, filled=2, flag_rate=.2), field('group', .9, 'category', 20)]
        self.assertEqual(ranked(meta, 'Category mean')[0]['score'], 64)
        self.assertTrue(any('not assessed' in s for s in explain(ranked([field('x')])[0])))

    def test_guardrails(self):
        self.assertFalse(ranked([field('constant', distinct=1), field('record_id'),
                                 field('words', kind='category', distinct=21)]))
        many = [field('m'+str(i)) for i in range(200)]
        self.assertEqual(len(ranked(many)), 10)
        self.assertEqual(sum(1 for _ in candidates(many, 'Scatter')), 19900)


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = create_session('Ranking workflows')

    @classmethod
    def tearDownClass(cls):
        cls.spark.stop()
        st.cache_resource.clear()

    def test_real_fills_after_drop(self):
        data = b'g,x\nA,1\nB,2\n,\nA,\n'
        plan = CleaningPlan(drop_columns=('g',),fill_columns=('x',),fill_strategy='Mean')
        self.assertEqual(profile_csv(self.spark,data,plan)['fill_counts'], {'x':1})
        p = profile_csv(self.spark,data[:-3],plan)
        self.assertEqual(p['fill_counts'], {'x':0})
        self.assertFalse(find_recommendations(self.spark,data[:-3],plan,profile=p,
                                              family='Histogram')[0]['imputed'])

    def test_joint_count(self):
        data = Path('experiments/data/paired.csv').read_bytes()
        choice = find_recommendations(self.spark,data,family='Scatter')[0]
        self.assertEqual(choice['coverage'],.8)
        self.assertEqual(chart_data(self.spark,data,choice)['usable_rows'],6)

    def test_task_invalidates_chart(self):
        st.cache_resource.clear()
        app = AppTest.from_file(str(Path('app.py').resolve()),default_timeout=60).run()
        def click(name):
            next(b for b in app.button if b.label==name).click().run()
            self.assertFalse(app.exception)
        click('Analyse dataset')
        click('Generate recommendations')
        click('Create chart')
        self.assertEqual(len(app.get('plotly_chart')),1)
        next(s for s in app.selectbox if s.label=='Analytical task').select('Compare group averages').run()
        self.assertNotIn('chart_result',app.session_state)
        click('Generate recommendations')
        self.assertEqual(app.session_state['recommendations'][0]['kind'],'Category mean')
        next(s for s in app.radio if s.label=='Chart ordering').set_value('Original file order').run()
        click('Generate recommendations')
        self.assertNotIn('score',app.session_state['recommendations'][0])
