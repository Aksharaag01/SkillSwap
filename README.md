# SkillSwap

**Learn Together. Build Together. Get Discovered.**

SkillSwap connects students who want to learn, teach and build together. The work they do becomes a portfolio that people can trust, because every skill shows how it was proven.

`DISCOVER → MATCH → COLLABORATE → BUILD → VERIFY → GET DISCOVERED`

![Landing page](docs/images/landing.png)

## Start

You need Docker with Compose v2.

```bash
docker compose up --build
docker compose exec api python manage.py seed_demo        # optional demo students
```

Open http://localhost:5173 and log in as `aarav.mehta@demo.example.com` with the password `swap-skills-2026`. Emails sent by the app are at http://localhost:8025.

To create an administrator:

```bash
docker compose exec api python manage.py create_admin you@example.com
```

[Local setup](docs/09-local-setup.md) explains how to run it without Docker.

## What it does

| | |
|---|---|
| **Match** | Finds people who teach what you want to learn, and explains each score |
| **Collaborate** | Requests, live chat, and a session calendar with reminders |
| **Build** | A project marketplace, and a workspace with roles, milestones and contributions |
| **Prove** | Four trust labels, timed assessments, peer feedback and a transparent reputation score |
| **Get discovered** | A portfolio page made from finished work, with privacy settings |
| **Run it** | Admin pages for metrics, reports, verification, directory and opportunities |

## Built with

React 19, TypeScript, Tailwind CSS, TanStack Query, React Router, Axios · Django 5.2, Django REST Framework, Channels, Celery · PostgreSQL 16, Redis 7 · Docker, Caddy

## Tests

```bash
cd backend  && pytest -n auto                            # 142 tests
cd frontend && npm run lint && npm test && npm run build  # 35 tests
cd frontend && npm run e2e                               # 3 complete journeys in a real browser
```

## Documentation

| For | Read |
|---|---|
| Students | [Student guide](docs/15-user-guide.md) |
| Administrators | [Administrator guide](docs/16-admin-guide.md) |
| Putting it online | [Deployment](docs/10-deployment.md), [Security and privacy](docs/14-security.md) |
| Developers | [Local setup](docs/09-local-setup.md), [Architecture](docs/03-architecture.md), [Database](docs/04-database.md), [Folders](docs/05-folder-structure.md), [API](docs/06-api.md), [Testing](docs/08-testing.md) |
| How it decides | [Matching](docs/13-matching.md), [Reputation and trust labels](docs/11-reputation.md), [Metrics](docs/12-metrics.md) |
| Product | [Requirements](docs/01-product-requirements.md), [Features by version](docs/02-mvp-features.md), [Milestones](docs/07-milestones.md), [Phase reports](docs/phase-reports.md) |
