from django.urls import path

from . import views

urlpatterns = [
    path("health", views.HealthView.as_view()),
    path("matches", views.MatchListView.as_view()),
    path("matches/<str:match_id>/balls", views.BallListView.as_view()),
    path("matches/<str:match_id>/scoreboard", views.ScoreboardView.as_view()),
    path("matches/<str:match_id>/simulate", views.SimulateView.as_view()),
    path("matches/<str:match_id>/simulator", views.SimulatorControlView.as_view()),
    path("admin/overview", views.AdminOverviewView.as_view()),
]
