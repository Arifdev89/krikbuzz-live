import math

from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from matches.models import Match

from .models import ChatMessage
from .serializers import ChatInputSerializer, ChatMessageSerializer
from .services import retry_after, submit_message


class ChatView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id)
        recent = ChatMessage.objects.filter(match=match).select_related("user").order_by("-id")
        before = request.query_params.get("before", "")
        if before.isdecimal():
            recent = recent.filter(id__lt=int(before))
        return Response({"messages": ChatMessageSerializer(list(recent[:50])[::-1], many=True).data})

    def post(self, request, match_id):
        match = get_object_or_404(Match, pk=match_id)
        serializer = ChatInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        wait = retry_after(request.user.id)
        if wait:
            seconds = math.ceil(wait / 1000)
            return Response({"detail": f"Slow down: try again in {seconds}s."}, status=429,
                            headers={"Retry-After": str(seconds)})
        message, category = submit_message(request.user, match, serializer.validated_data["text"])
        if category:
            return Response({"detail": "Message rejected by moderation.", "category": category},
                            status=422)
        return Response(ChatMessageSerializer(message).data, status=201)
