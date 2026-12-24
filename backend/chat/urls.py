from django.urls import path

from .views import ChatView

urlpatterns = [path("matches/<str:match_id>/chat", ChatView.as_view())]
