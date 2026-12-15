from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.models import Count
from django.http import Http404
from django.utils import timezone

from hub.permissions import profile_for, selected_team, visible_items

SQL = """
SELECT item.provider, COUNT(DISTINCT item.id)
FROM hub_team AS team
JOIN hub_team_topics AS subscription ON subscription.team_id = team.id
JOIN hub_item_topics AS tagged ON tagged.topic_id = subscription.topic_id
JOIN hub_item AS item ON item.id = tagged.item_id
WHERE team.id = %s
  AND item.published_at >= %s AND item.published_at <= %s
  AND (%s OR NOT item.fixture)
GROUP BY item.provider
ORDER BY item.provider
"""


class Command(BaseCommand):
    help = "Compare parameterized SQL and ORM seven-day totals for an authorized team."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("team_id", type=int)

    def handle(self, *args, **options):
        user = get_user_model().objects.filter(username=options["username"], is_active=True).first()
        if not user:
            raise CommandError("Active user required.")
        try:
            team = selected_team(profile_for(user), options["team_id"])
        except (Http404, PermissionDenied):
            raise CommandError("Team unavailable.") from None
        end = timezone.now()
        start = end - timedelta(days=7)
        with connection.cursor() as cursor:
            cursor.execute(SQL, [team.pk, start, end, settings.DEMO])
            sql_counts = dict(cursor.fetchall())
        orm_counts = dict(visible_items(team).filter(published_at__range=(start, end))
                          .values("provider").annotate(total=Count("id", distinct=True))
                          .values_list("provider", "total"))
        if sql_counts != orm_counts:
            raise CommandError("SQL and ORM totals disagree.")
        self.stdout.write(f"SQL and ORM agree: {sql_counts}")
