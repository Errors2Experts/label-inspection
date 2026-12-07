from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404
from django.db.models import Q

from accounts.permissions import scope_by_owner
from inspections.models import Inspection

PAGE_SIZE = 10  # inspections per page on History & Evidence


def _visible_inspections(user):
    """Admin: all. Supervisor: Inspectors' inspections and their own. Inspector: only their own."""
    return scope_by_owner(Inspection.objects.all(), user, 'inspector')


@login_required
def history_evidence(request):
    data = (
        _visible_inspections(request.user)
        .select_related("product", "inspector", "verified_data")
        .order_by("-created_at")
    )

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

    # Paginate so a long history does not need endless scrolling.
    page_obj = Paginator(data, PAGE_SIZE).get_page(request.GET.get("page"))

    # Keep the active filters in the Previous / Next links.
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
    inspection = get_object_or_404(
        _visible_inspections(request.user)
        .select_related("product", "inspector", "verified_data")
        .prefetch_related("images"),
        pk=pk,
    )

    return render(request, "history/inspection_detail.html", {
        "inspection": inspection,
    })
