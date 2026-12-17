"""Deterministic, descriptive statements from complete Spark profile results."""
from math import isfinite
from autospark.identifiers import identifier


def number(value):
    if value is None:
        return None
    try:
        if not isfinite(float(value)):
            return None
        if value != 0 and abs(value) < 0.01:
            return f'{value:.3g}'
        return f'{value:,.2f}'.rstrip('0').rstrip('.')
    except (TypeError, ValueError, OverflowError):
        return None


def generate_insights(profile, source='Original dataset', original=None):
    rows, columns = profile['rows'], profile['column_count']
    statements = [f'This dataset contains {rows:,} rows and {columns:,} columns.']
    notes = ['These are rule-based descriptions of computed results, not predictions or causal conclusions. Column types are inferred; review their meaning.']
    if rows == 0:
        statements.append('No rows remain, so percentages and numerical observations are not reported.')
    else:
        cells = rows * columns
        missing = profile['missing_cells']
        if missing:
            statements.append(f'{missing:,} of {cells:,} cells are missing ({100 * missing / cells:.2f}% of all cells).')
        else:
            statements.append('No missing cells were detected under the current missing-value rules.')
        duplicates = profile['duplicate_rows']
        if duplicates:
            statements.append(f'There are {duplicates:,} duplicate rows beyond the first occurrence ({100 * duplicates / rows:.2f}% of rows).')
        else:
            statements.append('No duplicate rows were detected using the inferred data types.')
        missing_columns = sorted((c for c in profile['columns'] if c['missing']), key=lambda c: (-c['missing'], c['column']))
        for col in missing_columns[:5]:
            statements.append(f"Column “{col['column']}” has {col['missing']:,} missing values among {rows:,} rows ({100 * col['missing'] / rows:.2f}%).")
        if len(missing_columns) > 5:
            notes.append(f'{len(missing_columns) - 5} additional columns with missing values are listed in the column profile.')
        numeric = [s for s in profile['statistics'] if not identifier(s['column'])]
        for stats in numeric[:5]:
            name = stats['column']
            if not stats['count']:
                statements.append(f'Column “{name}” has no non-missing numerical values to summarise.')
                continue
            mean, low, high = (number(stats.get(k)) for k in ['mean', 'min', 'max'])
            if None in (mean, low, high):
                statements.append(f'Column “{name}” contains a non-finite numerical summary; no mean or range is reported here. Review its values.')
                continue
            statements.append(f'Column “{name}” has an average of approximately {mean}, with a minimum of {low} and maximum of {high}, across {stats["count"]:,} non-missing numerical values.')
        if len(numeric) > 5:
            notes.append(f'{len(numeric) - 5} additional numerical columns are listed in the numerical summaries.')
    flagged = [item for item in profile.get('outliers', []) if item['potential_outliers']]
    for item in flagged[:5]:
        statements.append(f"For column “{item['column']}”, the 1.5 × IQR rule flags {item['potential_outliers']:,} of {item['finite_count']:,} finite observations ({item['outlier_percent']:.2f}%) as potential outliers.")
    if len(flagged) > 5:
        notes.append(f'{len(flagged) - 5} additional flagged columns are shown in the potential outliers table.')
    if profile.get('outliers'):
        notes.append('Outlier flags are exploratory, not proof of errors. Values strictly outside Q1 − 1.5 × IQR and Q3 + 1.5 × IQR are flagged. Fewer than four finite observations and identifier-like names are not assessed. No outlier values are automatically removed.')
    if original is not None:
        statements.append(f'Compared with the original dataset, the row count changed from {original["rows"]:,} to {rows:,}; missing cells from {original["missing_cells"]:,} to {profile["missing_cells"]:,}; and duplicate rows from {original["duplicate_rows"]:,} to {profile["duplicate_rows"]:,}.')
        notes.append('Cleaning changes the analysed data. Filled values are estimates, not newly observed measurements. Each cleaning plan starts from the original CSV.')
        fills = profile.get('fill_values', {})
        for name, value in list(fills.items())[:5]:
            statements.append(f'The applied fill value for column “{name}” was approximately {number(value)}.')
        if len(fills) > 5:
            notes.append('Additional applied fill values are shown in the cleaning comparison.')
    notes.append('Missing means null, whitespace-only or numerical NaN under the profiling rules. Text such as N/A is not automatically treated as missing. Percentages use the selected dataset; values are rounded for readability.')
    return dict(source=source, statements=statements, notes=notes)


def insight_text(report):
    return '\n'.join([f'AutoSpark Analytics — {report["source"]}', '',
                      *['- ' + s for s in report['statements']], '',
                      'Interpretation notes:', *['- ' + s for s in report['notes']]])
