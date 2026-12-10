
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

    # The batch / lot number has its own field on the verification page. The batch rule (R-008)
    # looks for "batch" / "lot" in the declarations, so include it there for the evaluation.
    batch_number = (getattr(verified_data, "batch_number", "") or "").strip()
    if batch_number:
        declarations = cleaned_data.get("other_declarations", "")
        cleaned_data["other_declarations"] = (
            f"Batch No: {batch_number}. {declarations}"
        ).strip()

    # Same for the storage instructions (rule R-017 looks for words like "store" / "keep in").
    storage = (getattr(verified_data, "storage_instructions", "") or "").strip()
    if storage:
        declarations = cleaned_data.get("other_declarations", "")
        cleaned_data["other_declarations"] = (
            f"Store: {storage}. {declarations}"
        ).strip()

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
