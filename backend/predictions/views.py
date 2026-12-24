from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from matches.models import Match

from .models import Prediction
from .serializers import PredictionInputSerializer, PredictionSerializer
from .services import PredictionError, leaderboard, open_overs, place_prediction


class PredictionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id)
        mine = (Prediction.objects.filter(match=match, user=request.user)
                .select_related("score").order_by("-id")[:30])
        return Response({"cycle": match.cycle,
                         "open": [{"cycle": c, "innings": i, "over": o} for c, i, o in open_overs(match)],
                         "predictions": PredictionSerializer(mine, many=True).data})

    def post(self, request, match_id):
        get_object_or_404(Match, pk=match_id)
        serializer = PredictionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            prediction = place_prediction(request.user, match_id, **serializer.validated_data)
        except PredictionError as error:
            return Response({"detail": str(error)}, status=error.status)
        return Response(PredictionSerializer(prediction).data, status=201)


class LeaderboardView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id)
        return Response({"leaderboard": leaderboard(match)})
