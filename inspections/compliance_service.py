
from django.utils import timezone

from compliance.engine.evaluator import DATA_FIELDS
from compliance.services import (
    ComplianceError,
    clean_data,
    evaluate,
    select_pack,
)

from .models import VerifiedInspectionData


def evaluate_inspection_compliance(inspection, user=None):
    """
    Evaluate an inspector-verified inspection using the
    applicable Compliance RulePack.
    """

    # 1. Retrieve verified inspection data.
    verified_data = (
        VerifiedInspectionData.objects
        .filter(
            inspection=inspection,
            is_verified=True,
        )
        .first()
    )

    if verified_data is None:
        raise ComplianceError(
            "Verified inspection data was not found."
        )

    # 2. Resolve the product category.
    category = (verified_data.product_category or "").strip()

    if not category:
        raise ComplianceError(
            "Product category is required for compliance evaluation."
        )

    # 3. Select the applicable active RulePack.
    evaluation_date = timezone.localdate()

    pack = select_pack(
        category=category,
        on=evaluation_date,
    )

    if pack is None:
        raise ComplianceError(
            f"No active Compliance RulePack found for category: {category}"
        )

    # 4. Prepare the verified label data.
    raw_data = {
        field: getattr(verified_data, field, None)
        for field in DATA_FIELDS
    }

    cleaned_data = clean_data(raw_data)

    # 5. Execute the existing Compliance evaluator.
    result = evaluate(
        data=cleaned_data,
        pack=pack,
        user=user,
        reference=inspection.inspection_number,
        reference_date=evaluation_date,
        inspection=inspection,
    )

    return result
