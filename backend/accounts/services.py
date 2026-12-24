import logging

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User

logger = logging.getLogger(__name__)


def auth_payload(user):
    from .serializers import UserSerializer

    refresh = RefreshToken.for_user(user)
    return {
        "token": str(refresh.access_token),
        "refresh": str(refresh),
        "user": UserSerializer(user).data,
    }


def send_reset_email(email):
    user = User.objects.filter(email=email.lower(), is_active=True).first()
    if not user:
        return
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    link = f"{settings.FRONTEND_URL}/reset-password?uid={uid}&token={default_token_generator.make_token(user)}"
    try:
        send_mail("Reset your Krikbuzz Live password", f"Reset your password: {link}",
                  settings.DEFAULT_FROM_EMAIL, [user.email])
    except Exception:  # never reveal delivery problems to the caller
        logger.exception("Password reset email failed")


def reset_password(uid, token):
    """Return the user for a valid reset link, else None."""
    try:
        user = User.objects.get(pk=urlsafe_base64_decode(uid).decode())
    except (ValueError, TypeError, OverflowError, User.DoesNotExist, UnicodeDecodeError):
        return None
    return user if default_token_generator.check_token(user, token) else None


def revoke_all_tokens(user):
    for outstanding in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=outstanding)
