from django.urls import include, path

urlpatterns = [
    path("api/", include("matches.urls")),
    path("api/", include("accounts.urls")),
    path("api/", include("predictions.urls")),
    path("api/", include("chat.urls")),
    path("api/", include("ai_engine.urls")),
    path("api/", include("notifications.urls")),
]
handler404 = "config.errors.not_found"
handler500 = "config.errors.server_error"
