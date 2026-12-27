import getpass
import os

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.accounts.models import User
from apps.institutions.models import Institution, InstitutionAdmin


class Command(BaseCommand):
    help = "Create a platform administrator, or a college administrator with --college."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("--name", default="Administrator")
        parser.add_argument("--college", help="Exact college name, for a college administrator")

    def handle(self, email, name, college, **options):
        # ADMIN_PASSWORD supports automated setup. It is never a command argument, which would
        # stay in the shell history.
        password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Password: ")
        institution = None
        if college:
            institution = Institution.objects.filter(name=college).first()
            if not institution:
                raise CommandError(f"No college is named {college!r}.")
        try:
            validate_password(password)
            user = User.objects.create_user(
                email=email,
                password=password,
                full_name=name,
                email_verified_at=timezone.now(),
                role=User.Role.COLLEGE_ADMIN if institution else User.Role.PLATFORM_ADMIN,
            )
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc
        if institution:
            InstitutionAdmin.objects.create(institution=institution, user=user)
        self.stdout.write(self.style.SUCCESS(f"Created {user.get_role_display().lower()} {user.email}"))
