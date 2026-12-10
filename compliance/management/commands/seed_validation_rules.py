from django.core.management.base import BaseCommand
from django.db import transaction

from compliance import services
from compliance.engine.evaluator import validate_rule_config
from compliance.models import ComplianceRule, RuleCategory, RulePack

PACK_NAME = 'FSSAI Basic Label Pack'

# title, category, severity, regulation, rule_type, parameters, failure message
NEW_RULES = [
    ('MRP must be greater than zero', 'Quantity & Price', 'critical', 'Legal Metrology (Packaged Commodities) Rules 2011',
     'numeric_min', {'fields': ['mrp'], 'min': 0, 'exclusive': True},
     'MRP must be greater than zero.'),
    ('Expiry date must not be earlier than the manufacturing date', 'Date Marking', 'critical',
     'FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2',
     'date_order', {'first_field': 'manufacturing_date', 'second_field': 'expiry_date'},
     'Expiry date is earlier than the manufacturing date.'),
    ('FSSAI licence number must be 14 digits', 'Mandatory Declarations', 'critical',
     'FSS (Licensing & Registration of Food Businesses) Regs 2011',
     'regex', {'fields': ['fssai_license'], 'pattern': r'(?<!\d)\d{14}(?!\d)', 'expect': 'match',
               'fail_detail': 'FSSAI licence / registration number must be exactly 14 digits.'},
     'FSSAI licence number is not a valid 14-digit number.'),
]


def _next_code():
    nums = [int(c.split('-')[1]) for c in ComplianceRule.objects.values_list('code', flat=True)
            if c.startswith('R-') and c.split('-')[1].isdigit()]
    return f'R-{(max(nums) if nums else 0) + 1:03d}'


class Command(BaseCommand):
    help = 'Add the MRP > 0, date-order and 14-digit FSSAI rules to the FSSAI Basic Label Pack (safe to re-run).'

    @transaction.atomic
    def handle(self, *args, **options):
        pack = RulePack.objects.filter(name=PACK_NAME).first()
        if pack is None:
            self.stderr.write('Run `python manage.py seed_compliance` first: the basic pack does not exist.')
            return
        for title, cat, severity, ref, rtype, params, message in NEW_RULES:
            problems = validate_rule_config(rtype, params, [], 'non_compliant')
            if problems:
                raise ValueError(f'{title}: {problems}')
            rule = ComplianceRule.objects.filter(title=title).first()
            if rule is None:
                category, _ = RuleCategory.objects.get_or_create(name=cat)
                rule = ComplianceRule.objects.create(
                    code=_next_code(), title=title, category=category, severity=severity, regulation_ref=ref)
                services.add_version(rule, {'rule_type': rtype, 'parameters': params, 'applies_when': [],
                                            'on_fail': 'non_compliant', 'failure_message': message},
                                     None, 'Added: label data validation rule')
            services.set_pack_rule(pack, rule)
            self.stdout.write(f'{rule.code}  {title}')
        self.stdout.write(self.style.SUCCESS('Validation rules added to the basic pack.'))
