"""
Legal Metrology rule catalogue.

Primary framework:
    Legal Metrology (Packaged Commodities) Rules, 2011,
    read with applicable amendments.

This catalogue is the initial foundation. It uses fields currently
available in VerifiedInspectionData and the existing compliance evaluator.

Important:
    Missing OCR data must not automatically be treated as proof that
    a declaration is absent. Uncertain checks require inspector review.
"""

LM = "Legal Metrology (Packaged Commodities) Rules, 2011"

NON_COMPLIANT = "non_compliant"
REQUIRES_VERIFICATION = "requires_verification"


# ---------------------------------------------------------
# RULE CATEGORIES
# ---------------------------------------------------------

CATEGORIES = [
    (
        "LM - Mandatory Declarations",
        "Mandatory declarations required on applicable pre-packaged commodities.",
    ),
    (
        "LM - Quantity and Price",
        "Net quantity and retail price declarations.",
    ),
    (
        "LM - Imported Commodities",
        "Additional declarations applicable to imported commodities.",
    ),
]


# ---------------------------------------------------------
# LEGAL METROLOGY RULES
#
# Tuple structure:
# code, title, category, severity, regulation_ref,
# rule_type, parameters, applies_when, on_fail, failure_message
# ---------------------------------------------------------

RULES = [

    # 1. Maximum Retail Price
    (
        "LM-001",
        "Maximum Retail Price (MRP) must be declared",
        "LM - Quantity and Price",
        "critical",
        LM,
        "required",
        {
            "fields": ["mrp"],
            "on_missing": "requires_verification",
        },
        [],
        REQUIRES_VERIFICATION,
        "MRP was not extracted. Inspect the package to confirm whether it is declared.",
    ),

    # 2. Common / generic product name
    (
        "LM-002",
        "Common or generic name of the commodity must be declared",
        "LM - Mandatory Declarations",
        "critical",
        LM,
        "required",
        {
            "fields": ["product_name"],
            "on_missing": "requires_verification",
        },
        [],
        REQUIRES_VERIFICATION,
        "Common or generic commodity name was not extracted. Verify the package.",
    ),

    # 3. Manufacturer / packer / importer details
    (
        "LM-003",
        "Applicable manufacturer, packer or importer details must be declared",
        "LM - Mandatory Declarations",
        "critical",
        LM,
        "required",
        {
            "fields": ["manufacturer", "packer", "importer"],
            "mode": "any",
            "on_missing": "requires_verification",
        },
        [],
        REQUIRES_VERIFICATION,
        "Manufacturer, packer or importer details were not extracted. Verify the applicable declaration.",
    ),

    # 4. Net quantity
    (
        "LM-004",
        "Net quantity must be declared with an appropriate unit",
        "LM - Quantity and Price",
        "critical",
        LM,
        "quantity_format",
        {
            "field": "net_quantity",
            "on_missing": "requires_verification",
        },
        [],
        REQUIRES_VERIFICATION,
        "Net quantity was not extracted or could not be verified. Inspect the package.",
    ),

    # 5. Country of origin - imported commodities only
    (
        "LM-005",
        "Country of origin must be declared for imported commodities",
        "LM - Imported Commodities",
        "major",
        LM,
        "contains_any",
        {
            "fields": ["other_declarations"],
            "keywords": [
                "country of origin",
                "origin",
                "made in",
                "product of",
            ],
            "fail_detail": (
                "Country-of-origin declaration was not identified. "
                "Verify the imported package."
            ),
        },
        [
            {
                "field": "importer",
                "op": "present",
            }
        ],
        REQUIRES_VERIFICATION,
        "Country of origin needs verification on the package.",
    ),

    # 6. Month and year of import - imported commodities only
    (
        "LM-006",
        "Month and year of import must be verified for imported commodities",
        "LM - Imported Commodities",
        "major",
        LM,
        "contains_any",
        {
            "fields": ["other_declarations"],
            "keywords": [
                "month and year of import",
                "date of import",
                "import date",
                "imported on",
                "imported in",
            ],
            "fail_detail": (
                "Month and year of import were not identified. "
                "Verify the applicable declaration."
            ),
        },
        [
            {
                "field": "importer",
                "op": "present",
            }
        ],
        REQUIRES_VERIFICATION,
        "Month and year of import need verification on the package.",
    ),
]


# ---------------------------------------------------------
# RULE PACK
# ---------------------------------------------------------

PACK = {
    "name": "Legal Metrology - Packaged Commodities",
    "version": "v1.0",
    "applies_to": "Applicable pre-packaged commodities",
    "status": "active",
    "effective_from": None,
    "regulation_ref": LM,
    "product_categories": [],
    "extends": None,
    "description": (
        "Primary compliance framework for applicable pre-packaged "
        "commodities under Legal Metrology. This initial catalogue "
        "contains checks supported by the current verified-data model. "
        "Additional declarations, exemptions and category-specific "
        "requirements must be added after extending the data model "
        "and validating the applicable regulations."
    ),
    "rules": [rule[0] for rule in RULES],
}