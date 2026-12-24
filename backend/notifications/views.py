from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import NotificationSerializer


class NotificationListView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, match_id):
        recent = Notification.objects.filter(match_id=match_id).select_related("ball").order_by("-id")[:20]
        return Response({"notifications": NotificationSerializer(recent, many=True).data})
