"""Small pure helpers for the dashboard charts. No Django imports, so they are easy to test."""
from datetime import timedelta

GREEN, RED, AMBER, GREY = '#15803d', '#b91c1c', '#d97706', '#cbd5e1'


def pct(part, total):
    """Whole-number percentage; 0 when there is nothing to divide by."""
    return round(part * 100 / total) if total else 0


def donut_gradient(parts):
    """CSS conic-gradient for a donut. `parts` is a list of (value, colour); empty data gives a grey ring."""
    total = sum(value for value, _ in parts)
    if not total:
        return f'conic-gradient({GREY} 0 360deg)'
    stops, start = [], 0.0
    for value, colour in parts:
        if not value:
            continue
        end = start + value * 360 / total
        stops.append(f'{colour} {start:.2f}deg {end:.2f}deg')
        start = end
    return 'conic-gradient(' + ', '.join(stops) + ')'


def daily_series(day_counts, end_date, days):
    """One entry per day for the `days` days ending on `end_date`.

    `day_counts` maps a date to a count. Returns [{'label', 'count', 'height'}] where height is 0-100
    (relative to the busiest day) and the label is only set every few days so the axis stays readable.
    """
    dates = [end_date - timedelta(days=n) for n in range(days - 1, -1, -1)]
    counts = [int(day_counts.get(d, 0)) for d in dates]
    busiest = max(counts) if counts else 0
    step = 1 if days <= 7 else 5
    series = []
    for i, (d, c) in enumerate(zip(dates, counts)):
        series.append({
            'date': d.strftime('%d %b'),
            'count': c,
            'height': round(c * 100 / busiest) if busiest else 0,
            'label': d.strftime('%d %b') if (days - 1 - i) % step == 0 else '',
        })
    return series


def add_bars(rows, key='count'):
    """Give each row a 'bar' width (0-100) relative to the biggest value, for simple horizontal bars."""
    top = max((r[key] for r in rows), default=0)
    for r in rows:
        r['bar'] = round(r[key] * 100 / top) if top else 0
    return rows
