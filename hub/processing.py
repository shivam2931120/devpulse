from collections import Counter
from datetime import UTC, datetime
from html import unescape
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction
from django.utils.html import strip_tags

from .models import Item, Provider, RawSnapshot

HOSTS = {Provider.GITHUB: "github.com", Provider.STACK: "stackoverflow.com", Provider.DEV: "dev.to"}


def plain_text(value, limit):
    return " ".join(strip_tags(unescape(value)).replace("\x00", "").split())[:limit]


def normalize(provider, record):
    if provider == Provider.GITHUB and "pull_request" in record:
        return None
    if provider == Provider.GITHUB:
        external_id, url, published = record["id"], record["html_url"], record["created_at"]
        author = (record.get("user") or {}).get("login")
    elif provider == Provider.STACK:
        external_id, url, published = record["question_id"], record["link"], record["creation_date"]
        author = (record.get("owner") or {}).get("display_name")
    else:
        external_id, url, published = record["id"], record["url"], record["published_at"]
        author = (record.get("user") or {}).get("name")
    if type(external_id) is not int or not 0 < external_id < 10**100:
        raise ValueError("invalid identity")
    try:
        URLValidator(schemes=["https"])(url)
        parsed = urlsplit(url)
        if parsed.netloc != HOSTS[provider] or len(url) > 500:
            raise ValueError
    except (TypeError, ValueError, ValidationError):
        raise ValueError("unsafe URL") from None
    try:
        time = (datetime.fromtimestamp(published, UTC) if provider == Provider.STACK
                else datetime.fromisoformat(published))
        if time.utcoffset() is None:
            raise ValueError
    except (OverflowError, OSError, TypeError, ValueError):
        raise ValueError("invalid timestamp") from None
    title = plain_text(record["title"], 300)
    if not title:
        raise ValueError("empty title")
    return str(external_id), {
        "title": title, "url": url, "published_at": time.astimezone(UTC),
        "author": plain_text(author or "Unknown author", 150),
        "license_name": plain_text(record.get("content_license") or "", 100),
    }


def records_from(provider, payload):
    records = payload.get("items") if provider == Provider.STACK and isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise ValueError("invalid response shape")
    return records


@transaction.atomic
def process_snapshot(snapshot_id):
    snapshot = RawSnapshot.objects.select_for_update().get(pk=snapshot_id)
    reasons = Counter()
    try:
        records = records_from(snapshot.provider, snapshot.payload)
    except ValueError:
        records = []
        reasons["invalid response shape"] += 1
    prepared = []
    for record in records:
        try:
            result = normalize(snapshot.provider, record)
        except ValueError as error:
            reasons[str(error)] += 1
            continue
        except (KeyError, TypeError, AttributeError):
            reasons["missing or invalid field"] += 1
            continue
        if result:
            prepared.append(result)

    # Consistent ID order prevents overlapping runs from locking items in reverse order.
    for external_id, fields in sorted(prepared, key=lambda row: row[0]):
        item, created = Item.objects.select_for_update().get_or_create(
            provider=snapshot.provider, external_id=external_id,
            defaults={**fields, "source": snapshot, "fixture": snapshot.fixture},
        )
        if not created and (snapshot.fetched_at, snapshot.pk) >= (item.source.fetched_at, item.source_id):
            for field, value in fields.items():
                setattr(item, field, value)
            item.source = snapshot
            item.fixture = snapshot.fixture
            item.save()
        item.topics.add(snapshot.topic)
    snapshot.reasons = dict(reasons)
    snapshot.rejected = sum(reasons.values())
    snapshot.status = "partial" if reasons else "processed"
    snapshot.save(update_fields=["reasons", "rejected", "status"])
    return len(prepared), snapshot.rejected
