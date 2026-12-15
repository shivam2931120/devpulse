from django.conf import settings
from hub.admin import site
from django.contrib.auth.views import LoginView
from django.urls import include, path

urlpatterns = [
    path("admin/", site.urls),
    path("", include("hub.urls")),
]
if settings.DEMO:
    urlpatterns.append(path("demo/login/", LoginView.as_view(template_name="hub/login.html"), name="demo-login"))
