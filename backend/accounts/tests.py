from accounts.models import User
from config.testing import ApiTestCase, RealtimeTestCase

CREDS = {"email": "fan@example.com", "password": "SecurePassword123", "name": "Cricket Fan"}


class AuthTests(ApiTestCase):
    def post(self, path, data):
        return self.client.post(path, data, format="json")

    def test_signup_returns_token_and_fan_role_with_hashed_password(self):
        res = self.post("/api/auth/signup", CREDS)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data["user"]["role"], "fan")
        self.assertIn("token", res.data)
        self.assertNotIn(CREDS["password"], User.objects.get().password)

    def test_signup_cannot_assign_admin_role(self):
        res = self.post("/api/auth/signup", {**CREDS, "role": "admin", "is_superuser": True})
        self.assertEqual(res.status_code, 201)
        user = User.objects.get()
        self.assertEqual((user.role, user.is_superuser), ("fan", False))

    def test_duplicate_email_is_rejected_case_insensitively(self):
        self.post("/api/auth/signup", CREDS)
        res = self.post("/api/auth/signup", {**CREDS, "email": "FAN@example.com"})
        self.assertEqual(res.status_code, 400)

    def test_weak_password_rejected(self):
        self.assertEqual(self.post("/api/auth/signup", {**CREDS, "password": "123"}).status_code, 400)

    def test_login_and_bearer_token(self):
        self.make_user()
        res = self.post("/api/auth/login", CREDS)
        self.assertEqual(res.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['token']}")
        self.assertEqual(self.client.get("/api/auth/me").data["email"], CREDS["email"])

    def test_invalid_credentials(self):
        self.make_user()
        res = self.post("/api/auth/login", {**CREDS, "password": "nope-nope-nope"})
        self.assertEqual(res.status_code, 401)

    def test_logout_blacklists_refresh_token(self):
        self.make_user()
        login = self.post("/api/auth/login", CREDS).data
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login['token']}")
        self.assertEqual(self.post("/api/auth/logout", {"refresh": login["refresh"]}).status_code, 204)
        self.assertEqual(self.post("/api/auth/refresh", {"refresh": login["refresh"]}).status_code, 401)

    def test_password_reset_flow(self):
        from django.core import mail

        self.make_user()
        self.post("/api/auth/forgot-password", {"email": CREDS["email"]})
        query = mail.outbox[0].body.split("?")[1]
        data = dict(part.split("=") for part in query.split("&"))
        res = self.post("/api/auth/reset-password", {**data, "password": "BrandNewPass987"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(self.post("/api/auth/login", {**CREDS, "password": "BrandNewPass987"}).status_code, 200)


class RoleTests(RealtimeTestCase):
    # Transactional: /simulate publishes through the async layer.
    def test_admin_permission_and_fan_restriction(self):
        url = "/api/matches/demo/simulate"
        self.assertEqual(self.client.post(url).status_code, 401)
        self.login_as(self.make_user())
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/overview").status_code, 403)
        self.login_as(self.make_user("boss@example.com", role="admin"))
        self.assertEqual(self.client.post(url).status_code, 201)
        self.assertEqual(self.client.get("/api/admin/overview").status_code, 200)
