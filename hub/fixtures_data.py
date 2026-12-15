from django.utils import timezone

from .models import Provider

TOPICS = {
    "python": "python/cpython",
    "javascript": "nodejs/node",
    "django": "django/django",
}


def fixture_payload(provider, topic, timestamp=None):
    time = timestamp or timezone.now()
    slug = list(TOPICS).index(topic) + 1
    # Python and Django intentionally share the DEV link.
    item_id = 401 if provider == Provider.DEV and topic == "django" else 400 + slug
    title = f"Fixture: {topic} engineering notes"
    if provider == Provider.GITHUB:
        return [{
            "id": item_id, "title": title, "created_at": time.isoformat(),
            "html_url": f"https://github.com/{TOPICS[topic]}/issues/{item_id}",
            "user": {"login": "fixture-engineer"},
        }]
    if provider == Provider.STACK:
        return {"items": [{
            "question_id": item_id, "title": title, "creation_date": int(time.timestamp()),
            "link": f"https://stackoverflow.com/questions/{item_id}",
            "owner": {"display_name": "Fixture engineer"}, "content_license": "CC BY-SA 4.0",
        }], "has_more": False}
    return [{
        "id": item_id, "title": "Fixture: shared runtime article" if item_id == 401 else title,
        "published_at": time.isoformat(), "url": f"https://dev.to/fixture/article-{item_id}",
        "user": {"name": "Fixture engineer"},
    }]
