import json
import random
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.institutions.models import Department, Institution, InstitutionDomain
from apps.profiles.models import Interest
from apps.skills.models import AssessmentQuestion, Skill, SkillCategory

DATA = Path(__file__).resolve().parents[2] / "data"


class Command(BaseCommand):
    help = "Load colleges, branches, interests, skills and assessments. Safe to run again."

    @transaction.atomic
    def handle(self, *args, **options):
        data = json.loads((DATA / "directory.json").read_text())
        for name, short_name, city, state, domains in data["institutions"]:
            institution, created = Institution.objects.get_or_create(
                name=name, defaults={"short_name": short_name, "city": city, "state": state}
            )
            if created:  # Never undo an administrator's change to domains.
                for domain in domains:
                    InstitutionDomain.objects.get_or_create(
                        domain=domain, defaults={"institution": institution}
                    )
        for name in data["departments"]:
            Department.objects.get_or_create(name=name)
        for name in data["interests"]:
            Interest.objects.get_or_create(name=name)
        for category_name, names in data["skills"].items():
            category, _ = SkillCategory.objects.get_or_create(name=category_name)
            for name in names:
                Skill.objects.get_or_create(name=name, defaults={"category": category})
        for skill_name, questions in json.loads((DATA / "assessments.json").read_text()).items():
            skill = Skill.objects.get(name=skill_name)
            for prompt, answers in questions:
                # The file lists the right answer first. Shuffle in a repeatable order.
                options_list = list(answers)
                random.Random(prompt).shuffle(options_list)  # noqa: S311
                AssessmentQuestion.objects.get_or_create(
                    skill=skill,
                    prompt=prompt,
                    defaults={"options": options_list, "correct_option": options_list.index(answers[0])},
                )
        self.stdout.write(
            self.style.SUCCESS(
                f"{Institution.objects.count()} colleges, {Skill.objects.count()} skills, "
                f"{AssessmentQuestion.objects.count()} questions"
            )
        )
