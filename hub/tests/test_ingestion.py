import json
from datetime import timedelta
from io import StringIO
from unittest.mock import MagicMock, patch

import requests
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.utils import timezone

from hub.collectors import PAGE_LIMIT, FetchError, fetch
from hub.fixtures_data import fixture_payload
from hub.management.commands.sync_data import update_state
from hub.models import Item, RawSnapshot, SourceState
from hub.processing import normalize


class CollectorTests(SimpleTestCase):
    @patch("hub.collectors.requests.get")
    def test_three_http_contracts(self, get):
        response = MagicMock(status_code=200, headers={})
        get.return_value.__enter__.return_value = response
        for key, host, parameter in [
            ("github", "https://api.github.com/repos/python/cpython/issues", "per_page"),
            ("stack", "https://api.stackexchange.com/2.3/questions", "pagesize"),
            ("dev", "https://dev.to/api/articles", "per_page"),
        ]:
            response.iter_content.return_value = [json.dumps(fixture_payload(key, "python")).encode()]
            endpoint, payload, _, _ = fetch(key, "python")
            self.assertEqual(endpoint, host)
            self.assertTrue(payload)
            self.assertEqual(get.call_args.kwargs["params"][parameter], PAGE_LIMIT)
            self.assertEqual(get.call_args.kwargs["timeout"], (4, 10))
            self.assertFalse(get.call_args.kwargs["allow_redirects"])

    @patch("hub.collectors.requests.get")
    def test_http_timeout_and_throttle(self, get):
        get.side_effect = requests.Timeout
        with self.assertRaisesMessage(FetchError, "timeout"):
            fetch("github", "python")
        get.side_effect = None
        get.return_value.__enter__.return_value = MagicMock(status_code=429, headers={"Retry-After": "120"})
        with self.assertRaises(FetchError) as error:
            fetch("dev", "python")
        self.assertGreaterEqual(error.exception.retry_at, timezone.now() + timedelta(seconds=119))

    def test_normalization_strips_html_and_excludes_pull_requests(self):
        row = fixture_payload("github", "python")[0]
        row["title"] = "&lt;img src=x onerror=x&gt; Python &amp; Django"
        self.assertEqual(normalize("github", row)[1]["title"], "Python & Django")
        self.assertIsNone(normalize("github", {**row, "pull_request": {}}))
        for unsafe in ["javascript:alert(1)", "https://github.com@evil.example/path", "http://github.com/foo"]:
            with self.assertRaisesMessage(ValueError, "unsafe URL"):
                normalize("github", {**row, "html_url": unsafe})


@override_settings(DEMO=True)
class SyncTests(TransactionTestCase):
    def setUp(self):
        with patch.dict("os.environ", {"DEVPULSE_DEMO_PASSWORD": "fixture-test-only"}):
            call_command("seed_data", stdout=StringIO())

    def test_repeat_sync_replay_and_raw_payload(self):
        call_command("sync_data", "--offline", stdout=StringIO())
        count = Item.objects.count()
        snapshot = RawSnapshot.objects.latest("pk")
        original = snapshot.payload
        call_command("sync_data", "--offline", stdout=StringIO())
        call_command("sync_data", "--replay", str(snapshot.pk), stdout=StringIO())
        snapshot.refresh_from_db()
        self.assertEqual(snapshot.payload, original)
        self.assertEqual(Item.objects.count(), count)
        self.assertEqual(count, 8)
        self.assertNotEqual(Item.objects.get(provider=snapshot.provider,
                                             external_id=str(original[0]["id"])).source_id, snapshot.pk)

    def test_overlapping_attempts_keep_latest_status(self):
        snapshot = RawSnapshot.objects.get(provider="dev", topic__slug="python")
        older = timezone.now()
        newer = older + timedelta(seconds=1)
        deadline = newer + timedelta(minutes=5)
        update_state(snapshot.topic, "dev", newer, "timeout", retry_at=deadline)
        update_state(snapshot.topic, "dev", older, "", snapshot, older)
        state = SourceState.objects.get(provider="dev", topic=snapshot.topic)
        self.assertEqual(state.attempted_at, newer)
        self.assertEqual(state.error, "timeout")
        self.assertEqual(state.succeeded_at, older)
        self.assertEqual(state.retry_at, deadline)

    @patch("hub.management.commands.sync_data.fetch")
    def test_partial_failure_keeps_data_and_stale_filter(self, fetch_mock):
        def responses(provider, topic):
            if provider == "github" and topic == "python":
                raise FetchError("timeout")
            return "https://example.invalid/test", fixture_payload(provider, topic), False, False

        fetch_mock.side_effect = responses
        previous = timezone.now() - timedelta(hours=9)
        SourceState.objects.filter(topic__slug="python").update(succeeded_at=previous)
        with self.assertRaisesMessage(CommandError, "1 source attempts"):
            call_command("sync_data", stdout=StringIO())
        self.assertEqual(fetch_mock.call_count, 9)
        self.assertEqual(Item.objects.count(), 8)
        states = SourceState.objects.filter(topic__slug="python")
        self.assertEqual(states.get(provider="github").succeeded_at, previous)
        self.assertEqual(states.filter(succeeded_at__gt=previous).count(), 2)
        self.client.force_login(get_user_model().objects.get(username="demo-mira"))
        response = self.client.get("/?mode=stale")
        self.assertEqual(len(response.context["freshness"]), 1)

    @patch("hub.management.commands.sync_data.fetch")
    def test_malformed_record_visible_as_coverage_loss(self, fetch_mock):
        def responses(provider, topic):
            payload = fixture_payload(provider, topic)
            if provider == "dev" and topic == "python":
                payload += [{"id": 903, "url": "javascript:alert(1)"}]
            return "https://example.invalid/test", payload, False, False

        fetch_mock.side_effect = responses
        call_command("sync_data", stdout=StringIO())
        source = SourceState.objects.get(provider="dev", topic__slug="python")
        self.assertEqual(source.rejected, 1)
        self.assertFalse(Item.objects.filter(external_id="903").exists())
        snapshot = RawSnapshot.objects.filter(provider="dev", topic__slug="python").latest("pk")
        self.assertEqual(len(snapshot.payload), 2)
        self.client.force_login(get_user_model().objects.get(username="demo-mira"))
        self.assertContains(self.client.get("/"), "1 invalid records omitted")

    @patch("hub.collectors.requests.get")
    def test_cap_excludes_record_beyond_first_page(self, get):
        dataset = [{**fixture_payload("dev", "python")[0], "id": index + 1000} for index in range(PAGE_LIMIT + 1)]
        response = MagicMock(status_code=200, headers={})
        get.return_value.__enter__.return_value = response
        response.iter_content.return_value = [json.dumps(dataset[:PAGE_LIMIT]).encode()]
        _, rows, capped, _ = fetch("dev", "python")
        self.assertTrue(capped)
        self.assertEqual(len(rows), 30)
        self.assertNotIn(dataset[-1], rows)
        self.assertEqual(get.call_count, 1)


    @patch("hub.management.commands.sync_data.fetch")
    def test_provider_backoff_persists_across_live_runs(self, fetch_mock):
        deadline = timezone.now() + timedelta(minutes=3)

        def responses(provider, topic):
            return ("https://example.invalid/test", fixture_payload(provider, topic), False,
                    deadline if provider == "stack" else None)

        fetch_mock.side_effect = responses
        with self.assertRaisesMessage(CommandError, "2 source attempts"):
            call_command("sync_data", stdout=StringIO())
        self.assertEqual(fetch_mock.call_count, 7)
        fetch_mock.reset_mock()
        with self.assertRaisesMessage(CommandError, "3 source attempts"):
            call_command("sync_data", stdout=StringIO())
        self.assertEqual(fetch_mock.call_count, 6)
        self.assertTrue(all(call.args[0] != "stack" for call in fetch_mock.call_args_list))
