from io import StringIO
from unittest.mock import patch

from allauth.core.exceptions import ImmediateHttpResponse
from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount, SocialLogin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.management import call_command
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse

from hub.adapter import ApprovedGoogleAdapter
from hub.models import Bookmark, Item, Organisation, Profile, Team, Topic

PASSWORD = "fixture-test-only"


@override_settings(DEMO=True)
class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        with patch.dict("os.environ", {"DEVPULSE_DEMO_PASSWORD": PASSWORD}):
            call_command("seed_data", stdout=StringIO())
        cls.platform = Team.objects.get(name="Platform")
        cls.web = Team.objects.get(name="Web")
        cls.studio = Team.objects.get(name="Studio")

    def sign_in(self, username):
        self.client.force_login(get_user_model().objects.get(username=username))

    def test_attribution_and_browser_login(self):
        login = self.client.post(reverse("demo-login"), {"username": "demo-mira", "password": PASSWORD})
        self.assertRedirects(login, "/")
        response = self.client.get("/")
        for provider in ("GitHub", "Stack Overflow", "DEV Community", "fixture-engineer", "CC BY-SA 4.0"):
            self.assertContains(response, provider)
        self.assertContains(response, "Atlas Labs")
        self.assertNotContains(response, "Beacon Works")

    def test_admin_two_organisations(self):
        self.sign_in("demo-admin")
        self.assertContains(self.client.get("/admin/hub/organisation/"), "Beacon Works")
        self.assertContains(self.client.get("/admin/hub/organisation/"), "Atlas Labs")
        for org, new_name in [("Beacon Works", "Beacon International"), ("Atlas Labs", "Atlas Research")]:
            organisation = Organisation.objects.get(name=org)
            result = self.client.post(f"/admin/hub/organisation/{organisation.pk}/change/",
                                      {"name": new_name, "_save": "Save"})
            self.assertEqual(result.status_code, 302)
            organisation.refresh_from_db()
            self.assertEqual(organisation.name, new_name)

    def test_manager_only_changes_owned_team(self):
        self.sign_in("demo-manager")
        topic = Topic.objects.get(slug="python")
        self.assertEqual(self.client.post(reverse("team-topics", args=[self.platform.pk]),
                                          {"topics": [topic.pk]}).status_code, 302)
        self.assertEqual(list(self.platform.topics.all()), [topic])
        self.assertEqual(self.client.post(reverse("team-topics", args=[self.web.pk]),
                                          {"topics": [topic.pk]}).status_code, 403)

    def test_member_direct_manager_and_admin_posts_denied(self):
        self.sign_in("demo-mira")
        self.assertEqual(self.client.post(reverse("team-topics", args=[self.platform.pk])).status_code, 403)
        target = self.client.post("/admin/hub/profile/add/", {"role": "admin"}, follow=True)
        self.assertEqual(target.status_code, 403)

    def test_cross_organisation_request_denied(self):
        self.sign_in("demo-lee")
        python = Item.objects.get(provider="github", external_id="401")
        self.assertEqual(self.client.get(reverse("team-dashboard", args=[self.platform.pk])).status_code, 403)
        own_url = reverse("bookmark", args=[self.studio.pk, python.pk])
        self.assertEqual(self.client.post(own_url, {"action": "save"}).status_code, 404)
        self.assertEqual(self.client.get("/?topic=python").status_code, 403)

    def test_private_bookmark_and_revocation(self):
        self.sign_in("demo-sam")
        mira_bookmark = Bookmark.objects.get(user__username="demo-mira")
        stack_item = mira_bookmark.item
        self.assertNotContains(self.client.get("/?mode=saved"), stack_item.url)
        path = reverse("bookmark", args=[self.platform.pk, stack_item.pk])
        self.client.post(path, {"action": "remove"})
        self.assertTrue(Bookmark.objects.filter(pk=mira_bookmark.pk).exists())
        self.sign_in("demo-mira")
        saved = self.client.get("/?mode=saved")
        self.assertContains(saved, stack_item.title)
        self.assertNotContains(saved, stack_item.url)
        self.platform.topics.remove(Topic.objects.get(slug="python"))
        self.assertNotContains(self.client.get("/?mode=saved"), stack_item.title)
        self.assertEqual(self.client.post(path, {"action": "remove"}).status_code, 404)

    def test_saved_tab_is_visible_and_private_for_admin_and_member(self):
        from urllib.parse import parse_qs, urlsplit

        self.sign_in("demo-admin")
        admin = self.client.get(reverse("team-dashboard", args=[self.platform.pk]))
        self.assertEqual(admin.context["tabs"][1]["saved_count"], 0)
        self.assertContains(admin, 'aria-label="Dashboard view"')
        self.assertContains(admin, 'aria-current="page"')

        self.sign_in("demo-mira")
        path = reverse("team-dashboard", args=[self.platform.pk])
        response = self.client.get(path, {"mode": "saved"})
        self.assertEqual(response.context["tabs"][1]["saved_count"], 1)
        self.assertTrue(response.context["tabs"][1]["current"])
        self.assertEqual(response.context["page"].paginator.count, 1)
        self.assertContains(response, '<input type="hidden" name="mode" value="saved">')
        self.assertNotContains(response, "Source freshness")
        self.assertNotContains(response, "Administration")

        response = self.client.get(path, {"mode": "saved", "provider": "stack", "q": "fixture"})
        saved_tab = response.context["tabs"][1]
        self.assertEqual(parse_qs(urlsplit(saved_tab["url"]).query),
                         {"mode": ["saved"], "provider": ["stack"], "q": ["fixture"]})
        self.assertEqual(response.context["page"].paginator.count, 1)

        self.sign_in("demo-sam")
        other_member = self.client.get(path, {"mode": "saved"})
        self.assertEqual(other_member.context["tabs"][1]["saved_count"], 1)
        self.assertNotContains(other_member, Bookmark.objects.get(user__username="demo-mira").item.title)

    def test_csrf_blocks_forged_write(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(get_user_model().objects.get(username="demo-mira"))
        item = Item.objects.get(provider="github", external_id="401")
        path = reverse("bookmark", args=[self.platform.pk, item.pk])
        self.assertEqual(client.post(path, {"action": "save"}).status_code, 403)

    def test_counts_filters_pagination_sql(self):
        self.sign_in("demo-mira")
        report = StringIO()
        call_command("team_summary", "demo-mira", self.platform.pk, stdout=report)
        self.assertIn("{'dev': 1, 'github': 2, 'stack': 2}", report.getvalue())
        response = self.client.get("/?provider=dev&topic=python")
        self.assertEqual(response.context["page"].paginator.count, 1)
        item = Item.objects.get(provider="github", external_id="401")
        for number in range(11):
            extra = Item.objects.create(
                provider="github", external_id=f"extra-{number}", title=f"Extra {number}",
                author=item.author, published_at=item.published_at, source=item.source,
                url=item.url, fixture=True,
            )
            extra.topics.add(Topic.objects.get(slug="python"))
        response = self.client.get("/?provider=github&page=2")
        self.assertEqual(len(response.context["page"].object_list), 3)
        self.assertContains(response, "Page 2 of 2")

    def test_filter_chips_remove_one_filter_and_keep_team(self):
        self.sign_in("demo-mira")
        path = reverse("team-dashboard", args=[self.platform.pk])
        response = self.client.get(path, {"topic": "python", "provider": "dev", "mode": "saved", "page": 3})
        chips = response.context["active_filters"]
        self.assertEqual(len(chips), 3)
        from urllib.parse import parse_qs, urlsplit
        for label, value, target in chips:
            query = parse_qs(urlsplit(target).query)
            removed = {"Topic": "topic", "Source": "provider", "View": "mode"}[label]
            self.assertNotIn(removed, query)
            self.assertNotIn("page", query)
            self.assertEqual(len(query), 2)
        self.assertContains(response, f'class="clear-filters" href="{path}"')
        self.assertNotContains(self.client.get(path), 'aria-label="Active filters"')

    def test_search_matches_title_author_and_keeps_team_and_saved_scope(self):
        item = Item.objects.get(provider="github", external_id="401")
        item.title = "Distinctive release notes"
        item.author = "UniqueMaintainer"
        item.save()
        self.sign_in("demo-mira")
        for query in (" RELEASE notes ", "uniquemaintainer"):
            response = self.client.get("/", {"q": query, "topic": "python", "provider": "github"})
            self.assertEqual([row.pk for row in response.context["page"]], [item.pk])
            self.assertEqual(len(response.context["active_filters"]), 3)
        self.assertEqual(self.client.get("/", {"q": "Distinctive", "mode": "saved"}).context["page"].paginator.count, 0)
        self.sign_in("demo-lee")
        self.assertEqual(self.client.get("/", {"q": "Distinctive"}).context["page"].paginator.count, 0)
        self.sign_in("demo-mira")
        response = self.client.get("/", {"q": '<script>alert("x")</script>'})
        self.assertNotContains(response, '<script>alert("x")</script>')
        self.assertEqual(response.context["page"].paginator.count, 0)

    def test_search_pagination_and_bookmark_return_keep_filters(self):
        from urllib.parse import urlencode, parse_qs, urlsplit
        self.sign_in("demo-mira")
        item = Item.objects.get(provider="github", external_id="401")
        for number in range(12):
            extra = Item.objects.create(provider="github", external_id=f"search-{number}",
                title=f"Searchable result {number}", author="search-author", published_at=item.published_at,
                source=item.source, url=item.url, fixture=True)
            extra.topics.add(Topic.objects.get(slug="python"))
        filters = {"q": "Searchable", "topic": "python", "provider": "github"}
        response = self.client.get("/", {**filters, "page": 2})
        self.assertEqual(len(response.context["page"]), 2)
        self.assertEqual(parse_qs(response.context["filters"]), {k: [v] for k, v in filters.items()})
        target = reverse("bookmark", args=[self.platform.pk, item.pk])
        response = self.client.post(target, {"action": "save", "filters": urlencode(filters)})
        self.assertEqual(parse_qs(urlsplit(response["Location"]).query), {k: [v] for k, v in filters.items()})

    def test_oauth_requires_active_approved_verified_identity_and_pins_subject(self):
        request = RequestFactory().get("/accounts/google/login/callback/")
        request.user = AnonymousUser()
        adapter = ApprovedGoogleAdapter(request)
        profile = Profile.objects.get(user__username="demo-mira")
        profile.approved_email = "assessor@example.invalid"
        profile.save()

        def attempt(email, verified=True, subject="test-subject"):
            candidate = SocialLogin(
                account=SocialAccount(provider="google", uid=subject, extra_data={"hd": "example.invalid"}),
                user=get_user_model()(email=email),
                email_addresses=[EmailAddress(email=email, verified=verified)],
            )
            adapter.pre_social_login(request, candidate)
            return candidate

        for email, verified in [("unknown@example.invalid", True), (profile.approved_email, False)]:
            with self.assertRaises(ImmediateHttpResponse):
                attempt(email, verified)
        self.assertEqual(attempt(profile.approved_email).user.pk, profile.user_id)
        profile.refresh_from_db()
        self.assertEqual(profile.google_subject, "test-subject")
        with self.assertRaises(ImmediateHttpResponse):
            attempt(profile.approved_email, subject="different-subject")
        profile.user.is_active = False
        profile.user.save()
        with self.assertRaises(ImmediateHttpResponse):
            attempt(profile.approved_email)


class ProductionGuardTests(TestCase):
    def test_demo_setting_rejected_in_production(self):
        import os
        import subprocess
        import sys

        process = subprocess.run(
            [sys.executable, "manage.py", "check"],
            env={**os.environ, "DEVPULSE_ENV": "production", "DEVPULSE_DEMO": "1"},
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("Demo access requires the local environment", process.stderr)
