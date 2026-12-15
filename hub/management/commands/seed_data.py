import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from hub.fixtures_data import TOPICS, fixture_payload
from hub.models import Bookmark, Item, Organisation, Profile, Provider, RawSnapshot, SourceState, Team, Topic
from hub.processing import process_snapshot


class Command(BaseCommand):
    help = "Create or reset the fictional local demo accounts and seed a small feed."

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.getenv("DEVPULSE_DEMO_PASSWORD")
        if not settings.DEMO or not password or len(password) < 12:
            raise CommandError("Enable local demo mode and set a demo password of at least 12 characters.")
        topics = {slug: Topic.objects.get_or_create(slug=slug)[0] for slug in TOPICS}
        atlas, _ = Organisation.objects.get_or_create(name="Atlas Labs")
        beacon, _ = Organisation.objects.get_or_create(name="Beacon Works")
        platform, _ = Team.objects.get_or_create(organisation=atlas, name="Platform")
        web, _ = Team.objects.get_or_create(organisation=atlas, name="Web")
        studio, _ = Team.objects.get_or_create(organisation=beacon, name="Studio")
        platform.topics.set([topics["python"], topics["django"]])
        web.topics.set([topics["django"]])
        studio.topics.set([topics["javascript"]])
        accounts = [
            ("demo-admin", Profile.Role.ADMIN, None),
            ("demo-manager", Profile.Role.MANAGER, platform),
            ("demo-mira", Profile.Role.MEMBER, platform),
            ("demo-sam", Profile.Role.MEMBER, platform),
            ("demo-lee", Profile.Role.MEMBER, studio),
        ]
        users = {}
        for name, role, team in accounts:
            user, _ = get_user_model().objects.get_or_create(username=name)
            user.set_password(password)
            user.save()
            Profile.objects.update_or_create(user=user, defaults={"role": role, "team": team})
            users[name] = user
        now = timezone.now()
        for topic in topics.values():
            for provider in Provider.values:
                snapshot, _ = RawSnapshot.objects.get_or_create(
                    provider=provider, topic=topic, fixture=True, endpoint="https://example.invalid/seed",
                    defaults={"payload": fixture_payload(provider, topic.slug, now), "fetched_at": now},
                )
                process_snapshot(snapshot.pk)
                SourceState.objects.get_or_create(
                    provider=provider, topic=topic, defaults={"attempted_at": now, "succeeded_at": now},
                )
        for username, provider in [("demo-mira", Provider.STACK), ("demo-sam", Provider.DEV)]:
            item = Item.objects.get(provider=provider, external_id="401")
            Bookmark.objects.get_or_create(user=users[username], item=item)
        self.stdout.write("Seeded Atlas Labs and Beacon Works.")
