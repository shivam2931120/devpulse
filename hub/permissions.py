from django.shortcuts import get_object_or_404
from django.conf import settings
from django.core.exceptions import PermissionDenied

from .models import Item, Profile, Team


def profile_for(user):
    if not user.is_authenticated:
        raise PermissionDenied
    return get_object_or_404(Profile.objects.select_related("team__organisation"), user=user)


def selected_team(profile, team_id):
    if profile.role == Profile.Role.ADMIN:
        teams = Team.objects.select_related("organisation")
        return get_object_or_404(teams, pk=team_id) if team_id else teams.order_by("pk").first()
    if team_id and team_id != profile.team_id:
        raise PermissionDenied
    return profile.team


def visible_items(team):
    if team is None:
        return Item.objects.none()
    items = Item.objects.filter(topics__in=team.topics.all())
    if not settings.DEMO:
        items = items.filter(fixture=False)
    return items.distinct()
