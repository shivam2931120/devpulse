from django.conf import settings
from django.db import models


class Provider(models.TextChoices):
    GITHUB = "github", "GitHub"
    STACK = "stack", "Stack Overflow"
    DEV = "dev", "DEV Community"


class Organisation(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Topic(models.Model):
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.slug


class Team(models.Model):
    organisation = models.ForeignKey(Organisation, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    topics = models.ManyToManyField(Topic, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["organisation", "name"], name="unique_team_name"),
        ]

    def __str__(self):
        return f"{self.organisation} / {self.name}"


class Profile(models.Model):
    class Role(models.TextChoices):
        ADMIN = "admin", "Admin"
        MANAGER = "manager", "Manager"
        MEMBER = "member", "Member"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    team = models.ForeignKey(Team, null=True, blank=True, on_delete=models.PROTECT)
    role = models.CharField(max_length=10, choices=Role)
    approved_email = models.EmailField(unique=True, null=True, blank=True)
    google_subject = models.CharField(max_length=255, unique=True, null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role="admin") | models.Q(role__in=["manager", "member"], team__isnull=False),
                name="valid_role_team",
            ),
        ]

    def __str__(self):
        return self.user.get_username()


class RawSnapshot(models.Model):
    provider = models.CharField(max_length=10, choices=Provider)
    topic = models.ForeignKey(Topic, on_delete=models.PROTECT)
    fetched_at = models.DateTimeField()
    endpoint = models.URLField()
    payload = models.JSONField()
    fixture = models.BooleanField(default=False)
    status = models.CharField(max_length=12, default="pending")
    rejected = models.PositiveIntegerField(default=0)
    capped = models.BooleanField(default=False)
    reasons = models.JSONField(default=dict)


class Item(models.Model):
    provider = models.CharField(max_length=10, choices=Provider)
    external_id = models.CharField(max_length=100)
    title = models.CharField(max_length=300)
    url = models.URLField(max_length=500)
    author = models.CharField(max_length=150)
    license_name = models.CharField(max_length=100, blank=True)
    published_at = models.DateTimeField()
    topics = models.ManyToManyField(Topic)
    source = models.ForeignKey(RawSnapshot, on_delete=models.PROTECT)
    fixture = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["provider", "external_id"], name="unique_source_item"),
        ]
        indexes = [models.Index(fields=["-published_at", "-id"], name="item_recent_idx")]


class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    item = models.ForeignKey(Item, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "item"], name="unique_bookmark"),
        ]


class SourceState(models.Model):
    provider = models.CharField(max_length=10, choices=Provider)
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE)
    attempted_at = models.DateTimeField(null=True)
    retry_at = models.DateTimeField(null=True)
    succeeded_at = models.DateTimeField(null=True)
    error = models.CharField(max_length=40, blank=True)
    rejected = models.PositiveIntegerField(default=0)
    capped = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["provider", "topic"], name="unique_source_state"),
        ]
