# 4. Database Design

PostgreSQL 16. Every table has a UUID primary key, `created_at` and `updated_at`. All timestamps are UTC.

## Accounts, institutions and profiles

```mermaid
erDiagram
  USER ||--o| STUDENT_PROFILE : has
  USER ||--o{ BLOCK : blocks
  USER ||--o{ INSTITUTION_ADMIN : manages
  INSTITUTION ||--o{ INSTITUTION_DOMAIN : owns
  INSTITUTION ||--o{ INSTITUTION_ADMIN : has
  INSTITUTION ||--o{ STUDENT_PROFILE : enrols
  DEPARTMENT ||--o{ STUDENT_PROFILE : groups
  STUDENT_PROFILE ||--o{ AVAILABILITY : offers
  STUDENT_PROFILE }o--o{ INTEREST : follows
  STUDENT_PROFILE ||--o{ VERIFICATION_REQUEST : submits
  USER {
    uuid id PK
    string email UK
    string full_name
    string role
    bool is_active
    datetime email_verified_at
    datetime last_seen_at
  }
  STUDENT_PROFILE {
    uuid id PK
    uuid user_id FK
    string handle UK
    uuid institution_id FK
    uuid department_id FK
    int academic_year
    string college_email
    datetime college_verified_at
    string[] goals
    string collaboration_mode
    string commitment
    bool is_discoverable
    decimal reputation_score
  }
  AVAILABILITY {
    int weekday
    time start_time
    time end_time
  }
  VERIFICATION_REQUEST {
    string status
    file document
    uuid reviewed_by FK
  }
```

## Skills and matching

```mermaid
erDiagram
  SKILL_CATEGORY ||--o{ SKILL : contains
  SKILL ||--o{ STUDENT_SKILL : listed_as
  STUDENT_PROFILE ||--o{ STUDENT_SKILL : has
  STUDENT_SKILL ||--o{ SKILL_ENDORSEMENT : receives
  SKILL ||--o{ ASSESSMENT_QUESTION : tests
  SKILL ||--o{ ASSESSMENT_ATTEMPT : measured_by
  STUDENT_PROFILE ||--o{ ASSESSMENT_ATTEMPT : takes
  STUDENT_PROFILE ||--o{ MATCH : "is matched to"
  STUDENT_SKILL {
    string kind "OFFERED or WANTED"
    int proficiency "1 to 4"
    string description
    string evidence_url
  }
  MATCH {
    uuid student_id FK
    uuid candidate_id FK
    decimal score
    decimal skill_score
    decimal goal_score
    decimal availability_score
    decimal preference_score
    json reasons
  }
```

## Collaboration, sessions and messaging

```mermaid
erDiagram
  USER ||--o{ COLLABORATION_REQUEST : sends
  USER ||--o{ COLLABORATION_REQUEST : receives
  USER ||--o{ LEARNING_SESSION : organises
  USER ||--o{ LEARNING_SESSION : partners
  SKILL ||--o{ LEARNING_SESSION : covers
  CONVERSATION ||--|{ CONVERSATION_MEMBER : has
  USER ||--o{ CONVERSATION_MEMBER : joins
  CONVERSATION ||--o{ MESSAGE : contains
  USER ||--o{ MESSAGE : writes
  LEARNING_SESSION ||--o{ REVIEW : "reviewed in"
  PROJECT ||--o{ REVIEW : "reviewed in"
  USER ||--o{ REVIEW : writes
  USER ||--o{ REVIEW : receives
  COLLABORATION_REQUEST {
    string kind
    string status "PENDING ACCEPTED REJECTED CANCELLED"
    string message
  }
  LEARNING_SESSION {
    datetime starts_at
    datetime ends_at
    string status
    uuid awaiting_response_from FK
    datetime organizer_confirmed_at
    datetime partner_confirmed_at
  }
  CONVERSATION_MEMBER {
    datetime last_read_at
  }
```

## Projects and portfolio

```mermaid
erDiagram
  USER ||--o{ PROJECT : owns
  PROJECT ||--o{ PROJECT_SKILL : needs
  SKILL ||--o{ PROJECT_SKILL : required_by
  PROJECT ||--|{ PROJECT_MEMBER : has
  USER ||--o{ PROJECT_MEMBER : "is member"
  PROJECT ||--o{ PROJECT_INVITATION : receives
  PROJECT ||--o{ PROJECT_MILESTONE : tracks
  PROJECT ||--o{ CONTRIBUTION : records
  USER ||--o{ CONTRIBUTION : logs
  CONTRIBUTION }o--o{ SKILL : demonstrates
  STUDENT_PROFILE ||--|| PORTFOLIO : publishes
  PORTFOLIO ||--o{ PORTFOLIO_REPOSITORY : lists
  STUDENT_PROFILE ||--o{ ACHIEVEMENT : claims
  COMPANY ||--o{ OPPORTUNITY : posts
  OPPORTUNITY }o--o{ SKILL : needs
  PROJECT {
    string title
    string category
    string status
    int team_size
    date deadline
  }
  PROJECT_INVITATION {
    string kind "INVITE or JOIN_REQUEST"
    string status
  }
  CONTRIBUTION {
    string title
    uuid confirmed_by FK
    datetime confirmed_at
  }
```

## Operations

`Notification` (per user), `Report` (reporter, reported user, target), `AuditLog` (actor, action, target, changes), `ActivityDay` (one row per user per active day, for retention) and `PlatformSettings` (one row).

## Integrity rules enforced by the database

| Rule | Constraint |
|---|---|
| One account per email | Unique, stored in lower case |
| A skill is offered once and wanted once per student | Unique `(student, skill, kind)` |
| One pending request between two people, in either direction | Partial unique index on `LEAST/GREATEST(sender, recipient)` where status is `PENDING` |
| No self-requests, self-blocks or self-reviews | Check constraints |
| One match row per pair and direction | Unique `(student, candidate)` |
| One pending invitation per person and project | Partial unique index |
| One membership per person and project | Unique `(project, user)` |
| A session ends after it starts | Check constraint |
| One review per person, per session or project | Partial unique indexes |
| A review belongs to a session or a project, not both | Check constraint |

## Deletion behaviour

| Parent removed | Effect | Reason |
|---|---|---|
| Student deletes account | The user row is **anonymised**, not deleted. Profile, skills, availability and portfolio are removed | Other people's chats, sessions and projects stay intact |
| Skill in use | Blocked (`PROTECT`). It can be deactivated | Protects student data |
| Institution or department in use | Blocked (`PROTECT`) | Same |
| Project | Its skills, members, milestones and invitations are removed (`CASCADE`). Completed projects cannot be deleted | Completed work is evidence |
| Admin who reviewed something | Reference becomes empty (`SET NULL`) | Keeps the decision record |

## Deliberate denormalisation

`StudentProfile.reputation_score` and the `Match` table are caches. Each has exactly one function that writes it and can be rebuilt from source tables at any time.
