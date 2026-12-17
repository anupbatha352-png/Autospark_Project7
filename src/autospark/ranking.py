"""Task-specific chart shortlists. The scores express design preferences, not probabilities."""
from itertools import combinations, product
from heapq import nsmallest

from autospark.identifiers import identifier

TASKS = {
    "Explore all": None,
    "Inspect a distribution": "Histogram",
    "Count categories": "Category counts",
    "Compare group averages": "Category mean",
    "Track a daily average": "Daily trend",
    "Explore a relationship": "Scatter",
}
EXPLANATIONS = {
    "Histogram": "Compare the frequencies of equal-width numerical intervals.",
    "Category counts": "Count the records in each category.",
    "Category mean": "Compare the mean in each group. Check the observation counts before interpreting differences.",
    "Daily trend": "Compare mean values on observed dates. Missing dates do not imply zero.",
    "Scatter": "Inspect pairs of measurements. An association does not establish causation.",
}


def field_key(choice):
    return tuple(choice[key].casefold() if choice[key] else '' for key in ('x', 'y', 'kind'))


def candidates(metadata, family=None, focus=None, penalty_scale=1.0):
    """Enumerate over at most 200 fields. Do not collect the underlying records."""
    if family is not None and family not in EXPLANATIONS:
        raise ValueError('Unknown chart family.')
    fields = sorted((f for f in metadata if f['distinct'] >= 2 and not identifier(f['name'])),
                    key=lambda f: f['name'].casefold())
    nums = [f for f in fields if f['kind'] == 'numeric']
    cats = [f for f in fields if f['kind'] == 'category' and f['distinct'] <= 20]
    dates = [f for f in fields if f['kind'] == 'date']
    pools = {
        'Histogram': ((n,) for n in nums),
        'Category counts': ((c,) for c in cats),
        'Category mean': product(cats, nums),
        'Daily trend': product(dates, nums),
        'Scatter': combinations(nums, 2),
    }
    for kind, pairs in pools.items():
        if family and kind != family:
            continue
        for cols in pairs:
            if focus and all(c['name'] != focus for c in cols):
                continue
            coverage = min(c['usable'] for c in cols)
            imputed = [c['name'] for c in cols if c['filled']]
            flags = [c['flag_rate'] for c in cols if c['flag_rate'] is not None]
            levels = cols[0]['distinct'] if cols[0]['kind'] == 'category' else None
            category_cost = 5 * (levels - 2) / 18 if levels else 0
            flag_cost = 5 * max(flags, default=0)
            fill_cost = 10 if imputed else 0
            score = 100 * coverage - penalty_scale * (fill_cost + category_cost + flag_cost)
            yield dict(kind=kind, x=cols[0]['name'], y=cols[1]['name'] if len(cols)>1 else None,
                       score=round(score, 8), coverage=coverage, imputed=imputed, levels=levels,
                       flags=max(flags, default=None), category_cost=category_cost,
                       fill_cost=fill_cost, flag_cost=flag_cost,
                       unassessed=[c['name'] for c in cols if c['kind']=='numeric' and c['flag_rate'] is None],
                       reason=EXPLANATIONS[kind])


def ranked(metadata, family=None, focus=None, limit=10):
    return nsmallest(limit, candidates(metadata, family, focus),
                     key=lambda c: (-c['score'], field_key(c)))


def explain(choice):
    lines = [f"Lowest usable share across the selected fields: {choice['coverage']:.1%}. "
             "A row can still be missing a value in the other field."]
    if choice['levels']:
        lines.append(f"{choice['levels']} categories (−{choice['category_cost']:.2f} points).")
    if choice['imputed']:
        lines.append("Estimated values were filled before any duplicate removal in " +
                     ", ".join(choice['imputed']) + " (−10 points).")
    if choice['flags'] is not None:
        lines.append(f"Largest assessed outlier share: {choice['flags']:.1%} (−{choice['flag_cost']:.2f} points).")
    if choice['unassessed']:
        lines.append("Outliers were not assessed for " + ", ".join(choice['unassessed']) + ". No penalty applied.")
    return lines
