"""Shared helpers: tests run against real MySQL and a dedicated Redis database."""
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient

from accounts.models import User
from config.redis import client
from matches.engine import bowl_next_ball, ensure_demo_match


class Helpers:
    client_class = APIClient

    def setUp(self):
        client().flushdb()
        self.match = ensure_demo_match()

    def make_user(self, email="fan@example.com", role="fan", name="Cricket Fan"):
        return User.objects.create_user(email, "SecurePassword123", name, role=role)

    def login_as(self, user):
        self.client.force_authenticate(user)

    def bowl(self, outcome=(1, 0, "", "")):
        """Force one delivery: (runs_batsman, extras, extra_type, wicket_type)."""
        return bowl_next_ball(outcome=outcome)

    def bowl_over(self, runs):
        """Six legal balls whose total is exactly `runs`."""
        for i in range(6):
            share = runs // 6 + (1 if i < runs % 6 else 0)
            self.bowl((share, 0, "", ""))


class ApiTestCase(Helpers, TestCase):
    pass


class RealtimeTestCase(Helpers, TransactionTestCase):
    pass
