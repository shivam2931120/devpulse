from django.urls import path
from django.views.generic import RedirectView

from . import views

urlpatterns = [
    path("favicon.ico", RedirectView.as_view(url="/static/hub/brand/devpulse-icon.png", permanent=False)),
    path("", views.dashboard, name="dashboard"),
    path("login/", views.login_page, name="login"),
    path("logout/", views.sign_out, name="logout"),
    path("health/", views.health, name="health"),
    path("internal/refresh/", views.refresh_data, name="refresh-data"),
    path("teams/<int:team_id>/", views.dashboard, name="team-dashboard"),
    path("teams/<int:team_id>/topics/", views.team_topics, name="team-topics"),
    path("teams/<int:team_id>/items/<int:item_id>/bookmark/", views.bookmark, name="bookmark"),
]
