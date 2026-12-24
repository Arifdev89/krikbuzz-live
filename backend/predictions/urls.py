from django.urls import path

from . import views

urlpatterns = [
    path("matches/<str:match_id>/predictions", views.PredictionView.as_view()),
    path("matches/<str:match_id>/leaderboard", views.LeaderboardView.as_view()),
]
