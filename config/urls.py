from django.conf import settings
from hub.admin import site
from django.contrib.auth.views import LoginView
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", site.urls),
    path("", include("hub.urls")),
]
if settings.DEMO:
    urlpatterns.append(path("demo/login/", LoginView.as_view(template_name="hub/login.html"), name="demo-login"))
if settings.GOOGLE_ENABLED:
    urlpatterns.append(path("accounts/", include("allauth.socialaccount.providers.google.urls")))
    urlpatterns.append(path("accounts/cancelled/", RedirectView.as_view(pattern_name="login"),
                            name="socialaccount_login_cancelled"))
