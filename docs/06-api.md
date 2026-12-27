# 6. API Specification

Base path: `/api/v1`. In development, interactive documentation is generated from the code at `/api/docs/`. It is switched off in production. The OpenAPI file is saved as [openapi.yaml](openapi.yaml).

## Conventions

- **Authentication:** session cookie. Call `GET /auth/csrf/` once, then send the `csrftoken` cookie value in the `X-CSRFToken` header on every write.
- **Lists:** `?page=` and `?page_size=` (maximum 100). Response: `{count, page, total_pages, results}`.
- **Errors:** every error has one shape.

```json
{"error": {"code": "duplicate_request", "message": "You already have a pending request with this student.", "fields": {}}}
```

| Status | Meaning |
|---|---|
| 400 | Invalid input. See `fields` |
| 401 / 403 | Not logged in / not allowed |
| 404 | Not found, or hidden from you |
| 409 | The action conflicts with the current state |
| 429 | Rate limit reached |

## Endpoints

Access: **P** public, **U** logged in, **V** student with a verified email, **A** platform admin, **C** college admin (own campus only).

### Authentication `/auth`
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/csrf/` | P | Set the CSRF cookie |
| POST | `/register/` | P | Create an account and log in |
| POST | `/login/`, `/logout/` | P / U | Start or end a session |
| GET | `/me/` | U | Current user and profile completion |
| POST | `/verify-email/` | P | Confirm with a token |
| POST | `/verify-email/resend/` | U | Send a new link |
| POST | `/password/forgot/`, `/password/reset/` | P | Reset by email |
| POST | `/password/change/` | U | Change password, end other sessions |
| POST | `/account/delete/` | U | Anonymise the account |
| GET, POST, DELETE | `/blocks/`, `/blocks/{user_id}/` | U | Blocked people |

### Directory and profile
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/institutions/`, `/departments/`, `/interests/` | P | Reference lists |
| GET | `/skill-categories/`, `/skills/` | P | Skill directory |
| GET, PATCH | `/profile/` | U | Own profile |
| POST, DELETE | `/profile/avatar/` | U | Profile picture |
| PUT | `/profile/availability/` | U | Replace weekly availability |
| POST | `/profile/complete-onboarding/` | U | Finish onboarding |
| POST | `/profile/college-email/`, `/profile/college-email/confirm/` | U / P | Verify a college email |
| GET, POST | `/profile/verification/` | U | Submit proof of enrolment |
| GET, POST, PATCH, DELETE | `/profile/skills/`, `/profile/skills/{id}/` | U | Own skills |
| GET, POST, PUT | `/assessments/{skill_id}/` | V | See the rules and last result, start, submit |

### Students, matching and requests
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/students/` | V | Search. Filters: `q`, `skill`, `wants`, `level`, `college`, `department`, `sort` |
| GET | `/students/sections/` | V | Discovery sections |
| GET | `/students/{handle}/` | V | Student profile |
| GET | `/matches/learning/` | V | Ranked learning matches. Same filters as `/students/`, plus `reciprocal=true` |
| GET | `/matches/opportunities/` | V | Recommended projects and opportunities |
| GET, POST | `/requests/` | V | List and send |
| GET | `/connections/` | V | People you are connected to |
| POST | `/requests/{id}/accept/`, `reject/`, `cancel/` | V | Respond |

### Projects
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET, POST | `/projects/` | V | Browse, publish |
| GET, PATCH, DELETE | `/projects/{id}/` | V | Details, edit, delete (lead) |
| POST | `/projects/{id}/status/` | V | Change status (lead) |
| POST | `/projects/{id}/join/`, `invite/`, `leave/` | V | Membership |
| GET | `/projects/{id}/invitations/` | V | Requests and invitations (lead) |
| GET | `/projects/{id}/suggestions/` | V | Suggested teammates (lead) |
| PATCH, DELETE | `/projects/{id}/members/{member_id}/` | V | Role, removal (lead) |
| GET, POST, PATCH, DELETE | `/projects/{id}/milestones/` | V | Milestones (members) |
| GET, POST, DELETE | `/projects/{id}/contributions/` | V | Contributions (members) |
| POST | `/projects/{id}/contributions/{cid}/confirm/` | V | Confirm a teammate's work |
| GET | `/project-invitations/` | V | My invitations and join requests |
| POST | `/project-invitations/{id}/accept/`, `reject/`, `cancel/` | V | Respond |

### Messaging, sessions, reviews
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET, POST | `/conversations/` | V | List, open a conversation |
| GET | `/conversations/{id}/`, `/conversations/unread-count/` | V | One conversation, unread total |
| GET, POST | `/conversations/{id}/messages/` | V | History (`{results, next_cursor}`), send |
| POST | `/conversations/{id}/read/` | V | Mark as read |
| GET, POST | `/sessions/` | V | List, propose |
| POST | `/sessions/{id}/accept/`, `reject/`, `reschedule/`, `cancel/`, `confirm/` | V | Lifecycle |
| GET, POST | `/reviews/`, `/reviews/pending/` | V | Give feedback, see what is due |

### Portfolio, notifications, opportunities
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/portfolios/{handle}/` | P* | View, subject to its visibility setting |
| GET, PATCH | `/portfolio/` | U | Own settings |
| CRUD | `/portfolio/repositories/`, `/portfolio/achievements/` | U | Items |
| POST | `/portfolio/achievements/{id}/request-review/` | U | Ask an administrator to verify |
| GET | `/reputation/` | U | Own score with breakdown |
| GET | `/notifications/`, `/notifications/unread-count/` | U | List, count |
| POST | `/notifications/{id}/read/`, `/notifications/read-all/` | U | Mark as read |
| GET | `/opportunities/` | V | Published opportunities |
| POST | `/reports/` | U | Report a person or content |
| GET | `/settings/public/` | P | Announcement, and whether sign-up is open |

### Administration `/admin`
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/dashboard/`, `/metrics/` | A | Aggregated figures, North Star |
| GET, PATCH | `/users/`, `/users/{id}/` | A | Search, suspend, restore |
| GET, POST | `/reports/`, `/reports/{id}/resolve/` | A | Moderation |
| GET, POST | `/verifications/`, `/verifications/{id}/document/`, `/verifications/{id}/decide/` | A, C | Enrolment proof |
| GET, POST | `/achievements/`, `/achievements/{id}/decide/` | A | Achievement proof |
| CRUD | `/institutions/`, `/skills/`, `/companies/`, `/opportunities/` | A | Directory |
| GET | `/suspicious/`, `/audit-log/` | A | Risk signals, admin history |
| GET, PATCH | `/settings/` | A | Platform configuration |

## WebSocket protocol

Connect to `/ws/` with the session cookie. Messages are JSON with a `type`.

| Direction | Type | Payload |
|---|---|---|
| Client → server | `message.send` | `conversation`, `body`, `client_id` |
| Client → server | `conversation.read` | `conversation` |
| Client → server | `typing` | `conversation` |
| Client → server | `ping` | none. The server answers `pong` |
| Server → client | `ready` | sent once after connecting |
| Server → client | `message.new` | `message`, `client_id` |
| Server → client | `conversation.read` | `conversation`, `user`, `last_read_at` |
| Server → client | `typing` | `conversation`, `user` |
| Server → client | `notification.new` | `notification`, `unread_count` |
| Server → client | `error` | `code`, `message`, `client_id` |

Limits: 4,000 characters per message, 20 messages per 10 seconds. The server closes the connection with code 4401 when nobody is logged in.

## Rate limits

| What | Limit | Counted per |
|---|---|---|
| Log in | 10 a minute | Address and account |
| Log in, password reset, all accounts together | 100 a minute | Address |
| Sign up | 200 an hour | Address |
| Emails (verification, password reset) | 5 an hour | Account |
| Requests and invitations | 60 an hour | Person |
| Assessments, reports | 20 an hour | Person |
| Uploads | 30 an hour | Person |
| Everything else | 600 a minute | Person, or address for visitors |

A college often shares one internet address, so the limits per address are wide on purpose.
