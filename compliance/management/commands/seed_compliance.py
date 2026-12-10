
from datetime import date

from django.core.management.base import BaseCommand
from django.db import transaction

from compliance import services
from compliance.engine.evaluator import validate_rule_config

# Existing FSSAI rules
from compliance.fssai_rules import (
    CATEGORIES as FSSAI_CATEGORIES,
    PACKS as FSSAI_PACKS,
    RULES as FSSAI_RULES,
)

# New Legal Metrology rules
from compliance.legal_metrology_rules import (
    CATEGORIES as LM_CATEGORIES,
    PACK as LM_PACK,
    RULES as LM_RULES,
)

from compliance.models import ComplianceRule, RuleCategory, RulePack


class Command(BaseCommand):
    help = (
        "Load Legal Metrology and FSSAI compliance categories, "
        "rules and rule packs. Safe to re-run; never overwrites admin edits."
    )

    @transaction.atomic
    def handle(self, *args, **options):

        # -------------------------------------------------
        # 1. COMBINE BOTH FRAMEWORKS
        # -------------------------------------------------

        all_categories = FSSAI_CATEGORIES + LM_CATEGORIES
        all_rules = FSSAI_RULES + LM_RULES
        all_packs = FSSAI_PACKS + [LM_PACK]

        # -------------------------------------------------
        # 2. CREATE RULE CATEGORIES
        # -------------------------------------------------

        categories = {}

        for name, description in all_categories:
            categories[name], _ = RuleCategory.objects.get_or_create(
                name=name,
                defaults={
                    "description": description,
                },
            )

        # -------------------------------------------------
        # 3. CREATE COMPLIANCE RULES
        # -------------------------------------------------

        rules = {}

        for (
            code,
            title,
            category,
            severity,
            regulation_ref,
            rule_type,
            parameters,
            applies_when,
            on_fail,
            failure_message,
        ) in all_rules:

            # Validate rule configuration before saving.
            problems = validate_rule_config(
                rule_type,
                parameters,
                applies_when,
                on_fail,
            )

            if problems:
                raise ValueError(
                    f"{code}: {problems}"
                )

            rule, _ = ComplianceRule.objects.get_or_create(
                code=code,
                defaults={
                    "title": title,
                    "category": categories[category],
                    "severity": severity,
                    "regulation_ref": regulation_ref,
                },
            )

            # Create the first version only if the rule
            # does not already have any versions.
            if not rule.versions.exists():

                services.add_version(
                    rule,
                    {
                        "rule_type": rule_type,
                        "parameters": parameters,
                        "applies_when": applies_when,
                        "on_fail": on_fail,
                        "failure_message": failure_message,
                    },
                    None,
                    "Seeded: compliance rule",
                )

            rules[code] = rule

        # -------------------------------------------------
        # 4. CREATE RULE PACKS
        # -------------------------------------------------

        created_packs = {}

        for pack_spec in all_packs:

            spec = dict(pack_spec)

            rule_codes = spec.pop("rules")
            extends = spec.pop("extends")
            effective_from = spec.pop("effective_from")

            spec["effective_from"] = (
                date.fromisoformat(effective_from)
                if effective_from
                else None
            )

            pack_name = spec.pop("name")

            pack, _ = RulePack.objects.get_or_create(
                name=pack_name,
                defaults=spec,
            )

            created_packs[pack.name] = pack

            # Link the parent pack if one is configured.
            if (
                extends
                and pack.extends_id is None
                and extends in created_packs
            ):
                pack.extends = created_packs[extends]
                pack.save(update_fields=["extends"])

            # Add only missing rules.
            existing_rules = set(
                pack.items.values_list(
                    "rule__code",
                    flat=True,
                )
            )

            for code in rule_codes:

                if code not in existing_rules:

                    services.set_pack_rule(
                        pack,
                        rules[code],
                    )

        # -------------------------------------------------
        # 5. DISPLAY RESULTS
        # -------------------------------------------------

        self.stdout.write(
            self.style.SUCCESS(
                "\nCompliance rule seeding completed successfully!"
            )
        )

        self.stdout.write(
            f"\nTotal rules: {ComplianceRule.objects.count()}"
        )

        self.stdout.write(
            f"Total categories: {RuleCategory.objects.count()}"
        )

        self.stdout.write(
            f"Total rule packs: {RulePack.objects.count()}"
        )

        self.stdout.write("\nAvailable Rule Packs:")

        for pack in RulePack.objects.all():

            self.stdout.write(
                f"  {pack.name} | "
                f"{pack.version} | "
                f"{pack.items.count()} rules | "
                f"Status: {pack.status}"
            )
