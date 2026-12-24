from django.db import connection
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole
from config.redis import client

from . import presence
from .broadcast import publish_sync
from .engine import bowl_next_ball, ensure_demo_match
from .models import Ball, Match
from .serializers import (BallSerializer, MatchSerializer, SimulateSerializer,
                          SimulatorControlSerializer)
from .services import scoreboard


class PublicView(APIView):
    authentication_classes = []
    permission_classes = []


class HealthView(PublicView):
    def get(self, request):
        return Response({"status": "ok"})


class MatchListView(PublicView):
    def get(self, request):
        if not Match.objects.exists():
            ensure_demo_match()
        return Response(MatchSerializer(Match.objects.order_by("id"), many=True).data)


class BallListView(PublicView):
    def get(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id)
        since = request.query_params.get("since", "0")
        if not since.isdecimal() or len(since) > 17:
            return Response({"detail": "since must be a non-negative integer."}, status=400)
        balls = Ball.objects.filter(match=match, seq__gt=int(since)).order_by("seq")
        return Response({"balls": BallSerializer(balls, many=True).data})


class ScoreboardView(PublicView):
    def get(self, request, match_id):
        return Response(scoreboard(get_object_or_404(Match, pk=match_id)))


class SimulateView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, match_id):
        get_object_or_404(Match, pk=match_id)
        serializer = SimulateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = []
        for _ in range(serializer.validated_data["balls"]):
            events = bowl_next_ball(match_id)
            publish_sync(match_id, events)
            ids.append(events[0]["ball_id"])
        balls = Ball.objects.filter(id__in=ids).order_by("seq")
        return Response({"balls": BallSerializer(balls, many=True).data}, status=201)


class SimulatorControlView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id)
        serializer = SimulatorControlSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        match.simulator_enabled = serializer.validated_data["action"] == "start"
        match.save(update_fields=["simulator_enabled", "updated_at"])
        return Response({"running": match.simulator_enabled})


class AdminOverviewView(APIView):
    """Statistics, users, moderation activity and system health in one call."""

    permission_classes = [IsAdminRole]

    def get(self, request):
        from accounts.models import User
        from accounts.serializers import UserSerializer
        from ai_engine.groq_client import usage
        from ai_engine.models import AICommentary
        from chat.models import ChatMessage, ModerationLog
        from chat.serializers import ModerationLogSerializer
        from predictions.models import Prediction

        match = ensure_demo_match()
        health = {"mysql": False, "redis": False}
        try:
            connection.ensure_connection()
            health["mysql"] = True
            health["redis"] = bool(client().ping())
        except Exception:
            pass
        health["groq_configured"] = usage()["configured"]
        health["ball_age_seconds"] = None
        if match.last_ball_at:
            from django.utils import timezone

            health["ball_age_seconds"] = round((timezone.now() - match.last_ball_at).total_seconds(), 1)
        return Response({
            "stats": {
                "users": User.objects.count(), "balls": Ball.objects.count(),
                "predictions": Prediction.objects.count(), "chat_messages": ChatMessage.objects.count(),
                "rejected_messages": ModerationLog.objects.count(),
                "ai_commentary": AICommentary.objects.filter(status="ai").count(),
                "fallback_commentary": AICommentary.objects.filter(status="fallback").count(),
            },
            "active": presence.counts(match.id),
            "match": {**MatchSerializer(match).data, "simulator_running": match.simulator_enabled},
            "users": UserSerializer(User.objects.order_by("-id")[:100], many=True).data,
            "moderation": ModerationLogSerializer(
                ModerationLog.objects.select_related("user").order_by("-id")[:50], many=True).data,
            "health": health,
            "ai_usage": usage(),
        })
