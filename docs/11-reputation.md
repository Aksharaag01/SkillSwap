# 11. Reputation and Trust Labels

## Score

The score is 0 to 100. Every student can see how each point was earned on **My profile**.

| Part | Points | Full points at | What counts |
|---|---|---|---|
| Completed sessions | 30 | 10 sessions | Both people confirmed. At most 3 for each partner |
| Completed team projects | 25 | 4 projects | At least two members and one finished milestone |
| Peer feedback | 20 | 5 reviewers | Number of reviewers × average rating. Each reviewer counts once |
| Confirmed contributions | 15 | 12 contributions | Confirmed by a teammate. At most 5 for each project |
| Verified achievements | 10 | 4 items | Passed assessments, verified achievements, verified college |

Every part grows in a straight line up to its limit. Feedback uses `points × (average − 1) / 4`, so an average of 1 star gives nothing and 5 stars gives everything.

**Example.** Six sessions with three partners (18), one project (6.2), three reviewers with an average of 4.5 (10.5), four contributions (5), college and one assessment (5) make **44.7**.

The formula is in one function, `breakdown()` in `backend/apps/reputation/services.py`. The score saved on the profile is only a copy for sorting.

## Protection against abuse

- Sessions need confirmation from both people.
- Feedback is possible only after completed work together, and once for each session or project.
- Repeated work with one person stops adding points.
- Nobody can review themselves, endorse themselves, or confirm their own contribution.
- The **Reports** page shows administrators patterns to look at:

| Pattern | Shown when |
|---|---|
| Many reports | 2 different people have open reports about someone |
| Unwanted requests | 15 or more requests in 7 days, and at least 70% declined |
| Session burst | One pair confirms 3 or more sessions on one day |
| Review exchange | Two people give each other 3 or more perfect reviews in 90 days |

Nothing is punished automatically. A person decides.

## Trust labels on skills

| Label | How it is earned |
|---|---|
| Self-reported | The student added the skill. This is always the starting point |
| Peer-endorsed | Someone who completed a session or project with the student endorsed the skill |
| Assessment-verified | The student passed the assessment: 5 questions, 10 minutes, 80% to pass, one try a day |
| Evidence-backed | The skill was used in a contribution that a teammate confirmed, in a completed project |

Labels are worked out from the records each time they are shown. Nobody can set one, and removing the evidence removes the label.
