from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.db import transaction
from django.shortcuts import render

from .models import Profile


class ApprovedGoogleAdapter(DefaultSocialAccountAdapter):
    def is_open_for_signup(self, request, sociallogin):
        return False

    @transaction.atomic
    def pre_social_login(self, request, sociallogin):
        account = sociallogin.account
        email = next((entry.email.lower() for entry in sociallogin.email_addresses if entry.verified), "")
        profile = Profile.objects.select_for_update().filter(
            approved_email=email, user__is_active=True,
        ).first()
        trusted_address = email.endswith("@gmail.com") or bool(account.extra_data.get("hd"))
        if (
            account.provider != "google" or not account.uid or not profile
            or profile.google_subject and profile.google_subject != account.uid
            or not profile.google_subject and not trusted_address
            or sociallogin.is_existing and sociallogin.user.pk != profile.user_id
            or request.user.is_authenticated and request.user.pk != profile.user_id
            or Profile.objects.filter(google_subject=account.uid).exclude(pk=profile.pk).exists()
        ):
            raise ImmediateHttpResponse(render(request, "403.html", status=403))
        if not sociallogin.is_existing:
            sociallogin.user = profile.user
            sociallogin.save(request, connect=True)
        if not profile.google_subject:
            profile.google_subject = account.uid
            profile.save(update_fields=["google_subject"])
