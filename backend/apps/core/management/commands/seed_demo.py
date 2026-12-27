"""Fictional students with a believable history, for local development and demonstrations."""

import os
import random
from datetime import date, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.analytics.models import ActivityDay
from apps.collaboration.models import CollaborationRequest, LearningSession
from apps.core.dates import local_today, platform_tz
from apps.institutions.models import Department, Institution
from apps.matching.services import refresh
from apps.messaging.models import Conversation, ConversationMember, Message
from apps.messaging.services import get_or_create_direct
from apps.moderation.models import Report
from apps.opportunities.models import Company, Opportunity
from apps.portfolios.models import Achievement, Portfolio, PortfolioRepository
from apps.profiles.models import Availability, Interest
from apps.profiles.services import create_profile
from apps.projects.models import (
    Contribution,
    Project,
    ProjectInvitation,
    ProjectMember,
    ProjectMilestone,
    ProjectSkill,
)
from apps.reputation.models import Review
from apps.reputation.services import refresh_score
from apps.skills.models import AssessmentAttempt, Skill, SkillEndorsement, StudentSkill

DOMAIN = "demo.example.com"

# name, college, department, year, bio, offered, wanted, goals, interests, mode, commitment, days
STUDENTS = [
    (
        "Aarav Mehta",
        "IIT Bombay",
        "Computer Science and Engineering",
        3,
        "I build web apps and like explaining how they work. Looking for people who care about design.",
        {"React": 3, "JavaScript": 4, "Node.js": 3},
        {"Figma": 2, "Machine Learning": 2},
        ["LEARN", "TEACH", "BUILD"],
        ["Web development", "Edtech", "Hackathons"],
        "FLEXIBLE",
        "REGULAR",
        (1, 3, 5),
    ),
    (
        "Diya Nair",
        "IIT Bombay",
        "Design",
        2,
        "Interface designer who sketches first. I want to learn enough front end to ship my own ideas.",
        {"Figma": 4, "UI Design": 3, "Branding": 2},
        {"React": 2, "HTML and CSS": 3},
        ["LEARN", "TEACH", "PORTFOLIO"],
        ["Art and design", "Edtech", "Web development"],
        "FLEXIBLE",
        "REGULAR",
        (1, 3, 6),
    ),
    (
        "Kabir Singh",
        "IIT Bombay",
        "Artificial Intelligence and Data Science",
        4,
        "Machine learning student. I enjoy turning messy data into something people can use.",
        {"Machine Learning": 3, "Python": 4, "Pandas": 3},
        {"React": 1, "Docker": 2},
        ["TEACH", "BUILD", "INTERNSHIP"],
        ["Artificial intelligence", "Healthcare", "Data science"],
        "ONLINE",
        "INTENSIVE",
        (0, 3, 5),
    ),
    (
        "Meera Iyer",
        "IIT Bombay",
        "Electronics and Communication Engineering",
        3,
        "Hardware tinkerer. I run the campus robotics workshop and always have a spare Arduino.",
        {"Arduino": 4, "Embedded Systems": 3, "PCB Design": 2},
        {"Python": 3, "Computer Vision": 2},
        ["TEACH", "BUILD", "HACKATHON"],
        ["Robotics", "Climate", "Hackathons"],
        "IN_PERSON",
        "REGULAR",
        (2, 5, 6),
    ),
    (
        "Rohan Kulkarni",
        "COEP Tech",
        "Computer Science and Engineering",
        2,
        "Second year, learning in public. Good at databases, still finding my way in design.",
        {"SQL": 3, "PostgreSQL": 3, "Java": 2},
        {"Django": 3, "Figma": 1},
        ["LEARN", "BUILD", "PORTFOLIO"],
        ["Fintech", "Open source"],
        "ONLINE",
        "REGULAR",
        (1, 4, 6),
    ),
    (
        "Ananya Rao",
        "NITK Surathkal",
        "Information Technology",
        3,
        "Back end developer. I like clean APIs, good tests and long walks.",
        {"Django": 4, "Python": 3, "REST APIs": 3, "Git": 3},
        {"AWS": 2, "Public Speaking": 2},
        ["TEACH", "BUILD", "INTERNSHIP"],
        ["Open source", "Web development", "Social impact"],
        "ONLINE",
        "REGULAR",
        (1, 4, 6),
    ),
    (
        "Farhan Ali",
        "DTU",
        "Information Technology",
        4,
        "I automate things that should not be done by hand. Happy to help with your first deployment.",
        {"Docker": 3, "AWS": 3, "Linux": 4},
        {"Go": 2, "Machine Learning": 1},
        ["TEACH", "BUILD", "INTERNSHIP"],
        ["Open source", "Cybersecurity"],
        "ONLINE",
        "LIGHT",
        (0, 2, 5),
    ),
    (
        "Ishita Sen",
        "JU",
        "English",
        3,
        "Writer and debater. I coach nervous speakers and edit pitch decks.",
        {"Public Speaking": 4, "Content Writing": 4, "Pitching": 3},
        {"Digital Marketing": 2, "Video Editing": 2},
        ["TEACH", "LEARN"],
        ["Writing", "Public speaking", "Entrepreneurship"],
        "ONLINE",
        "LIGHT",
        (2, 4, 6),
    ),
    (
        "Vikram Reddy",
        "IIIT Hyderabad",
        "Computer Science and Engineering",
        4,
        "Computer vision research assistant. I want to build things outside the lab too.",
        {"Computer Vision": 4, "Deep Learning": 3, "Python": 4},
        {"Flutter": 2, "Pitching": 2},
        ["BUILD", "HACKATHON", "TEACH"],
        ["Artificial intelligence", "Robotics", "Research"],
        "FLEXIBLE",
        "INTENSIVE",
        (0, 5, 6),
    ),
    (
        "Sneha Pillai",
        "VIT",
        "Computer Applications",
        2,
        "Mobile developer. Two small apps on the store, and a long list of ideas.",
        {"Flutter": 3, "Android": 2, "Kotlin": 2},
        {"UI Design": 2, "Node.js": 2},
        ["LEARN", "BUILD", "HACKATHON"],
        ["Healthcare", "Hackathons", "Gaming"],
        "ONLINE",
        "REGULAR",
        (0, 3, 6),
    ),
    (
        "Arjun Bhatt",
        "IIT Delhi",
        "Mechanical Engineering",
        3,
        "I design parts, print them, break them and design them again.",
        {"SolidWorks": 4, "3D Modelling": 3, "MATLAB": 3},
        {"Arduino": 2, "Product Management": 2},
        ["BUILD", "LEARN"],
        ["Robotics", "Climate"],
        "IN_PERSON",
        "REGULAR",
        (2, 5),
    ),
    (
        "Tara Joshi",
        "DU",
        "Economics",
        3,
        "I like questions that need data. Learning to code my way out of spreadsheets.",
        {"Excel": 4, "Statistics": 3, "Market Research": 3},
        {"Python": 2, "SQL": 2, "Power BI": 2},
        ["LEARN", "INTERNSHIP"],
        ["Fintech", "Data science", "Social impact"],
        "FLEXIBLE",
        "LIGHT",
        (1, 3, 6),
    ),
    (
        "Neel Chatterjee",
        "IIT Bombay",
        "Computer Science and Engineering",
        1,
        "First year. Strong at competitive programming, new to everything else.",
        {"C++": 3, "Data Structures and Algorithms": 3},
        {"JavaScript": 2, "Git": 2},
        ["LEARN", "HACKATHON"],
        ["Competitive programming", "Gaming", "Hackathons"],
        "IN_PERSON",
        "INTENSIVE",
        (1, 3, 5, 6),
    ),
    (
        "Zoya Khan",
        "Christ",
        "Media and Communication",
        2,
        "Film editor and social media manager for two student clubs.",
        {"Video Editing": 4, "Digital Marketing": 3, "Motion Graphics": 2},
        {"Graphic Design": 3, "Public Speaking": 2},
        ["TEACH", "PORTFOLIO"],
        ["Photography", "Music", "Art and design"],
        "ONLINE",
        "REGULAR",
        (2, 4, 6),
    ),
]
REVIEWS = [
    ("Explained the tricky parts twice without making me feel slow.", 5, 5, 5),
    ("Came prepared with examples. We finished everything on the agenda.", 5, 4, 5),
    ("Clear and patient. We ran a little late.", 4, 5, 5),
    ("Good session. I would like more practice exercises next time.", 4, 4, 4),
    ("Reliable teammate who always said when something was blocked.", 5, 5, 4),
]
PROJECTS = [
    (
        "Mess Menu Tracker",
        "WEB",
        "RECRUITING",
        4,
        "Students rate each meal and the mess committee sees what to change. We have the database and API. "
        "We need someone for the interface and someone who can make it look good on a phone.",
        {"React": 2, "Figma": 2, "Django": 3},
        "Ananya Rao",
        {"Rohan Kulkarni": "Database"},
    ),
    (
        "Low-cost Air Quality Node",
        "HARDWARE",
        "IN_PROGRESS",
        4,
        "A sensor box under 1,500 rupees that reports air quality from hostel balconies to a public map.",
        {"Arduino": 3, "Python": 2, "Data Visualisation": 2, "SolidWorks": 2},
        "Meera Iyer",
        {"Arjun Bhatt": "Enclosure design", "Kabir Singh": "Data pipeline"},
    ),
    (
        "Campus Lost and Found",
        "MOBILE",
        "RECRUITING",
        3,
        "Post what you lost or found, get a match by photo. The first version covers one campus.",
        {"Flutter": 2, "Computer Vision": 2, "UI Design": 2},
        "Sneha Pillai",
        {},
    ),
    (
        "Study Circle",
        "WEB",
        "COMPLETED",
        4,
        "Small groups for exam preparation, matched by subject and free hours. Two courses use it.",
        {"React": 3, "Figma": 3, "Node.js": 2},
        "Aarav Mehta",
        {"Diya Nair": "Product design", "Neel Chatterjee": "Matching logic"},
    ),
    (
        "Crop Leaf Scanner",
        "AI_ML",
        "COMPLETED",
        3,
        "Take a photo of a leaf and see the likely disease. Trained on an open data set of 54,000 images.",
        {"Computer Vision": 3, "Flutter": 2, "Python": 3},
        "Vikram Reddy",
        {"Sneha Pillai": "Mobile app", "Kabir Singh": "Model training"},
    ),
    (
        "Hackathon team: Transit for All",
        "HACKATHON",
        "RECRUITING",
        5,
        "Forming a team for a 36-hour accessibility hackathon. The idea is a step-free route planner.",
        {"React": 2, "Pitching": 2, "UX Research": 2, "Python": 2},
        "Vikram Reddy",
        {"Aarav Mehta": "Front end"},
    ),
]


class Command(BaseCommand):
    help = "Create demo students. Development only: they all share one password."

    def add_arguments(self, parser):
        parser.add_argument("--allow-production", action="store_true", help="For a public demo site only")

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["allow_production"]:
            raise CommandError("Demo data is for development. Use --allow-production for a demo site.")
        if User.objects.filter(email__endswith=f"@{DOMAIN}").exists():
            self.stdout.write("Demo data is already loaded.")
            return
        if not Institution.objects.exists():
            raise CommandError("Run seed_directory first.")
        password = os.environ.get("DEMO_PASSWORD", "swap-skills-2026")
        self.random = random.Random(26)  # noqa: S311
        with transaction.atomic():
            self.now = timezone.now()
            self.people = {row[0]: self.student(row, password) for row in STUDENTS}
            self.collaborate()
            self.projects()
            self.extras()
        for user in self.people.values():
            refresh(user.profile.pk)
            refresh_score(user)
        self.stdout.write(self.style.SUCCESS(f"{len(self.people)} demo students. Password: {password}"))
        self.stdout.write(f"Try aarav.mehta@{DOMAIN}")

    # ----------------------------------------------------------------------
    def days_ago(self, days, hour=18):
        day = local_today() - timedelta(days=days)
        from datetime import datetime

        return datetime.combine(day, time(hour), tzinfo=platform_tz())

    def backdate(self, obj, when):
        type(obj).objects.filter(pk=obj.pk).update(created_at=when)

    def student(self, row, password):
        name, college, department, year, bio, offered, wanted, goals, interests, mode, commitment, days = row
        first, last = name.split()
        user = User.objects.create_user(
            email=f"{first}.{last}@{DOMAIN}",
            password=password,
            full_name=name,
            email_verified_at=self.now,
            last_seen_at=self.now - timedelta(hours=self.random.randint(1, 90)),
        )
        joined = self.random.randint(100, 170)
        self.backdate(user, self.days_ago(joined))
        profile = create_profile(user)
        profile.institution = Institution.objects.get(short_name=college)
        profile.department = Department.objects.get(name=department)
        profile.academic_year, profile.bio, profile.goals = year, bio, goals
        profile.collaboration_mode, profile.commitment = mode, commitment
        profile.onboarding_completed_at = self.now
        if name not in ("Tara Joshi", "Neel Chatterjee"):
            profile.college_verified_at = self.now
        if "React" in offered or "Python" in offered:
            profile.github_url = f"https://github.com/{first.lower()}-{last.lower()}-demo"
        profile.save()
        profile.interests.set(Interest.objects.filter(name__in=interests))
        for kind, skills in (("OFFERED", offered), ("WANTED", wanted)):
            for skill, level in skills.items():
                StudentSkill.objects.create(
                    student=profile, skill=Skill.objects.get(name=skill), kind=kind, proficiency=level
                )
        for day in days:
            start = 10 if day >= 5 else 18
            Availability.objects.create(
                profile=profile, weekday=day, start_time=time(start), end_time=time(start + 3)
            )
        active_days = {self.random.randint(0, joined) for _ in range(28)}
        ActivityDay.objects.bulk_create(
            ActivityDay(user=user, date=local_today() - timedelta(days=d)) for d in active_days
        )
        Portfolio.objects.filter(student=profile).update(visibility=Portfolio.Visibility.PUBLIC)
        return user

    def connect(self, a, b, skill, days, status="ACCEPTED", offered=None, message=""):
        request = CollaborationRequest.objects.create(
            sender=a,
            recipient=b,
            kind="SWAP" if offered else "LEARN",
            skill=Skill.objects.get(name=skill),
            offered_skill=Skill.objects.get(name=offered) if offered else None,
            message=message,
            status=status,
            responded_at=None if status == "PENDING" else self.days_ago(days, 20),
        )
        self.backdate(request, self.days_ago(days, 12))
        if status == "ACCEPTED":
            return get_or_create_direct(a, b)

    def session(self, learner, teacher, skill, topic, days, reviewed=True):
        start = self.days_ago(days)
        done = days > 0
        session = LearningSession.objects.create(
            organizer=learner,
            partner=teacher,
            teacher=teacher,
            skill=Skill.objects.get(name=skill),
            topic=topic,
            starts_at=start,
            ends_at=start + timedelta(hours=1),
            mode="ONLINE",
            meeting_url="https://meet.example.com/skillswap",
            status="COMPLETED" if done else "ACCEPTED",
            **(
                {
                    "completed_at": start + timedelta(hours=2),
                    "organizer_confirmed_at": start + timedelta(hours=1),
                    "partner_confirmed_at": start + timedelta(hours=2),
                }
                if done
                else {}
            ),
        )
        if done and reviewed:
            comment, reliability, communication, quality = self.random.choice(REVIEWS[:4])
            review = Review.objects.create(
                reviewer=learner,
                reviewee=teacher,
                session=session,
                reliability=reliability,
                communication=communication,
                skill_quality=quality,
                comment=comment,
            )
            self.backdate(review, start + timedelta(hours=3))
            taught = StudentSkill.objects.filter(
                student__user=teacher, skill=session.skill, kind="OFFERED"
            ).first()
            if taught:
                SkillEndorsement.objects.get_or_create(student_skill=taught, endorser=learner)
        return session

    def chat(self, conversation, lines):
        for index, (sender, body) in enumerate(lines):
            message = Message.objects.create(conversation=conversation, sender=sender, body=body)
            when = self.now - timedelta(hours=6) + timedelta(minutes=9 * index)
            self.backdate(message, when)
            ConversationMember.objects.filter(conversation=conversation, user=sender).update(
                last_read_at=when
            )
        Conversation.objects.filter(pk=conversation.pk).update(last_message_at=when)

    def collaborate(self):
        p = self.people
        aarav, diya, kabir, ananya = p["Aarav Mehta"], p["Diya Nair"], p["Kabir Singh"], p["Ananya Rao"]
        chat = self.connect(
            aarav,
            diya,
            "Figma",
            88,
            offered="React",
            message="I can help you with React if you show me how you structure Figma files.",
        )
        self.session(aarav, diya, "Figma", "Components and auto layout", 80)
        self.session(diya, aarav, "React", "Your first component", 74)
        self.session(diya, aarav, "React", "State and forms", 41)
        self.session(aarav, diya, "Figma", "Design review of Study Circle", 12, reviewed=False)
        self.session(diya, aarav, "React", "Fetching data", -3)
        self.chat(
            chat,
            [
                (diya, "The layout finally makes sense. I rebuilt the whole card with props."),
                (aarav, "That is exactly the right next step. Bring it to our session and we will add data."),
                (diya, "Perfect. Can we also look at loading states?"),
            ],
        )
        chat = self.connect(p["Rohan Kulkarni"], ananya, "Django", 66)
        self.session(p["Rohan Kulkarni"], ananya, "Django", "Models and migrations", 60)
        self.session(p["Rohan Kulkarni"], ananya, "Django", "Writing your first API", 34)
        self.connect(p["Tara Joshi"], kabir, "Python", 52)
        self.session(p["Tara Joshi"], kabir, "Python", "From Excel to Pandas", 47)
        self.session(p["Tara Joshi"], kabir, "Python", "Plotting survey results", 19)
        self.connect(kabir, p["Farhan Ali"], "Docker", 45)
        self.session(kabir, p["Farhan Ali"], "Docker", "Containers for a model API", 38)
        self.connect(p["Arjun Bhatt"], p["Meera Iyer"], "Arduino", 100)
        self.session(p["Arjun Bhatt"], p["Meera Iyer"], "Arduino", "Reading sensors", 95)
        self.session(p["Arjun Bhatt"], p["Meera Iyer"], "Arduino", "Low-power design", 25)
        self.connect(p["Zoya Khan"], p["Ishita Sen"], "Public Speaking", 30)
        self.session(p["Zoya Khan"], p["Ishita Sen"], "Public Speaking", "Opening lines that work", 22)
        self.connect(
            p["Neel Chatterjee"],
            aarav,
            "JavaScript",
            1,
            "PENDING",
            message="I know C++ well, and I would like to build something people can click.",
        )
        self.connect(
            aarav,
            kabir,
            "Machine Learning",
            2,
            "PENDING",
            message="I want to understand enough to add recommendations to a web app.",
        )
        self.connect(p["Farhan Ali"], p["Neel Chatterjee"], "C++", 20, "REJECTED")

    def projects(self):
        milestones = ["Agree on scope", "First working version", "Test with ten students", "Launch"]
        for index, (title, category, status, size, text, skills, lead, team) in enumerate(PROJECTS):
            slug = title.lower().replace(" ", "-").replace(":", "")
            started = 90 - index * 9
            completed = status == "COMPLETED"
            finished = self.days_ago(9 + index * 7)
            project = Project.objects.create(
                lead=self.people[lead],
                title=title,
                category=category,
                status=status,
                team_size=size,
                description=text,
                completed_at=finished if completed else None,
                deadline=None if completed else local_today() + timedelta(days=30 + index * 6),
                repository_url=f"https://github.com/skillswap-demo/{slug}" if status != "RECRUITING" else "",
            )
            self.backdate(project, self.days_ago(started))
            for skill, level in skills.items():
                ProjectSkill.objects.create(
                    project=project, skill=Skill.objects.get(name=skill), min_proficiency=level
                )
            members = {lead: "Project lead", **team}
            for name, role in members.items():
                ProjectMember.objects.create(project=project, user=self.people[name], role=role)
            for step, name in enumerate(milestones):
                done = completed or (status == "IN_PROGRESS" and step == 0)
                ProjectMilestone.objects.create(
                    project=project,
                    title=name,
                    due_date=local_today() + timedelta(days=step * 10 - 15),
                    assignee=self.people[self.random.choice(list(members))],
                    status="DONE"
                    if done
                    else "IN_PROGRESS"
                    if step == 1 and status == "IN_PROGRESS"
                    else "TODO",
                    completed_at=self.days_ago(started - step * 14 - 5) if done else None,
                )
            if status == "RECRUITING":
                continue
            names = list(members)
            for name in names:
                confirmer = self.people[next(n for n in names if n != name)]
                used = Skill.objects.filter(
                    name__in=skills,
                    student_skills__student__user=self.people[name],
                    student_skills__kind="OFFERED",
                )
                work = Contribution.objects.create(
                    project=project,
                    author=self.people[name],
                    title=f"{members[name]} for {title}",
                    description="Planned, built and documented this part of the project.",
                    confirmed_by=confirmer,
                    confirmed_at=self.days_ago(12),
                )
                work.skills.set(used)
            if completed:
                for name in names[1:]:
                    comment, reliability, communication, quality = REVIEWS[4]
                    Review.objects.create(
                        reviewer=self.people[name],
                        reviewee=self.people[lead],
                        project=project,
                        comment=comment,
                        reliability=reliability,
                        communication=communication,
                        skill_quality=quality,
                    )
        ProjectInvitation.objects.create(
            project=Project.objects.get(title="Mess Menu Tracker"),
            user=self.people["Aarav Mehta"],
            kind="INVITE",
            role="Front end",
            message="Your Study Circle work is exactly what we need.",
        )

    def extras(self):
        p = self.people
        for name, skill in (
            ("Aarav Mehta", "JavaScript"),
            ("Kabir Singh", "Python"),
            ("Rohan Kulkarni", "SQL"),
        ):
            AssessmentAttempt.objects.create(
                student=p[name].profile,
                skill=Skill.objects.get(name=skill),
                question_ids=[],
                score=100,
                passed=True,
                expires_at=self.now,
                submitted_at=self.now,
            )
        PortfolioRepository.objects.create(
            portfolio=p["Aarav Mehta"].profile.portfolio,
            name="form-kit",
            url="https://github.com/aarav-mehta-demo/form-kit",
            description="Small accessible form components.",
        )
        Portfolio.objects.filter(student=p["Aarav Mehta"].profile).update(
            headline="Front end developer who learns by teaching"
        )
        Achievement.objects.create(
            student=p["Aarav Mehta"].profile,
            title="Winner, campus web challenge",
            issuer="Demo Coding Club",
            achieved_on=date(self.now.year - 1, 9, 14),
            status="VERIFIED",
            proof_url="https://example.com/results",
        )
        Achievement.objects.create(
            student=p["Vikram Reddy"].profile,
            title="Best poster, student research day",
            issuer="Demo Research Society",
            achieved_on=date(self.now.year - 1, 3, 2),
            status="PENDING",
            proof_url="https://example.com/posters",
        )
        Report.objects.create(
            reporter=p["Neel Chatterjee"],
            reported_user=p["Farhan Ali"],
            target_type="USER",
            target_id=p["Farhan Ali"].pk,
            reason="SPAM",
            snapshot=p["Farhan Ali"].profile.bio,
            details="Sent me the same promotional link several times.",
        )
        company = Company.objects.create(
            name="Northwind Labs (demo)",
            website="https://example.com",
            description="A fictional company used in demo data.",
        )
        other = Company.objects.create(
            name="Banyan Health (demo)",
            website="https://example.com",
            description="A fictional company used in demo data.",
        )
        for owner, title, kind, mode, skills, days, text in (
            (
                company,
                "Front end intern",
                "INTERNSHIP",
                "ONLINE",
                ["React", "TypeScript"],
                40,
                "Work with two engineers on a customer dashboard for three months. Part time, paid.",
            ),
            (
                other,
                "Data intern",
                "INTERNSHIP",
                "FLEXIBLE",
                ["Python", "SQL", "Pandas"],
                25,
                "Clean and study appointment data to find out why patients miss visits.",
            ),
            (
                company,
                "Accessible maps challenge",
                "CHALLENGE",
                "ONLINE",
                ["JavaScript", "UX Research"],
                18,
                "Build a map that works with a screen reader. Teams of up to four. Two weeks.",
            ),
        ):
            item = Opportunity.objects.create(
                company=owner,
                title=title,
                kind=kind,
                mode=mode,
                description=text,
                apply_url="https://example.com/apply",
                closes_on=local_today() + timedelta(days=days),
            )
            item.skills.set(Skill.objects.filter(name__in=skills))
