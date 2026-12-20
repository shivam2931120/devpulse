from datetime import timedelta
from io import StringIO
from secrets import compare_digest

from django.conf import settings
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.management import call_command, CommandError
from django.core.paginator import Paginator
from django.db import connection, OperationalError
from django.db.models import Count, Q
from django.http import JsonResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST, require_safe
from django.views.decorators.csrf import csrf_exempt

from .forms import TopicsForm
from .models import Bookmark, Profile, Provider, SourceState, Team
from .permissions import profile_for, selected_team, visible_items

STALE_AFTER = timedelta(hours=8)
PAGE_SIZE = 10


@csrf_exempt
@require_POST
def refresh_data(request):
    """Machine-only refresh; a separate secret never grants browser access."""
    import os
    token = os.getenv("DEVPULSE_REFRESH_TOKEN", "")
    if not token or not compare_digest(request.headers.get("Authorization", ""), f"Bearer {token}"):
        return JsonResponse({"status": "denied"}, status=403)
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(721816)")
        locked = cursor.fetchone()[0]
    if not locked:
        return JsonResponse({"status": "busy"}, status=409)
    try:
        output = StringIO()
        try:
            call_command("sync_data", stdout=output)
        except CommandError:
            return JsonResponse({"status": "partial_failure", "result": output.getvalue()}, status=503)
        return JsonResponse({"status": "ok", "result": output.getvalue()})
    finally:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_unlock(721816)")


@require_safe
def login_page(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "hub/login.html", {"demo": settings.DEMO, "google": settings.GOOGLE_ENABLED})


@require_POST
def sign_out(request):
    logout(request)
    return redirect("login")


@require_safe
def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except OperationalError:
        return JsonResponse({"status": "unavailable"}, status=503)
    return JsonResponse({"status": "ok"})


@login_required
@require_safe
def dashboard(request, team_id=None):
    profile = profile_for(request.user)
    team = selected_team(profile, team_id)
    items = visible_items(team)
    topics = list(team.topics.order_by("slug")) if team else []
    topic = request.GET.get("topic", "")
    provider = request.GET.get("provider", "")
    mode = request.GET.get("mode", "")
    if mode not in {"", "saved", "stale"}:
        mode = ""
    search = request.GET.get("q", "").strip()[:200]
    now = timezone.now()
    total = dict(items.order_by().values("provider").annotate(n=Count("pk", distinct=True)).values_list("provider", "n"))
    week = dict(items.filter(published_at__gte=now - timedelta(days=7), published_at__lte=now)
                .order_by().values("provider").annotate(n=Count("pk", distinct=True)).values_list("provider", "n"))
    states = {(row.topic_id, row.provider): row for row in SourceState.objects.filter(topic__in=topics)}
    freshness = []
    for subscription in topics:
        for key, label in Provider.choices:
            state = states.get((subscription.pk, key))
            stale = not state or not state.succeeded_at or state.error or state.succeeded_at < now - STALE_AFTER
            if mode != "stale" or stale:
                freshness.append((subscription, label, state, stale))
    bookmarks = Bookmark.objects.filter(user=request.user)
    saved_count = bookmarks.filter(item__in=visible_items(team)).count()
    if topic:
        if topic not in {subscription.slug for subscription in topics}:
            raise PermissionDenied
        items = items.filter(topics__slug=topic)
    if provider:
        items = items.filter(provider=provider)
    if mode == "saved":
        items = items.filter(pk__in=bookmarks.values("item_id"))
    if search:
        items = items.filter(Q(title__icontains=search) | Q(author__icontains=search))
    page = Paginator(items.order_by("-published_at", "-pk"), PAGE_SIZE).get_page(request.GET.get("page"))
    saved = set(bookmarks.filter(item__in=page.object_list).values_list("item_id", flat=True))
    filters = request.GET.copy()
    for key in list(filters):
        if key not in {"topic", "provider", "mode", "q"} or not filters.get(key):
            filters.pop(key, None)
    if search:
        filters["q"] = search
    else:
        filters.pop("q", None)
    if mode:
        filters["mode"] = mode
    else:
        filters.pop("mode", None)
    tabs = []
    for tab_mode, label in (("", "Recent links"), ("saved", "Saved links"), ("stale", "Stale sources")):
        tab_filters = filters.copy()
        tab_filters.pop("mode", None)
        if tab_mode:
            tab_filters["mode"] = tab_mode
        query = tab_filters.urlencode()
        tabs.append({
            "label": label, "url": request.path + (f"?{query}" if query else ""),
            "current": mode == tab_mode, "saved_count": saved_count if tab_mode == "saved" else None,
        })
    active_filters = []
    labels = {"topic": "Topic", "provider": "Source", "mode": "View", "q": "Search"}
    display_values = {**dict(Provider.choices), "saved": "Saved", "stale": "Stale sources only"}
    for key in ("topic", "provider", "mode", "q"):
        value = filters.get(key, "")
        if value:
            remaining = filters.copy()
            remaining.pop(key, None)
            query = remaining.urlencode()
            active_filters.append((labels[key], display_values.get(value, value),
                                   f"?{query}" if query else request.path))
    return render(request, "hub/dashboard.html", {
        "profile": profile, "team": team, "topics": topics, "provider": provider,
        "topic": topic, "mode": mode, "providers": Provider.choices, "page": page,
        "counts": [(label, total.get(key, 0), week.get(key, 0)) for key, label in Provider.choices],
        "freshness": freshness, "saved": saved, "filters": filters.urlencode(),
        "tabs": tabs,
        "active_filters": active_filters,
        "search": search,
        "teams": Team.objects.select_related("organisation") if profile.role == Profile.Role.ADMIN else (),
        "last_updated": max((row.succeeded_at for row in states.values() if row.succeeded_at), default=None),
    })


@login_required
@require_POST
def bookmark(request, team_id, item_id):
    team = selected_team(profile_for(request.user), team_id)
    item = get_object_or_404(visible_items(team), pk=item_id)
    if request.POST.get("action") == "remove":
        Bookmark.objects.filter(user=request.user, item=item).delete()
    elif request.POST.get("action") == "save":
        Bookmark.objects.get_or_create(user=request.user, item=item)
    else:
        raise PermissionDenied
    destination = redirect("team-dashboard", team_id=team.pk)
    posted_filters = QueryDict(request.POST.get("filters", ""))
    return_filters = QueryDict(mutable=True)
    for key in ("topic", "provider", "mode", "q"):
        value = posted_filters.get(key, "").strip()[:200]
        if value:
            return_filters[key] = value
    if not return_filters and request.POST.get("mode") == "saved":
        return_filters["mode"] = "saved"
    if return_filters:
        destination["Location"] += "?" + return_filters.urlencode()
    return destination


@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def team_topics(request, team_id):
    profile = profile_for(request.user)
    if profile.role != Profile.Role.MANAGER:
        raise PermissionDenied
    team = selected_team(profile, team_id)
    form = TopicsForm(request.POST if request.method == "POST" else None, instance=team)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("team-dashboard", team_id=team.pk)
    return render(request, "hub/team.html", {"form": form, "team": team})
