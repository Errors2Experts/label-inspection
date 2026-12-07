from django.urls import reverse

from .base import PASSWORD, AccountsTestCase, User


class LoginTests(AccountsTestCase):
    def test_m1_tc_001_login_with_username(self):
        r = self.client.post(reverse('auth-login'), {'identifier': 'insp1', 'password': PASSWORD})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data['user']['role'], 'inspector')
        self.assertIn('sessionid', r.cookies)

    def test_m1_tc_002_login_with_email_case_insensitive(self):
        r = self.client.post(reverse('auth-login'), {'identifier': 'INSP1@lip.test', 'password': PASSWORD})
        self.assertEqual(r.status_code, 200)

    def test_m1_tc_003_wrong_password_denied(self):
        r = self.client.post(reverse('auth-login'), {'identifier': 'insp1', 'password': 'nope'})
        self.assertEqual(r.status_code, 401)

    def test_m1_tc_004_error_does_not_leak_account_existence(self):
        bad_pw = self.client.post(reverse('auth-login'), {'identifier': 'insp1', 'password': 'nope'})
        no_user = self.client.post(reverse('auth-login'), {'identifier': 'ghost', 'password': 'nope'})
        self.assertEqual(bad_pw.data, no_user.data)
        self.assertEqual(bad_pw.status_code, no_user.status_code)

    def test_m1_tc_005_inactive_user_denied(self):
        User.objects.filter(pk=self.inspector.pk).update(is_active=False)
        r = self.client.post(reverse('auth-login'), {'identifier': 'insp1', 'password': PASSWORD})
        self.assertEqual(r.status_code, 401)

    def test_m1_tc_006_missing_fields_rejected(self):
        r = self.client.post(reverse('auth-login'), {'identifier': 'insp1'})
        self.assertEqual(r.status_code, 400)

    def test_m1_tc_007_logout_ends_session(self):
        self.client.post(reverse('auth-login'), {'identifier': 'insp1', 'password': PASSWORD})
        self.assertEqual(self.client.get(reverse('profile')).status_code, 200)
        self.assertEqual(self.client.post(reverse('auth-logout')).status_code, 200)
        self.assertIn(self.client.get(reverse('profile')).status_code, (401, 403))

    def test_m1_tc_008_protected_endpoint_requires_login(self):
        self.assertIn(self.client.get(reverse('user-list')).status_code, (401, 403))

    def test_m1_tc_009_csrf_enforced_on_login(self):
        from rest_framework.test import APIClient

        strict = APIClient(enforce_csrf_checks=True)
        r = strict.post(reverse('auth-login'), {'identifier': 'insp1', 'password': PASSWORD})
        self.assertEqual(r.status_code, 403)


class ThrottleTests(AccountsTestCase):
    def test_m1_tc_010_login_rate_limited(self):
        url = reverse('auth-login')
        codes = [self.client.post(url, {'identifier': 'insp1', 'password': 'bad'}).status_code for _ in range(11)]
        self.assertEqual(codes[:10], [401] * 10)
        self.assertEqual(codes[10], 429)


class AdminSetPasswordTests(AccountsTestCase):
    """Forgot password: no e-mailed link any more; an Admin sets a new password for the person."""

    NEW_PW = 'Brand#New9Password'

    def url(self, user=None):
        return reverse('user-set-password', args=[(user or self.inspector).pk])

    def test_m1_tc_020_admin_sets_password_and_user_can_log_in(self):
        """Admin set password | Admin posts a valid new password for an inspector | 200, inspector logs in with it"""
        self.login_as(self.admin)
        r = self.client.post(self.url(), {'new_password': self.NEW_PW})
        self.assertEqual(r.status_code, 200)
        self.client.logout()
        ok = self.client.post(reverse('auth-login'), {'identifier': 'insp1', 'password': self.NEW_PW})
        self.assertEqual(ok.status_code, 200)
        old = self.client.post(reverse('auth-login'), {'identifier': 'insp1', 'password': PASSWORD})
        self.assertEqual(old.status_code, 401)

    def test_m1_tc_021_weak_password_rejected(self):
        """Admin set password | all-numeric password | 400 and the old password still works"""
        self.login_as(self.admin)
        r = self.client.post(self.url(), {'new_password': '12345678'})
        self.assertEqual(r.status_code, 400)
        self.assertTrue(User.objects.get(pk=self.inspector.pk).check_password(PASSWORD))

    def test_m1_tc_022_only_admin_can_set_passwords(self):
        """Admin set password | Supervisor and Inspector try it | 403"""
        for user in (self.supervisor, self.inspector):
            self.login_as(user)
            self.assertEqual(self.client.post(self.url(), {'new_password': self.NEW_PW}).status_code, 403, user.role)

    def test_m1_tc_023_anonymous_cannot_set_passwords(self):
        """Admin set password | not signed in | 401/403"""
        self.assertIn(self.client.post(self.url(), {'new_password': self.NEW_PW}).status_code, (401, 403))

    def test_m1_tc_024_email_reset_endpoints_are_gone(self):
        """Forgot password | the old e-mail reset URLs | 404"""
        self.assertEqual(self.client.post('/api/auth/password-reset/', {'email': 'insp1@lip.test'}).status_code, 404)
        self.assertEqual(self.client.get('/forgot-password/').status_code, 404)
        self.assertEqual(self.client.get('/reset-password/').status_code, 404)
