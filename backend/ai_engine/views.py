from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from matches.models import Match

from .ask import answer_question
from .serializers import AskSerializer, MatchSummarySerializer


class AskView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ask"

    def post(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id)
        serializer = AskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(answer_question(match, serializer.validated_data["question"]))


class SummaryView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id)
        recent = match.summaries.filter(status="ready").order_by("-cycle", "-innings")[:4]
        return Response({"summaries": MatchSummarySerializer(recent, many=True).data})
