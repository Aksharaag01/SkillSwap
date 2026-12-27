# 5. Folder Structure

## Backend

```
backend/
├── config/               settings (base, dev, test, prod), urls, asgi, celery
├── apps/
│   ├── core/             base model, errors, permissions, pagination, throttles, upload checks, seed commands
│   ├── accounts/         users, login, email verification, password reset, blocking
│   ├── institutions/     colleges, email domains, departments, college admins
│   ├── profiles/         student profile, interests, availability, college verification
│   ├── skills/           directory, student skills, trust labels, assessments
│   ├── matching/         scoring functions, match table, team and opportunity matching
│   ├── discovery/        student search and discovery sections
│   ├── collaboration/    requests, learning sessions
│   ├── projects/         projects, members, invitations, milestones, contributions
│   ├── messaging/        conversations, messages, WebSocket consumer
│   ├── portfolios/       portfolio, repositories, achievements
│   ├── reputation/       reviews, score, abuse checks
│   ├── notifications/    in-app, real-time and email notifications
│   ├── opportunities/    companies and opportunities
│   ├── moderation/       reports, audit log, suspicious activity
│   └── analytics/        activity tracking, product metrics, admin dashboard
├── tests/                one test module per business area
├── requirements/         base, prod, dev
└── Dockerfile
```

An app contains only the files it needs from: `models.py`, `services.py`, `serializers.py`, `api.py`, `urls.py`, `tasks.py`.

## Frontend

```
frontend/
├── src/
│   ├── app/              router, providers, route guards, layouts
│   ├── components/       reusable interface components
│   ├── lib/              API client, API types, socket, shared actions, formatting, theme
│   ├── pages/            one file per page, admin pages in pages/admin
│   ├── styles/           design tokens
│   └── test/             test setup and sample data
├── e2e/                  Playwright tests
├── Dockerfile            development and production images
└── Caddyfile             production web server
```

## Project root

| Path | Purpose |
|---|---|
| `docker-compose.yml` | Development with one command |
| `docker-compose.prod.yml`, `.env.production.example` | Production on one server |
| `deploy/` | Backup and restore scripts |
| `docs/` | This documentation |
| `.github/workflows/ci.yml` | Checks for every push, once the code is on GitHub |
