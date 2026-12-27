# 2. MVP Feature Breakdown

**In V1** means built, connected to the backend and tested. **Prepared** means the data model or role exists, with no user interface yet. **Later** means out of scope for now.

| Area | In V1 | Prepared | Later |
|---|---|---|---|
| Accounts | Register, login, logout, email verification, password reset and change, account deletion | Company and college admin roles | Social login, two-factor login |
| Onboarding | College, branch, year, bio, interests, links, skills, goals, availability, preferences | | |
| Skills | Directory, offered/wanted, levels, evidence link, assessments, trust labels | | Proctored assessments |
| Matching | Learning, project team and opportunity matches, explanations, filters | | AI recommendations |
| Discovery | Five sections, search, filters | | |
| Requests | Full lifecycle and history | | |
| Projects | Marketplace, join requests, invitations, roles, milestones, contributions, teammate suggestions | | Paid projects |
| Messaging | Real-time 1:1, read state, typing, unread counts | Conversations support more than two members | Group chat, attachments |
| Sessions | Full lifecycle, conflict checks, reminders | | Calendar sync, video |
| Portfolio | Public page, visibility, repositories, achievements | | GitHub API import |
| Reputation | Five-part score with breakdown, abuse detection | | |
| Admin | All dashboard metrics, moderation, verification, audit log, configuration | Campus-scoped permissions | College portal |
| Opportunities | Student listing and matching, managed by platform admins | Company and Opportunity models | Company portal, applications, sponsored challenges |
| Monetisation | None. Peer learning is free | | Subscriptions, premium |

## MVP boundary

The MVP is complete when two students who have never met can do the following with no manual step: register, verify, match on complementary skills, connect, chat, complete a session, build a project together, review each other, and share a public portfolio that shows the evidence.

The end-to-end test in `frontend/e2e` covers this journey.
