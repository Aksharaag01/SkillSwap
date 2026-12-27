# 9. Local Development Setup

## Option A: Docker

Requires Docker with Compose v2. No settings file is needed.

```bash
docker compose up --build
docker compose exec api python manage.py seed_demo                      # optional demo students
docker compose exec api python manage.py create_admin you@example.com   # asks for a password
```

| Service | URL |
|---|---|
| App | http://localhost:5173 |
| API documentation | http://localhost:8000/api/docs/ |
| Emails sent by the app (Mailpit) | http://localhost:8025 |

## Option B: without Docker

Requires Python 3.12+, Node 22.22+, PostgreSQL 16 and Redis 7.

```bash
# 1. Database
createuser --createdb --pwprompt skillswap      # password: skillswap
createdb -O skillswap skillswap

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_directory                 # colleges, branches, skills, assessments
python manage.py seed_demo                      # optional demo students
python manage.py create_admin you@example.com   # asks for a password
python manage.py runserver

# 3. Worker and scheduler, each in its own terminal
celery -A config worker -l info
celery -A config beat -l info

# 4. Frontend
cd frontend
npm ci
npm run dev                                     # http://localhost:5173
```

In development, emails are printed in the `runserver` or worker terminal. Open the link in the printed email to verify an account.

## Demo accounts

`seed_demo` adds 14 students with skills, projects, sessions and chats. Each logs in with the password `swap-skills-2026`, for example `aarav.mehta@demo.example.com`. The command refuses to run in production.

## Common problems

| Symptom | Fix |
|---|---|
| `connection refused` on port 5432 or 6379 | Start PostgreSQL or Redis |
| 403 with "CSRF" | Open the app through port 5173, not 8000, or add your origin to `CSRF_TRUSTED_ORIGINS` |
| Chat shows "Reconnecting" | Redis is not running, or a proxy is not passing WebSocket upgrades |
| No reminders | Celery beat is not running |
| `Address already in use` | Another program uses port 5173, 8000 or 8025. Stop it, or change the port in `docker-compose.yml` |
| A new package is not found in Docker | Run `docker compose up --build --renew-anon-volumes` |
