from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from . import services
from .models import User
from .serializers import (ForgotPasswordSerializer, LoginSerializer, ResetPasswordSerializer,
                          SignupSerializer, UserSerializer)


class PublicAuthView(APIView):
    authentication_classes = []
    permission_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def validated(self, serializer_class, request):
        serializer = serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data


class SignupView(PublicAuthView):
    def post(self, request):
        data = self.validated(SignupSerializer, request)
        try:
            user = User.objects.create_user(data["email"], data["password"], data["name"])
        except IntegrityError:  # two signups raced past validation
            return Response({"email": ["An account with this email already exists."]}, status=400)
        return Response(services.auth_payload(user), status=201)


class LoginView(PublicAuthView):
    def post(self, request):
        data = self.validated(LoginSerializer, request)
        user = authenticate(request, username=data["email"].lower(), password=data["password"])
        if not user:
            return Response({"detail": "Invalid email or password."}, status=401)
        return Response(services.auth_payload(user))


class ForgotPasswordView(PublicAuthView):
    def post(self, request):
        services.send_reset_email(self.validated(ForgotPasswordSerializer, request)["email"])
        return Response({"detail": "If that account exists, a reset link has been sent."})


class ResetPasswordView(PublicAuthView):
    def post(self, request):
        data = self.validated(ResetPasswordSerializer, request)
        user = services.reset_password(data["uid"], data["token"])
        if not user:
            return Response({"detail": "This reset link is invalid or has expired."}, status=400)
        try:
            validate_password(data["password"], user)
        except ValidationError as error:
            return Response({"password": error.messages}, status=400)
        user.set_password(data["password"])
        user.save(update_fields=["password", "updated_at"])
        services.revoke_all_tokens(user)
        return Response({"detail": "Password updated."})


class LogoutView(APIView):
    def post(self, request):
        try:
            token = RefreshToken(request.data.get("refresh", ""))
            if str(token["user_id"]) != str(request.user.id):
                return Response({"detail": "Token does not belong to you."}, status=403)
            token.blacklist()
        except TokenError:
            return Response({"detail": "Invalid refresh token."}, status=400)
        return Response(status=204)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)
