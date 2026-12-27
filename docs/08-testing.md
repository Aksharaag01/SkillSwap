# 8. Testing Strategy

| Level | Tool | What it covers |
|---|---|---|
| Unit | pytest | Match scoring, reputation formula, trust labels, validators |
| API and integration | pytest-django on real PostgreSQL | Every endpoint group: success, validation, permission and state-transition cases |
| Real-time | Channels `WebsocketCommunicator` | Socket authentication, delivery, membership checks, rate limit |
| Frontend unit | Vitest, Testing Library | Form validation, shared components, formatting, error handling |
| End to end | Playwright on the full stack | The complete two-student journey and the admin journey |
| Security | Permission tests, Bandit, pip-audit, npm audit, `check --deploy` | Cross-user access, unsafe code, known vulnerabilities |
| Performance | Query-count tests, seeded load check | N+1 queries, matching time at campus scale |

## Rules

- Tests run against PostgreSQL, because constraints such as "one pending request per pair" live in the database.
- Every state machine is tested for the wrong actor and the wrong state, as well as the success path.
- A feature is reported as complete only after a test or a browser check has exercised it.

## Commands

```bash
cd backend  && pytest -n auto         # backend tests
cd backend  && ruff check .           # lint
cd frontend && npm run typecheck && npm test && npm run build
cd frontend && npx playwright install chromium && npm run e2e   # needs PostgreSQL and Redis running
```
