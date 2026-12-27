# Phase Reports

## Phase 1: Planning

- **Delivered:** documents 1 to 9 in this folder.
- **Tests:** not applicable.
- **Next:** database and backend.

## Phase 2: Database and backend

- **Files:** everything in `backend/`.
- **Features:** 16 Django apps, 39 models with constraints and indexes, session authentication, email verification, password reset, all REST endpoints, the WebSocket consumer, Celery tasks, starter directory (20 colleges, 80 skills, 64 assessment questions) and demo data.
- **Tests:** 141 backend tests passed at the end of this phase on PostgreSQL 16. Lint is clean.
- **Performance check:** with 3,000 students, refreshing one student's matches took 0.45 seconds on average. List pages answered in under 200 ms, with a fixed number of queries.
- **Known limitations:** search uses `ILIKE`, which is fine for tens of thousands of students. Add trigram indexes beyond that.
- **Run:** `cd backend && python manage.py migrate && python manage.py seed_directory && python manage.py runserver`
- **Next:** frontend foundation.

## Phase 3: Frontend foundation

- **Files:** `frontend/`, mainly `src/app`, `src/components`, `src/lib`, `src/styles`.
- **Features:** design system with dark and light themes, shared loading, empty and error states, route guards, API client with CSRF, one shared WebSocket, landing page, sign-up, login, password reset, email verification, onboarding in four steps.
- **Tests:** type check, lint and production build pass. 35 unit tests pass.
- **Known limitations:** English only.
- **Run:** `cd frontend && npm ci && npm run dev`
- **Next:** core features.

## Phase 4: Core features

- **Files:** pages for skills, assessments, discovery, matches, requests, projects, project workspace and opportunities.
- **Features:** all of them work with the real API. Nothing on a page is sample data, except the portfolio on the landing page, which is marked as an example.
- **Tests:** covered by the two-student browser test. Every page was also checked at 360 px, 390 px and 1280 px.
- **Known limitations:** a skill that is not in the directory must be added by an administrator.
- **Next:** advanced features.

## Phase 5: Advanced features

- **Files:** pages for messages, sessions, portfolio, public portfolio, notifications, profile and settings.
- **Features:** live chat with typing and read state, session calendar, feedback and endorsements, reputation with its full calculation, portfolio with privacy settings.
- **Tests:** one browser test takes two new students through sign-up, match, request, live chat, a session, a project, feedback and a public portfolio.
- **Bugs found and fixed by that test:** the chat page crashed in new Chrome versions, logging out could show an error page, and rate limits would have blocked a class that signs up from one college network.
- **Known limitations:** GitHub links are added by hand, and their ownership is not checked.
- **Next:** administration.

## Phase 6: Administration

- **Files:** `frontend/src/pages/admin`, `backend/apps/moderation`, `backend/apps/analytics`.
- **Features:** overview with the North Star metric, users, reports with suspicious patterns, verification, directory, opportunities, activity log, settings.
- **Tests:** a browser test covers enrolment proof, a report, suspension and restoring, a new skill, a new listing, an announcement and the activity log. Another covers password reset and account deletion.
- **Known limitations:** college administrators have only the verification queue. The company portal has data models only.
- **Next:** testing and deployment.

## Phase 7: Testing and deployment

- **Files:** Dockerfiles, `docker-compose.yml`, `docker-compose.prod.yml`, `frontend/Caddyfile`, `deploy/`, `.github/workflows/ci.yml`, documents 10 to 16, `README.md`.
- **Tests and results, 27 December 2026:**

| Check | Result |
|---|---|
| Backend tests | 142 passed |
| Frontend unit tests | 35 passed |
| Browser tests on the built app with a local API | 3 passed |
| The same browser tests on the production containers, with a real worker and mail server | 3 passed |
| Backup, deleting all data, restore | All data came back |
| HTTPS redirect and secure cookies | Checked with a local certificate |
| Load on the production containers | 82 requests a second, 95% within 0.33 seconds, no errors |
| Security checks | One finding that does not affect this project. See [Security](14-security.md#check-results-27-december-2026) |

- **Known limitations:** it has not run on a public server yet, so a real domain, a public certificate and a real email provider are untested. The CI file is untested until the code is on GitHub. Other limits are in [Security](14-security.md#known-limits).
- **Run:** `docker compose up --build`
- **Next:** the list in [Before you launch](10-deployment.md#before-you-launch), then a pilot on one campus.
