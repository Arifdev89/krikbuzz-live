"""ASGI entry point: HTTP + WebSocket, plus the simulator via the lifespan protocol."""
import asyncio
import contextlib
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django_app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from django.conf import settings  # noqa: E402

from matches.routing import websocket_urlpatterns  # noqa: E402
from matches.simulator import run_forever  # noqa: E402
from matches.ws_auth import JwtSubprotocolMiddleware, OriginGuard  # noqa: E402


async def lifespan(scope, receive, send):
    """Start the simulator with the server and stop it on shutdown."""
    task = None
    while True:
        message = await receive()
        if message["type"] == "lifespan.startup":
            if settings.AUTOSTART_SIMULATOR:
                task = asyncio.create_task(run_forever())
            await send({"type": "lifespan.startup.complete"})
        elif message["type"] == "lifespan.shutdown":
            if task:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
            await send({"type": "lifespan.shutdown.complete"})
            return


application = ProtocolTypeRouter(
    {
        "http": django_app,
        "websocket": OriginGuard(JwtSubprotocolMiddleware(URLRouter(websocket_urlpatterns))),
        "lifespan": lifespan,
    }
)
