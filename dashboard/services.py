"""
Numbers for the Dashboard page.

Everything is limited to what the signed-in user may see (same rule as History):
Admin - all inspections; Supervisor - Inspectors' inspections and their own; Inspector - only their own.

Compliance outcome of an inspection = the generated Report's result if there is one, otherwise the
latest ComplianceResult saved when the inspector verified the label. An inspection that has been
handed over for checking but has no result yet counts as "Needs Review". Everything else
(draft, image capture, OCR, ...) is "In progress", so the four groups always add up to the total.
"""
from collections import Counter
from datetime import timedelta

from django.db.models import Count, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce, TruncDate, Upper
from django.utils import timezone

from accounts.models import Role, User
from accounts.permissions import scope_by_owner
from compliance.models import ComplianceResult, PackStatus, RulePack
from inspections.models import Inspection
from products.models import Product
from reports.models import Report

from .charts import AMBER, GREEN, GREY, RED, add_bars, daily_series, donut_gradient, pct

# Date-range filter: query value -> number of days (None = all time).
RANGES = {'7': 7, '30': 30, '90': 90, 'all': None}
RANGE_LABELS = [('7', 'Last 7 days'), ('30', 'Last 30 days'), ('90', 'Last 90 days'), ('all', 'All time')]
DEFAULT_RANGE = '30'

# Inspection has left the inspector's hands but has no final result yet.
REVIEW_STATUSES = ['VERIFICATION_PENDING', 'VERIFIED', 'EVALUATING', 'COMPLETED']
# Still being worked on by the inspector.
IN_PROGRESS_STATUSES = ['DRAFT', 'IMAGE_CAPTURE', 'OCR_PROCESSING', 'OCR_COMPLETED', 'AI_PROCESSING',
                        'VERIFICATION_PENDING']

COMPLIANT = Report.Result.COMPLIANT
NON_COMPLIANT = Report.Result.NON_COMPLIANT
REQUIRES_VERIFICATION = Report.Result.REQUIRES_VERIFICATION

_REVIEW_Q = (Q(outcome=REQUIRES_VERIFICATION)
             | Q(outcome__isnull=True, status__in=REVIEW_STATUSES))

_BADGES = {
    COMPLIANT: ('Compliant', 'compliant'),
    NON_COMPLIANT: ('Non-Compliant', 'non_compliant'),
    REQUIRES_VERIFICATION: ('Review', 'review'),
    Report.Result.NOT_APPLICABLE: ('Not Applicable', 'neutral'),
}


def _with_outcome(queryset):
    """Add `outcome`: report result, else the latest saved compliance evaluation (upper-cased)."""
    latest = (ComplianceResult.objects.filter(inspection=OuterRef('pk'))
              .order_by('-evaluated_at', '-id').values('overall_status')[:1])
    return queryset.annotate(outcome=Coalesce('report__result', Upper(Subquery(latest))))


def normalise_range(value):
    return value if value in RANGES else DEFAULT_RANGE


def _person(first, last, username):
    return (f'{first or ""} {last or ""}'.strip()) or username


def _badge(inspection):
    """(label, css class) for one inspection row."""
    outcome = getattr(inspection, 'outcome', None)
    if outcome:
        return _BADGES.get(outcome, ('Review', 'review'))
    if inspection.status in REVIEW_STATUSES:
        return 'Review', 'review'
    return inspection.get_status_display(), 'neutral'


def _row(inspection, show_inspector):
    label, css = _badge(inspection)
    product = inspection.product
    return {
        'pk': inspection.pk,
        'number': inspection.inspection_number,
        'product': product.name if product else 'No product',
        'status_label': label,
        'status_class': css,
        'date': timezone.localtime(inspection.created_at).strftime('%d %b'),
        'inspector': (_person(inspection.inspector.first_name, inspection.inspector.last_name,
                              inspection.inspector.username) if show_inspector else ''),
    }


def _rows(queryset, limit, show_inspector):
    qs = queryset.select_related('product', 'inspector')[:limit]
    return [_row(i, show_inspector) for i in qs]


def _top_violations(reports, limit):
    counts = Counter()
    for snapshot in reports.values_list('snapshot', flat=True):
        for v in (snapshot or {}).get('violations', []):
            name = (v.get('message') or v.get('rule') or '').strip()
            if name:
                counts[name] += 1
    return add_bars([{'name': n, 'count': c} for n, c in counts.most_common(limit)])


def _per_inspector(inspections, limit=8):
    rows = (inspections.values('inspector__first_name', 'inspector__last_name', 'inspector__username')
            .annotate(count=Count('id')).order_by('-count')[:limit])
    return add_bars([
        {'name': _person(r['inspector__first_name'], r['inspector__last_name'], r['inspector__username']),
         'count': r['count']}
        for r in rows
    ])


def _by_category(inspections, limit=6):
    """Share of inspections that passed, per product category (only inspections with a final result)."""
    decided = inspections.filter(outcome__in=[COMPLIANT, NON_COMPLIANT])
    rows = (decided.values('product__category')
            .annotate(total=Count('id'), ok=Count('id', filter=Q(outcome=COMPLIANT)))
            .order_by('-total')[:limit])
    return [{'name': r['product__category'] or 'Uncategorised', 'total': r['total'],
             'rate': pct(r['ok'], r['total'])} for r in rows]


def get_dashboard_data(user, range_key=DEFAULT_RANGE, recent_limit=5, violation_limit=5):
    range_key = normalise_range(range_key)
    days = RANGES[range_key]
    now = timezone.now()
    today = timezone.localdate()
    week_ago = now - timedelta(days=7)

    visible = _with_outcome(scope_by_owner(Inspection.objects.all(), user, 'inspector'))
    inspections = visible.filter(created_at__gte=now - timedelta(days=days)) if days else visible
    is_admin, is_supervisor = user.role == Role.ADMIN, user.role == Role.SUPERVISOR
    is_inspector = not (is_admin or is_supervisor)
    show_inspector = not is_inspector  # Inspectors only ever see their own rows

    agg = inspections.aggregate(
        total=Count('id'),
        compliant=Count('id', filter=Q(outcome=COMPLIANT)),
        non_compliant=Count('id', filter=Q(outcome=NON_COMPLIANT)),
        review=Count('id', filter=_REVIEW_Q),
    )
    total = agg['total']
    this_week = visible.filter(created_at__gte=week_ago).count()

    cards = [
        {'label': 'Total Inspections', 'value': total, 'sub': f'↑ {this_week} this week', 'tone': 'total'},
        {'label': 'Compliant', 'value': agg['compliant'], 'sub': f"{pct(agg['compliant'], total)}%", 'tone': 'compliant'},
        {'label': 'Non-Compliant', 'value': agg['non_compliant'], 'sub': f"{pct(agg['non_compliant'], total)}%",
         'tone': 'non_compliant'},
        {'label': 'Needs Review', 'value': agg['review'], 'sub': f"{pct(agg['review'], total)}%", 'tone': 'review'},
    ]

    other = max(total - agg['compliant'] - agg['non_compliant'] - agg['review'], 0)
    donut = {
        'style': donut_gradient([(agg['compliant'], GREEN), (agg['non_compliant'], RED),
                                 (agg['review'], AMBER), (other, GREY)]),
        'total': total,
        'legend': [
            {'label': 'Compliant', 'value': agg['compliant'], 'colour': GREEN},
            {'label': 'Non-Compliant', 'value': agg['non_compliant'], 'colour': RED},
            {'label': 'Needs Review', 'value': agg['review'], 'colour': AMBER},
            {'label': 'In progress / other', 'value': other, 'colour': GREY},
        ],
    }

    trend_days = days if days and days <= 30 else 30
    per_day = {
        r['d']: r['c']
        for r in (visible.filter(created_at__gte=now - timedelta(days=trend_days))
                  .annotate(d=TruncDate('created_at')).values('d').annotate(c=Count('id')))
    }
    trend = {'days': trend_days, 'series': daily_series(per_day, today, trend_days),
             'total': sum(per_day.values())}

    reports = Report.objects.filter(inspection__in=inspections)
    data = {
        'range': range_key,
        'range_options': RANGE_LABELS,
        'range_label': dict(RANGE_LABELS)[range_key],
        'role': user.role,
        'is_admin': is_admin,
        'is_supervisor': is_supervisor,
        'is_inspector': is_inspector,
        'cards': cards,
        'donut': donut,
        'trend': trend,
        'categories': _by_category(inspections),
        'recent': _rows(inspections.order_by('-created_at'), recent_limit, show_inspector),
        'violations': _top_violations(reports, violation_limit),
    }

    if is_admin or is_supervisor:
        data['per_inspector'] = _per_inspector(inspections)
        data['awaiting_review'] = {
            'count': agg['review'],
            'rows': _rows(inspections.filter(_REVIEW_Q).order_by('-created_at'), 5, True),
        }

    if is_supervisor:
        data['recent_non_compliant'] = _rows(
            inspections.filter(outcome=NON_COMPLIANT).order_by('-created_at'), 5, True)

    if is_admin:
        month_start = timezone.localtime(now).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        users = User.objects.aggregate(active=Count('id', filter=Q(is_active=True)),
                                       inactive=Count('id', filter=Q(is_active=False)))
        packs = RulePack.objects.filter(status=PackStatus.ACTIVE).annotate(rules=Count('items')).order_by('name')
        data['admin'] = {
            'users_active': users['active'],
            'users_inactive': users['inactive'],
            'products_week': Product.objects.filter(created_at__gte=week_ago).count(),
            'reports_month': Report.objects.filter(generated_at__gte=month_start).count(),
            'packs': [{'name': p.name, 'version': p.version, 'rules': p.rules} for p in packs],
        }

    if is_inspector:
        data['mine'] = {
            'today': visible.filter(created_at__date=today).count(),
            'week': this_week,
            'in_progress': _rows(visible.filter(status__in=IN_PROGRESS_STATUSES).order_by('-updated_at'), 5, False),
        }

    return data