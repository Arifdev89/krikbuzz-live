from django.core.management.base import BaseCommand

from matches.engine import ensure_demo_match


class Command(BaseCommand):
    help = "Create the demo match if it does not exist."

    def handle(self, *args, **options):
        ensure_demo_match()
        self.stdout.write("Demo match ready.")
