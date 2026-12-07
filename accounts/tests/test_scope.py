from django.urls import reverse

from products.models import Product

from .base import PASSWORD, AccountsTestCase, User


class ProductVisibilityTests(AccountsTestCase):
    """Admin sees all; a Supervisor sees Inspectors' products and their own; an Inspector sees only their own."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.other_supervisor = User.objects.create_user('sup2', 'sup2@lip.test', PASSWORD, role='supervisor')
        cls.other_inspector = User.objects.create_user('insp2', 'insp2@lip.test', PASSWORD, role='inspector')
        cls.p_insp = Product.objects.create(name='By Inspector 1', gtin='4006381333931', created_by=cls.inspector)
        cls.p_insp2 = Product.objects.create(name='By Inspector 2', gtin='036000291452', created_by=cls.other_inspector)
        cls.p_sup = Product.objects.create(name='By Supervisor 1', gtin='96385074', created_by=cls.supervisor)
        cls.p_sup2 = Product.objects.create(name='By Supervisor 2', gtin='5000112637922', created_by=cls.other_supervisor)

    def names(self, user):
        self.login_as(user)
        data = self.client.get(reverse('product-list')).data
        rows = data['results'] if isinstance(data, dict) else data
        return {row['name'] for row in rows}

    def test_m2_tc_200_admin_sees_every_product(self):
        """Visibility | Admin lists products | all four"""
        self.assertEqual(
            self.names(self.admin),
            {'By Inspector 1', 'By Inspector 2', 'By Supervisor 1', 'By Supervisor 2'},
        )

    def test_m2_tc_201_supervisor_sees_inspectors_and_own_only(self):
        """Visibility | Supervisor lists products | both inspectors' products and own, not the other supervisor's"""
        self.assertEqual(self.names(self.supervisor), {'By Inspector 1', 'By Inspector 2', 'By Supervisor 1'})

    def test_m2_tc_202_inspector_sees_only_own(self):
        """Visibility | Inspector lists products | only their own"""
        self.assertEqual(self.names(self.inspector), {'By Inspector 1'})

    def test_m2_tc_203_hidden_product_detail_is_404(self):
        """Visibility | Supervisor and Inspector open another user's product by id | 404"""
        self.login_as(self.supervisor)
        self.assertEqual(self.client.get(reverse('product-detail', args=[self.p_sup2.pk])).status_code, 404)
        self.login_as(self.inspector)
        self.assertEqual(self.client.get(reverse('product-detail', args=[self.p_insp2.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse('product-detail', args=[self.p_insp.pk])).status_code, 200)

    def test_m2_tc_204_cannot_edit_hidden_product(self):
        """Visibility | Inspector edits another inspector's product | 404 and the name is unchanged"""
        self.login_as(self.inspector)
        r = self.client.patch(reverse('product-detail', args=[self.p_insp2.pk]), {'name': 'Hacked'})
        self.assertEqual(r.status_code, 404)
        self.assertEqual(Product.objects.get(pk=self.p_insp2.pk).name, 'By Inspector 2')
