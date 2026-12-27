# 10. Deployment

This guide puts SkillSwap on one Linux server with Docker. The setup serves the site over HTTPS and renews its certificate by itself.

## What you need

- A server with 2 CPU cores, 4 GB of memory and 40 GB of disk. See [Capacity](#capacity).
- Docker with Compose v2.
- A domain name whose A record points to the server. Ports 80 and 443 open.
- An SMTP account for sending email, such as Amazon SES, Brevo or Postmark. Without working email, students cannot verify their accounts.

## First deployment

1. Copy the project to the server and create the settings file.

   ```bash
   cp .env.production.example .env.production
   chmod 600 .env.production
   openssl rand -hex 40     # SECRET_KEY
   openssl rand -hex 24     # POSTGRES_PASSWORD
   ```

2. Fill in `.env.production`.

   | Setting | Example | Notes |
   |---|---|---|
   | `DOMAIN` | `skillswap.in` | Without `https://` |
   | `FRONTEND_URL` | `https://skillswap.in` | Used in email links and origin checks |
   | `SECRET_KEY` | 80 random characters | Changing it cancels open email and reset links and logs everyone out |
   | `POSTGRES_PASSWORD` | 48 random characters | Set it before the first start. The database keeps the first value |
   | `EMAIL_URL` | `smtp+tls://user:pass@host:587` | Write special characters as `%XX`, for example `%40` for `@` |
   | `DEFAULT_FROM_EMAIL` | `SkillSwap <no-reply@skillswap.in>` | An address your email provider has approved |

3. Start it.

   ```bash
   docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
   ```

   The database is migrated and the starter colleges, branches, skills and assessments are added before the site opens.

4. Create the first administrator. The command asks for a password.

   ```bash
   docker compose -f docker-compose.prod.yml --env-file .env.production exec api \
     python manage.py create_admin you@skillswap.in --name "Your Name"
   ```

5. Open the site, sign up as a student with a real email address, and check that the email arrives.

6. Log in as the administrator and check every college email domain under **Directory**. See [Before you launch](#before-you-launch).

To try the production setup on your own computer first, use the values at the bottom of `.env.production.example`. Then open http://localhost:8080.

## Services

| Service | What it does | Data it keeps |
|---|---|---|
| `web` | Caddy. HTTPS, the React app, profile pictures, and passing `/api` and `/ws` to the API | Certificates |
| `api` | Django with Gunicorn and Uvicorn, 3 processes | None |
| `worker` | Celery. Emails and match updates | None |
| `beat` | Celery schedule. Session reminders every 5 minutes, missed match updates every 15 minutes, daily clean-up | None. **Run only one** |
| `migrate` | Runs once at each start, then exits | None |
| `db` | PostgreSQL 16 | Volume `db` |
| `redis` | Cache, live messages, task queue | Volume `redis` |

Uploaded files are in the volumes `media` (profile pictures) and `private` (enrolment documents). The web server has no access to `private`.

## Updates

```bash
deploy/backup.sh /var/backups/skillswap
git pull
docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build
```

The site is unavailable for a few seconds while the API restarts. Open chats reconnect by themselves.

To go back, check out the previous version and run the last command again. If the update changed the database, restore the backup too.

## Backups

```bash
deploy/backup.sh /var/backups/skillswap                      # database and files, keeps 14 days
deploy/restore.sh db-20270101-020000.dump files-20270101-020000.tar.gz
```

Run the backup every night with cron, and copy the folder to another place. A backup on the same server does not protect against losing the server.

```
0 2 * * * cd /opt/skillswap && deploy/backup.sh /var/backups/skillswap
```

## Monitoring

- `GET /api/health/` answers 200 when PostgreSQL and Redis are reachable, and 503 otherwise. Point an uptime monitor at it.
- `docker compose … logs -f api worker` shows requests, errors and tasks.
- `docker compose … ps` shows the state of each service.

## Capacity

Measured on one 4-core machine running every service, with 14 students active at the same time without pause: 82 requests a second, no errors, half of them within 0.16 seconds and 95% within 0.33 seconds. The whole stack used about 700 MB of memory. Someone who is browsing makes a request every few seconds, so this suits a first campus.

When you outgrow one server:

1. Move PostgreSQL to a managed service and set `DATABASE_URL`.
2. Run more `api` and `worker` containers. They keep no data of their own.
3. Move uploads to S3-compatible storage with Django's storage setting, because several servers cannot share a local volume.

## Hosting the parts separately

The browser must see the app and the API on **one domain**, because login uses cookies. Any host works if it sends `/api/*` and `/ws/*` to the API with WebSocket support, and all other paths to the built app. Set `NUM_PROXIES` to the number of proxies in front of Django, or the rate limits will count the wrong address.

## Before you launch

- [ ] Check the email domain of every college. The starter list was written from general knowledge. A wrong domain would verify the wrong people.
- [ ] Review the 64 starter assessment questions with someone who knows each subject.
- [ ] Publish a privacy policy and terms. The app stores personal data of students in India, so ask a lawyer about the Digital Personal Data Protection Act. These pages are not part of this project.
- [ ] Set SPF, DKIM and DMARC for your email domain, so that messages do not land in spam.
- [ ] Restore a backup once, on another machine.
- [ ] Set up an uptime monitor.

## Problems

| Symptom | Cause |
|---|---|
| `Set SECRET_KEY to a random value` in the logs | `SECRET_KEY` is shorter than 50 characters |
| Certificate error in the browser | The domain does not point to this server yet, or port 80 is closed. See `docker compose … logs web` |
| Login fails with "CSRF" | `FRONTEND_URL` is not exactly the address in the browser |
| Chat stays on "Reconnecting" | A proxy in front of the server does not pass WebSockets, or `FRONTEND_URL` is wrong |
| No emails | See `docker compose … logs worker` |
