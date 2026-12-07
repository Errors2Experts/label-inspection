from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from inspections.models import Inspection
from reports.models import Report

PASSWORD = 'Str0ng!Passw0rd'


class DashboardTests(TestCase):
    """What each role sees on the dashboard, and the date-range filter."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user('admin1', 'admin1@lip.test', PASSWORD, role='admin')
        cls.sup = User.objects.create_user('sup1', 'sup1@lip.test', PASSWORD, role='supervisor')
        cls.sup2 = User.objects.create_user('sup2', 'sup2@lip.test', PASSWORD, role='supervisor')
        cls.insp = User.objects.create_user('insp1', 'insp1@lip.test', PASSWORD, role='inspector')
        cls.insp2 = User.objects.create_user('insp2', 'insp2@lip.test', PASSWORD, role='inspector')
        cls.mine = cls.make('INS-1', cls.insp, Report.Result.COMPLIANT)
        cls.theirs = cls.make('INS-2', cls.insp2, Report.Result.NON_COMPLIANT)
        cls.by_sup = cls.make('INS-3', cls.sup, None)
        cls.by_sup2 = cls.make('INS-4', cls.sup2, Report.Result.COMPLIANT)

    @classmethod
    def make(cls, number, inspector, result):
        inspection = Inspection.objects.create(inspection_number=number, inspector=inspector)
        if result:
            Report.objects.create(report_number=f'R-{number}', inspection=inspection, generated_by=inspector,
                                  result=result, pdf_file='reports/test.pdf')
        return inspection

    def get(self, user, **params):
        self.client.force_login(user)
        return self.client.get(reverse('page-dashboard'), params)

    def total(self, user, **params):
        return self.get(user, **params).context['cards'][0]['value']

    def test_requires_login(self):
        self.assertEqual(self.client.get(reverse('page-dashboard')).status_code, 302)

    def test_admin_sees_every_inspection(self):
        self.assertEqual(self.total(self.admin), 4)

    def test_supervisor_sees_inspectors_and_own_only(self):
        self.assertEqual(self.total(self.sup), 3)  # insp1, insp2 and their own; not sup2's

    def test_inspector_sees_only_own(self):
        self.assertEqual(self.total(self.insp), 1)

    def test_cards_count_report_results(self):
        cards = {c['label']: c['value'] for c in self.get(self.admin).context['cards']}
        self.assertEqual(cards['Compliant'], 2)
        self.assertEqual(cards['Non-Compliant'], 1)

    def test_role_sections(self):
        admin = self.get(self.admin).context
        self.assertTrue(admin['is_admin'])
        self.assertIn('admin', admin)
        self.assertIn('per_inspector', admin)
        sup = self.get(self.sup).context
        self.assertIn('recent_non_compliant', sup)
        self.assertNotIn('admin', sup)
        insp = self.get(self.insp).context
        self.assertIn('mine', insp)
        self.assertNotIn('per_inspector', insp)
        self.assertNotIn('admin', insp)

    def test_date_range_filter(self):
        Inspection.objects.filter(pk=self.mine.pk).update(created_at=timezone.now() - timezone.timedelta(days=100))
        self.assertEqual(self.total(self.admin, range='30'), 3)
        self.assertEqual(self.total(self.admin, range='all'), 4)

    def test_bad_range_falls_back_to_default(self):
        self.assertEqual(self.get(self.admin, range='abc').context['range'], '30')

    def test_page_renders_for_every_role(self):
        for user in (self.admin, self.sup, self.insp):
            self.assertEqual(self.get(user).status_code, 200, user.role)
