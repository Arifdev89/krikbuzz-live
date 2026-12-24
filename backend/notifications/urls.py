from django.urls import path

from .views import NotificationListView

urlpatterns = [path("matches/<str:match_id>/notifications", NotificationListView.as_view())]
