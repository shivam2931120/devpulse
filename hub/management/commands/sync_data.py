from time import monotonic
from uuid import uuid4

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DataError, connection, transaction
from django.db.models import Max
from django.utils import timezone

from hub.collectors import FetchError, fetch
from hub.fixtures_data import TOPICS, fixture_payload
from hub.models import Provider, RawSnapshot, SourceState, Topic
from hub.processing import process_snapshot, records_from

SYNC_LOCK = 518640


@transaction.atomic
def update_state(topic, provider, attempted, error, snapshot=None, retry_at=None):
    state, _ = SourceState.objects.select_for_update().get_or_create(topic=topic, provider=provider)
    state.attempted_at = attempted
    state.error = error
    if retry_at:
        state.retry_at = retry_at
    if snapshot:
        state.succeeded_at = attempted
        state.rejected = snapshot.rejected
        state.capped = snapshot.capped
    state.save()


class Command(BaseCommand):
    help = "Collect configured sources or replay a previously stored raw snapshot."

    def add_arguments(self, parser):
        modes = parser.add_mutually_exclusive_group()
        modes.add_argument("--offline", action="store_true")
        modes.add_argument("--replay", type=int, metavar="SNAPSHOT_ID")
        modes.add_argument("--smoke", action="store_true", help="Fetch Python once per provider without writing.")

    def handle(self, *args, **options):
        offline = options["offline"]
        replay = options["replay"]
        if offline and not settings.DEMO:
            raise CommandError("Offline sync requires local demo mode.")
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(%s)", [SYNC_LOCK])
            if not cursor.fetchone()[0]:
                raise CommandError("Another sync or replay is active.")
        try:
            self.run_sync(offline, replay, options["smoke"])
        finally:
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [SYNC_LOCK])

    def run_sync(self, offline, replay, smoke):
        if replay is not None:
            snapshot = RawSnapshot.objects.filter(pk=replay).first()
            if not snapshot or snapshot.fixture and not settings.DEMO:
                raise CommandError("Snapshot unavailable.")
            accepted, rejected = process_snapshot(replay)
            self.stdout.write(f"replay snapshot={replay} accepted={accepted} rejected={rejected}")
            return

        run_id = uuid4().hex[:12]
        deadlines = dict(SourceState.objects.filter(retry_at__gt=timezone.now())
                         .values("provider").annotate(deadline=Max("retry_at"))
                         .values_list("provider", "deadline")) if not offline else {}
        failed = 0
        topics = [Topic(slug="python")] if smoke else Topic.objects.filter(
            team__isnull=False, slug__in=TOPICS,
        ).distinct().order_by("slug")
        for topic in topics:
            for provider in Provider.values:
                attempted = timezone.now()
                started = monotonic()
                error = ""
                snapshot = None
                retry_at = None
                accepted = rejected = 0
                try:
                    if provider in deadlines and attempted < deadlines[provider]:
                        raise FetchError("deferred after throttle")
                    if offline:
                        endpoint, payload, capped, retry_at = (
                            "https://example.invalid/offline", fixture_payload(provider, topic.slug), False, None,
                        )
                    else:
                        endpoint, payload, capped, retry_at = fetch(provider, topic.slug)
                    if smoke:
                        accepted = len(records_from(provider, payload))
                    else:
                        snapshot = RawSnapshot.objects.create(
                            provider=provider, topic=topic, fetched_at=attempted,
                            endpoint=endpoint, payload=payload, capped=capped, fixture=offline,
                        )
                        accepted, rejected = process_snapshot(snapshot.pk)
                        snapshot.refresh_from_db()
                        if "invalid response shape" in snapshot.reasons:
                            snapshot = None
                            raise FetchError("invalid response shape")
                except FetchError as failure:
                    error = str(failure)
                    retry_at = failure.retry_at or retry_at
                except (DataError, ValueError):
                    error = "invalid raw response"
                if error:
                    snapshot = None
                    failed += 1
                if retry_at:
                    deadlines[provider] = retry_at
                if not smoke:
                    update_state(topic, provider, attempted, error, snapshot, retry_at)
                status = error.replace(" ", "_") or ("partial" if rejected else "ok")
                self.stdout.write(
                    f"sync run={run_id} provider={provider} topic={topic.slug} status={status} "
                    f"accepted={accepted} rejected={rejected} duration_ms={round((monotonic() - started) * 1000)}"
                )
        if failed:
            raise CommandError(f"{failed} source attempts failed or were deferred.")
