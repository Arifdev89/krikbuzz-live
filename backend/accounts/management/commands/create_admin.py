import os

from django.core.management.base import BaseCommand, CommandError

from accounts.models import User


class Command(BaseCommand):
    help = "Create or promote an admin from ADMIN_EMAIL / ADMIN_PASSWORD (the only way to get the role)."

    def add_arguments(self, parser):
        parser.add_argument("--if-configured", action="store_true",
                            help="Exit quietly when the variables are not set (for start scripts).")

    def handle(self, *args, **options):
        email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD", "")
        if not email or len(password) < 8:
            if options["if_configured"]:
                return
            raise CommandError("Set ADMIN_EMAIL and ADMIN_PASSWORD (8+ characters).")
        user = User.objects.filter(email=email).first()
        if user is None:
            User.objects.create_user(email, password, "Admin", role=User.ADMIN)
        elif user.role != User.ADMIN:
            # Do not silently take over an account somebody else registered.
            raise CommandError("That email belongs to a fan account; choose another ADMIN_EMAIL.")
        self.stdout.write(f"Admin ready: {email}")
