"""WebSocket origin check and optional JWT authentication.

Browsers cannot set headers on a WebSocket, so the token travels in the
Sec-WebSocket-Protocol header as ["bearer", <jwt>] and stays out of URL logs.
"""
import re

from channels.db import database_sync_to_async
from django.conf import settings
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed, InvalidToken


class OriginGuard:
    """Browsers always send Origin; scripts and load tools may not."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        origin = dict(scope.get("headers", [])).get(b"origin", b"").decode()
        if origin and not (origin in settings.CORS_ALLOWED_ORIGINS
                           or any(re.match(p, origin) for p in settings.CORS_ALLOWED_ORIGIN_REGEXES)):
            await receive()
            await send({"type": "websocket.close", "code": 4403})
            return
        await self.app(scope, receive, send)


def _user_for(token):
    auth = JWTAuthentication()
    try:
        return auth.get_user(auth.get_validated_token(token))
    except (InvalidToken, AuthenticationFailed):
        return None


class JwtSubprotocolMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        protocols = scope.get("subprotocols", [])
        scope = dict(scope, user=None, auth_failed=False)
        if len(protocols) == 2 and protocols[0] == "bearer":
            scope["user"] = await database_sync_to_async(_user_for)(protocols[1])
            scope["auth_failed"] = scope["user"] is None
        await self.app(scope, receive, send)
