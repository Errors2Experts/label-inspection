from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from accounts.permissions import scope_by_owner
from inspections.models import Inspection

PAGE_SIZE = 10


def _visible_inspections(user):
    """Admin - all; Supervisor - their Inspectors' inspections and their own; Inspector - only their own."""
    return scope_by_owner(
        Inspection.objects.select_related("product", "inspector", "verified_data"),
        user,
        "inspector",
    )


@login_required
def history_evidence(request):
    data = _visible_inspections(request.user).order_by("-created_at")

    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    date = request.GET.get("date", "").strip()

    if q:
        data = data.filter(
            Q(inspection_number__icontains=q)
            | Q(product__name__icontains=q)
            | Q(product__barcode__icontains=q)
            | Q(verified_data__product_name__icontains=q)
            | Q(verified_data__barcode__icontains=q)
        ).distinct()

    if status:
        data = data.filter(status=status)

    if date:
        data = data.filter(created_at__date=date)

    page_obj = Paginator(data, PAGE_SIZE).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    return render(request, "history/history.html", {
        "data": page_obj,
        "page_obj": page_obj,
        "querystring": params.urlencode(),
        "status_choices": Inspection.Status.choices,
    })


@login_required
def inspection_detail(request, pk):
    # Same visibility rule as the list: opening someone else's inspection by URL gives a 404.
    inspection = get_object_or_404(
        _visible_inspections(request.user).prefetch_related("images"),
        pk=pk,
    )

    return render(request, "history/inspection_detail.html", {
        "inspection": inspection,
    })
