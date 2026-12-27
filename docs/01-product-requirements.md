# 1. Product Requirements Document

**Product:** SkillSwap. *Learn Together. Build Together. Get Discovered.*

## Problem

Students learn skills in isolation and then have no credible way to show what they can do. Finding a peer who can teach something, or a teammate with the missing skill, depends on who you already know. A CV lists claims, and nobody can check them.

## Vision

A student-powered learning, collaboration and talent network. It starts on one campus and expands to universities across India.

`DISCOVER → MATCH → COLLABORATE → BUILD → VERIFY → GET DISCOVERED`

## Differentiator: the Proof-to-Opportunity Engine

Every skill on SkillSwap carries the evidence behind it. A skill starts as **self-reported** and can earn stronger labels only through recorded activity:

| Label | How it is earned | Who can grant it |
|---|---|---|
| Self-reported | The student adds the skill | The student |
| Peer-endorsed | Someone who completed a session or project with the student endorses it in a review | A verified collaborator |
| Assessment-verified | The student passes a server-graded skill assessment | The system |
| Evidence-backed | The skill is used in a contribution that a teammate confirmed, on a completed project | A teammate |

The interface never shows a self-reported skill as verified.

## Users

| Role | Goal | V1 scope |
|---|---|---|
| Student | Learn, teach, find teammates, build a credible portfolio | Full |
| Platform administrator | Keep the network healthy and trustworthy | Full |
| College administrator | Verify students, monitor their campus | Role, data model and a campus-scoped verification queue. Portal later |
| Company | Find talent by demonstrated work | Role and data models. Opportunities are published by platform admins in V1. Portal later |

## Functional requirements

| # | Module | Requirement summary |
|---|---|---|
| 1 | Authentication and onboarding | Register, log in, log out, reset password, verify email, choose college/branch/year, guided profile completion |
| 2 | Skills | Central directory; offered and wanted skills with level, description and evidence link; no duplicates; assessments |
| 3 | Matching | Learning, project-team and opportunity matching with an explainable 0–100 score |
| 4 | Discovery | Recommended students, experts, partners, teammates, recently active; search and filters |
| 5 | Requests | Send, accept, reject, cancel, history; one pending request per pair |
| 6 | Projects | Publish, browse, join, invite, manage members, roles, milestones, contributions, teammate suggestions |
| 7 | Messaging | One-to-one real-time chat, history, read state, unread counts |
| 8 | Sessions | Propose, accept, reject, reschedule, cancel, confirm completion; no time conflicts |
| 9 | Portfolio | Skills with trust labels, projects, repositories, contributions, feedback, achievements, visibility |
| 10 | Reputation | Transparent 0–100 score from five components; anti-abuse rules |
| 11 | Notifications | In-app, real-time, read/unread; email for important ones |
| 12 | Admin | Dashboard, users, reports, verification, directory, opportunities, configuration, audit log, suspicious activity |

## Non-functional requirements

- **Security:** Argon2 password hashing, HttpOnly session cookies, CSRF protection, object-level permissions, rate limits, validated uploads.
- **Privacy:** email addresses are never returned to other students. Portfolio and discovery visibility are controlled by the student.
- **Performance:** list endpoints are paginated and avoid N+1 queries. Match lists are read from a precomputed table.
- **Reliability:** state changes run in transactions, and uniqueness rules are enforced by the database as well as by code.
- **Accessibility:** keyboard navigable, labelled controls, visible focus, AA contrast in both themes.

## North Star Metric

**Monthly Successful Collaborations (MSC):** in a calendar month, the number of learning sessions that *both* participants confirmed, plus the number of projects completed by a team of two or more with at least one finished milestone.

Registrations are tracked but are not a success measure.

## Assumptions made where the brief was open

| # | Assumption | Reason |
|---|---|---|
| A1 | The level on a *wanted* skill means "the level I want to reach" | It lets us check whether a teacher is strong enough |
| A2 | Weekly availability and session times are shown in India Standard Time | The launch market is India. Times are stored in UTC |
| A3 | Two students can chat only after an accepted request or when they share a project | It prevents unsolicited messages |
| A4 | A college is verified automatically when the confirmed email domain belongs to that college. Otherwise the student uploads proof and an admin reviews it | Many Indian colleges do not issue student email |
| A5 | A session counts as completed only when both people confirm it | A one-sided claim would make the North Star and reputation easy to fake |
| A6 | Unverified accounts can log in and set up a profile, but cannot contact others or appear in discovery | It keeps throwaway accounts out |
| A7 | Reviews are allowed only between people who completed a session or project together | It removes the simplest fake review |
| A8 | Companies cannot self-register in V1 | The brief places the company portal after V1 |
