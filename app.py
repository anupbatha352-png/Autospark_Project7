"""CSV upload and Spark profiling for AutoSpark Analytics."""
from pathlib import Path
import hashlib
import logging

import streamlit as st
from autospark.cleaning import CleaningPlan, CleaningError
from autospark.ui import show_outliers, show_processing_error
from autospark.spark import create_session
from autospark.profiling import CSVValidationError, profile_csv, validate_csv, MAX_BYTES

st.set_page_config(page_title="AutoSpark Analytics", layout="wide")
st.title("AutoSpark Analytics")
st.caption("Understand your data, make informed changes, and explore the results.")
st.write("Profile your CSV using Apache Spark. Your data is not changed during analysis.")

@st.cache_resource
def get_spark():
    return create_session()

source = st.radio("Choose a dataset", ["Sample dataset", "Upload CSV"], horizontal=True)
content = None
name = "sales.csv"
if source == "Sample dataset":
    content = (Path(__file__).parent / "data/sample/sales.csv").read_bytes()
else:
    upload = st.file_uploader("Choose a UTF-8, comma-separated CSV", type=["csv"], max_upload_size=20)
    if upload is not None:
        name = upload.name
        if upload.size > MAX_BYTES:
            st.error("Choose a file no larger than 20 MiB.")
        else:
            content = upload.getvalue()

st.caption("Local prototype: up to 20 MiB and 200 columns. A header row is required. Blank lines are ignored.")
fingerprint = hashlib.sha256(content).hexdigest() if content is not None else None
if st.session_state.get("fingerprint") != fingerprint:
    st.session_state.pop("chart_context", None)
    st.session_state.pop("profile", None)
    st.session_state.pop("cleaned", None)
    st.session_state["fingerprint"] = fingerprint

if st.button("Analyse dataset", type="primary", disabled=content is None):
    st.session_state.pop("chart_context", None)
    st.session_state.pop("profile", None)
    st.session_state.pop("cleaned", None)
    try:
        validate_csv(content)  # Reject invalid input before starting Java.
        with st.spinner("Spark is analysing your dataset…"):
            st.session_state["profile"] = profile_csv(get_spark(), content)
    except CSVValidationError as error:
        st.error(str(error))
    except Exception as error:
        logging.exception("Dataset profiling failed")
        show_processing_error(error, "Analysis")

profile = st.session_state.get("profile")
if not profile:
    st.info("Choose a dataset and select Analyse dataset to get started. Your results will appear in Overview, Cleaning, Charts and Insights.")
if profile:
    st.subheader(f"Dataset overview · {name}")
    for cell, label, key in zip(st.columns(4), ["Rows", "Columns", "Missing cells", "Duplicate rows"],
                                ["rows", "column_count", "missing_cells", "duplicate_rows"]):
        cell.metric(label, profile[key])
    st.caption("Duplicate rows count repeats beyond the first occurrence. Missing cells include nulls, whitespace-only values and numerical NaN values.")
    overview_tab, cleaning_tab, charts_tab, insights_tab = st.tabs(['Overview', 'Cleaning', 'Charts', 'Insights'])
    with overview_tab:
        quality, stats, outliers, preview = st.tabs(["Column profile", "Numerical summaries", "Potential outliers", "Data preview"])
        with quality:
            st.dataframe(profile["columns"], hide_index=True, width="stretch")
        with stats:
            if profile["statistics"]:
                st.dataframe(profile["statistics"], hide_index=True, width="stretch")
                st.caption("Statistics exclude missing numeric values. Standard deviation is the sample estimate; it is undefined with fewer than two values.")
            else:
                st.info("No numerical columns were inferred in this dataset.")
        with outliers:
            st.caption('Original dataset · potential outlier assessment')
            show_outliers(profile.get('outliers'), 'original')
        with preview:
            st.dataframe(profile["preview"], hide_index=True, width="stretch")
            st.caption("Preview limited to 50 rows. Spark processes the complete accepted file. Column types are inferred and should be reviewed before later cleaning.")
        st.success("Original dataset profiling completed. The original data remains unchanged.")
st.caption("Uploads are held in this session’s memory; temporary processing files are deleted after analysis. Cleaning choices apply to a separate analysis. Choose Overview, Cleaning, Charts or Insights above to explore your results.")

if profile:
    with cleaning_tab:
        st.subheader('Clean your dataset')
        st.write('Choose changes below. Each application starts from the original CSV, so changes do not accumulate.')
        st.caption('Order: drop rows missing selected values → fill selected numerical columns → remove duplicate rows. Filling can create new duplicates. Numerical columns filled with mean/median become decimal values.')
        names = [item['column'] for item in profile['columns']]
        numeric_names = [item['column'] for item in profile['statistics']]
        with st.form('cleaning_choices'):
            drop = st.multiselect('Drop rows missing values in any of these columns', names)
            strategy = st.selectbox('Fill missing numerical values with', ['None', 'Mean', 'Median'])
            fill = st.multiselect('Numerical columns to fill', numeric_names)
            deduplicate = st.checkbox('Remove duplicate rows')
            submitted = st.form_submit_button('Apply cleaning')
        if submitted:
            st.session_state.pop('cleaned', None)
            if not drop and not fill and strategy == 'None' and not deduplicate:
                st.info('Select at least one cleaning option first.')
            else:
                try:
                    plan = CleaningPlan(tuple(drop), tuple(fill), strategy, deduplicate)
                    with st.spinner('Applying your choices with Spark…'):
                        result = profile_csv(get_spark(), content, plan)
                        st.session_state['cleaned'] = (result, plan)
                except (CleaningError, CSVValidationError) as error:
                    st.error(str(error))
                except Exception as error:
                    logging.exception('Dataset cleaning failed')
                    show_processing_error(error, "Cleaning")
        if st.button('Discard cleaning result'):
            st.session_state.pop('cleaned', None)
        if st.session_state.get('cleaned'):
            cleaned, applied = st.session_state['cleaned']
            st.subheader('Before and after cleaning')
            st.caption(f'Applied choices: drop missing in {list(applied.drop_columns) or "no columns"}; fill {list(applied.fill_columns) or "no columns"} using {applied.fill_strategy}; remove duplicates: {"yes" if applied.remove_duplicates else "no"}. Form changes take effect only when you press Apply cleaning.')
            st.dataframe([{'Measure': label, 'Original': profile[key], 'Cleaned': cleaned[key]}
                          for label, key in [('Rows', 'rows'), ('Missing cells', 'missing_cells'), ('Duplicate rows', 'duplicate_rows')]],
                         hide_index=True, width='stretch')
            if cleaned['fill_values']:
                st.write('Values used to fill missing cells')
                st.dataframe([{'Column': key, 'Fill value': value} for key, value in cleaned['fill_values'].items()], hide_index=True)
            if not cleaned['rows']:
                st.warning('These choices removed every row. Discard the result or apply different choices.')
            st.write('Cleaned column profile')
            st.dataframe(cleaned['columns'], hide_index=True, width='stretch')
            if cleaned['statistics']:
                st.write('Cleaned numerical summaries')
                st.dataframe(cleaned['statistics'], hide_index=True, width='stretch')
            st.write('Cleaned potential outliers')
            show_outliers(cleaned.get('outliers'), 'cleaned')
            st.caption('Thresholds are recalculated from cleaned data. Filling or removing rows can change quartiles and flags.')
            st.write('Cleaned preview · up to 50 rows')
            if cleaned['preview']:
                st.dataframe(cleaned['preview'], hide_index=True, width='stretch')
            st.caption('Results are held in this session only. Preview order may change after duplicate removal. The original CSV has not been overwritten.')

if profile:
    with insights_tab:
        from autospark.insights import generate_insights, insight_text

        st.subheader('Automatic written insights')
        insight_options = ['Original dataset']
        if st.session_state.get('cleaned'):
            insight_options.append('Cleaned dataset')
        insight_source = st.radio('Data for insights', insight_options, horizontal=True)
        insight_profile = st.session_state['cleaned'][0] if insight_source == 'Cleaned dataset' else profile
        report = generate_insights(insight_profile, insight_source, profile if insight_source == 'Cleaned dataset' else None)
        st.caption(f"Describing: {report['source']} · computed from the full accepted dataset, not the preview")
        # Plain text prevents uploaded column names being interpreted as Markdown.
        for statement in report['statements']:
            st.text('• ' + statement)
        with st.expander('How to interpret these insights'):
            for note in report['notes']:
                st.text(note)
        suffix = 'cleaned' if insight_source == 'Cleaned dataset' else 'original'
        st.caption(f"Download source · {insight_source}. The Charts selection is separate.")
        st.download_button('Download insight summary', insight_text(report),
                           file_name=f'autospark-insights-{suffix}.txt', mime='text/plain')

if profile:
    with charts_tab:
        from autospark.recommendations import find_recommendations, chart_data
        from autospark.ranking import TASKS, explain
        import plotly.express as px

        st.subheader('Recommended charts')
        st.write('Explainable rules use inferred types and distinct-value counts. Review the column meaning before accepting a suggestion.')
        options = ['Original dataset']
        if st.session_state.get('cleaned'):
            options.append('Cleaned dataset')
        chart_source = st.radio('Data for charts', options, horizontal=True)
        chart_plan = st.session_state['cleaned'][1] if chart_source == 'Cleaned dataset' else None
        chart_profile = st.session_state['cleaned'][0] if chart_plan else profile
        mode = st.radio('Chart ordering', ['Rank by data quality', 'Original file order'], horizontal=True)
        original = mode == 'Original file order'
        family = focus = None
        if not original:
            left, right = st.columns(2)
            family = TASKS[left.selectbox('Analytical task', list(TASKS))]
            names = [c['column'] for c in chart_profile['columns']]
            focus = right.selectbox('Include a column', names, index=None, placeholder='Any column')
            st.caption('Up to ten suggestions. Choose a task to narrow the list. Higher scores favour complete fields, fewer categories, fewer flagged values and no filling. They cannot determine relevance.')
        if chart_profile['rows'] <= 4:
            st.info('This dataset has four rows or fewer. The table in Overview may be easier to read. For cleaned data, see the preview in Cleaning.')
        chart_context = (fingerprint, repr(chart_plan), mode, family, focus)
        if st.session_state.get('chart_context') != chart_context:
            st.session_state.pop('recommendations', None)
            st.session_state.pop('chart_result', None)
            st.session_state.pop('suggestion_index', None)
            st.session_state['chart_context'] = chart_context
        st.caption('Identifier-like names, constant columns and text columns with more than 20 distinct values are excluded. Rules are suggestions, not a trained machine-learning model.')
        if st.button('Generate recommendations'):
            st.session_state.pop('chart_result', None)
            st.session_state.pop('recommendations', None)
            try:
                with st.spinner('Checking column types and category counts…'):
                    st.session_state['recommendations'] = find_recommendations(
                        get_spark(), content, chart_plan, profile=chart_profile,
                        family=family, focus=focus, original=original)
            except Exception as error:
                logging.exception('Chart recommendation failed')
                show_processing_error(error, "Recommendations")
        choices = st.session_state.get('recommendations')
        if choices == []:
            st.info('No matching chart. Try a different task or clear the column selection. Columns may be constant, identifiers, empty or high-cardinality text. Review the data types and cleaning choices.')
        if choices:
            def chart_label(choice):
                return f"{choice['kind']}: {choice['x']}" + (f" / {choice['y']}" if choice['y'] else '')
            selection = st.selectbox('Suggested chart', range(len(choices)), key='suggestion_index', format_func=lambda i: chart_label(choices[i]))
            choice = choices[selection]
            st.write(f"Why this chart: {choice['reason']}")
            if 'score' in choice:
                with st.expander(f"Why this rank? Score {choice['score']:.2f} points"):
                    st.caption('Start with 100 × the lowest usable share. Deduct the costs below. Equal scores use alphabetical field order. This is a heuristic, not a confidence estimate.')
                    for detail in explain(choice):
                        st.text(detail)
            if st.button('Create chart', type='primary'):
                st.session_state.pop('chart_result', None)
                try:
                    with st.spinner('Spark is preparing the chart…'):
                        st.session_state['chart_result'] = (selection, chart_data(get_spark(), content, choice, chart_plan))
                except Exception as error:
                    logging.exception('Chart creation failed')
                    show_processing_error(error, "Chart creation")
            saved = st.session_state.get('chart_result')
            if saved and saved[0] == selection:
                payload = saved[1]
                st.caption(f"Usable rows before display limits · {payload['usable_rows']:,} of {chart_profile['rows']:,} · {chart_source}")
                if not payload['records']:
                    st.info('No valid observations remain for this chart.')
                else:
                    title = f'{chart_label(choice)} · {chart_source}'
                    labels = {'x': choice['x'], 'y': ('Row count' if choice['kind'] in ('Histogram', 'Category counts') else f"Mean {choice['y']}" if choice['kind'] != 'Scatter' else choice['y'])}
                    if choice['kind'] == 'Daily trend':
                        fig = px.line(payload['records'], x='x', y='y', markers=True, title=title, labels=labels, hover_data=['observations'])
                    elif choice['kind'] == 'Scatter':
                        fig = px.scatter(payload['records'], x='x', y='y', title=title, labels=labels)
                    else:
                        fig = px.bar(payload['records'], x='x', y='y', title=title, labels=labels,
                                     hover_data=['observations'] if choice['kind'] == 'Category mean' else None)
                        if choice['kind'] in ('Category counts', 'Category mean'):
                            fig.update_xaxes(type='category')
                    st.plotly_chart(fig, width='stretch')
                    st.caption(payload['note'])
                    st.caption('Charts describe the selected data. Filled values are estimates; a cleaned-data chart may differ from the original.')
