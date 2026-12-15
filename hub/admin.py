from django.contrib import admin
from django.shortcuts import redirect

from .models import Organisation, Profile, Team


class PulseAdminSite(admin.AdminSite):
    site_header = "DevPulse administration"

    def has_permission(self, request):
        return request.user.is_active and Profile.objects.filter(
            user=request.user, role=Profile.Role.ADMIN,
        ).exists()

    def login(self, request, extra_context=None):
        return redirect("login")


site = PulseAdminSite()


class PlatformAdmin(admin.ModelAdmin):
    def has_view_permission(self, request, obj=None):
        return self.admin_site.has_permission(request)

    has_add_permission = has_view_permission
    has_change_permission = has_view_permission
    has_delete_permission = has_view_permission

    def has_module_permission(self, request):
        return self.admin_site.has_permission(request)


site.register([Organisation, Team, Profile], PlatformAdmin)

# The collector owns the topic catalog. Admins can subscribe teams to these topics.
