import asyncio

from django.core.management.base import BaseCommand

from matches.simulator import run_forever


class Command(BaseCommand):
    help = "Run the demo simulator in its own process (set AUTOSTART_SIMULATOR=false on web)."

    def handle(self, *args, **options):
        try:
            asyncio.run(run_forever())
        except KeyboardInterrupt:
            pass
