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
        Inspection.objects.select_related("product", "inspector", "verified_data", "report")
        .prefetch_related("compliance_results"),
        user,
        "inspector",
    )


@login_required
def history_evidence(request):
    data = _visible_inspections(request.user).order_by("-created_at")

    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "").strip()
    date = request.GET.get("date", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    result = request.GET.get("result", "").strip()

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
        data = data.filter(created_at__date__gte=date)

    if date_to:
        data = data.filter(created_at__date__lte=date_to)

    if result:
        # Filter on the latest compliance outcome of each inspection.
        ids = [
            i.pk for i in data
            if (r := next(iter(i.compliance_results.all()), None)) and r.overall_status == result
        ]
        data = data.filter(pk__in=ids)

    page_obj = Paginator(data, PAGE_SIZE).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    return render(request, "history/history.html", {
        "data": page_obj,
        "page_obj": page_obj,
        "querystring": params.urlencode(),
        "status_choices": Inspection.Status.choices,
        "result_choices": [("compliant", "Compliant"), ("non_compliant", "Non-compliant"), ("requires_verification", "Requires verification")],
    })


@login_required
def inspection_detail(request, pk):
    # Same visibility rule as the list: opening someone else's inspection by URL gives a 404.
    inspection = get_object_or_404(
        _visible_inspections(request.user).prefetch_related("images"),
        pk=pk,
    )

    compliance = inspection.compliance_results.first()  # latest evaluation (Meta ordering is newest first)
    evaluations = list(compliance.evaluations.all()) if compliance else []
    analysis = (
        inspection.ai_analyses.filter(status="COMPLETED")
        .order_by("-processed_at", "-id").first()
    )
    ai_data = []
    if analysis and isinstance(analysis.structured_data, dict):
        for key, value in analysis.structured_data.items():
            if isinstance(value, (str, int, float)) and str(value).strip():
                ai_data.append((key.replace("_", " ").capitalize(), value))
    ocr_items = []
    for img in inspection.images.all():
        ocr = getattr(img, "ocr_result", None)
        if ocr and ocr.raw_text:
            ocr_items.append((img.get_image_type_display(), ocr.raw_text))

    nutrition = []
    vd = getattr(inspection, "verified_data", None)
    info = getattr(vd, "nutrition_information", None) if vd else None
    if isinstance(info, dict) and isinstance(info.get("values"), dict):
        for key, value in info["values"].items():
            if str(value).strip():
                nutrition.append((key.replace("_", " ").capitalize(), value))

    return render(request, "history/inspection_detail.html", {
        "nutrition": nutrition,
        "inspection": inspection,
        "compliance": compliance,
        "evaluations": evaluations,
        "ai_data": ai_data,
        "ocr_items": ocr_items,
    })
