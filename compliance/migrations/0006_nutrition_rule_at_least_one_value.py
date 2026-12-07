from django.db import migrations
from django.db.models import Max

NEW_CONFIG = {
    'rule_type': 'nutrition_present',
    'parameters': {},
    'applies_when': [],
    'on_fail': 'non_compliant',
    'failure_message': 'Nutritional information is missing: at least one nutrition value must be declared.',
}
NOTE = 'Nutrition panel passes when at least one nutrition value is declared'


def update_nutrition_rule(apps, schema_editor):
    """R-010 was a manual check, so every product ended as "Requires Verification".
    Add a new version that passes with one or more nutrition values, and point pack items at it."""
    ComplianceRule = apps.get_model('compliance', 'ComplianceRule')
    RuleVersion = apps.get_model('compliance', 'RuleVersion')
    RulePackItem = apps.get_model('compliance', 'RulePackItem')

    rule = ComplianceRule.objects.filter(code='R-010').first()
    if rule is None:
        return  # rules not seeded yet; seed_compliance already loads the new definition
    current = rule.versions.filter(is_current=True).first()
    if current is not None and current.rule_type == NEW_CONFIG['rule_type']:
        return  # already updated

    last = rule.versions.aggregate(m=Max('version_number'))['m'] or 0
    rule.versions.filter(is_current=True).update(is_current=False)
    new = RuleVersion.objects.create(rule=rule, version_number=last + 1, change_note=NOTE, **NEW_CONFIG)
    RulePackItem.objects.filter(rule=rule).update(rule_version=new)


class Migration(migrations.Migration):

    dependencies = [
        ('compliance', '0005_ruleevaluation_review_decision_and_more'),
    ]

    operations = [
        migrations.RunPython(update_nutrition_rule, migrations.RunPython.noop),
    ]
