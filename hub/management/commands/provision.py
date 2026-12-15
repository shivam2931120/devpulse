from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import transaction

from hub.fixtures_data import TOPICS
from hub.models import Organisation, Profile, Team, Topic


class Command(BaseCommand):
    help = "Approve an active account. Supply both organisation and team for managers and members."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("role", choices=Profile.Role.values)
        parser.add_argument("--organisation")
        parser.add_argument("--team")

    @transaction.atomic
    def handle(self, *args, **options):
        email = options["email"].strip().lower()
        role = options["role"]
        try:
            validate_email(email)
        except ValidationError:
            raise CommandError("A valid email address is required.") from None
        team = None
        if role != Profile.Role.ADMIN:
            if not options["organisation"] or not options["team"]:
                raise CommandError("Organisation and team are required.")
            organisation, _ = Organisation.objects.get_or_create(name=options["organisation"])
            team, _ = Team.objects.get_or_create(organisation=organisation, name=options["team"])
        profile = Profile.objects.filter(approved_email=email).first()
        if profile:
            if profile.role != role or profile.team_id != getattr(team, "pk", None) or not profile.user.is_active:
                raise CommandError("Existing approval differs or is disabled. Review it in administration.")
        else:
            user = get_user_model().objects.create(username=email)
            user.set_unusable_password()
            user.save(update_fields=["password"])
            Profile.objects.create(user=user, role=role, team=team, approved_email=email)
        for slug in TOPICS:
            Topic.objects.get_or_create(slug=slug)
        self.stdout.write("Approval ready.")
