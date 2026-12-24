from django.urls import path

from . import views

urlpatterns = [
    path("matches/<str:match_id>/ask", views.AskView.as_view()),
    path("matches/<str:match_id>/summaries", views.SummaryView.as_view()),
]
