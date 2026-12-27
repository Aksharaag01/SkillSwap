# 13. Matching

`score = 40% skills + 25% goals + 20% availability + 15% preferences`

Each part is 0 to 100. The student sees every part and its reasons under **Why this score**. The code is in `backend/apps/matching/scoring.py`, which has no database access and is easy to test.

## Skills, 40%

1. **Level fit.** A teacher at or above the level you want gives 1. One level below gives 0.6, two levels 0.3, three levels 0.1.
2. **Coverage.** 70% for the best skill, and 30% for how many of your wanted skills the person covers. One strong fit is worth more than several weak ones.
3. **Both directions.** 65% for what they can teach you, 35% for what you can teach them. When both exist, the match says "You can teach each other".

## Goals, 25%

60% shared goals and 40% shared interests. "Learn" and "Teach" count as goals that fit each other.

## Availability, 20%

Shared free time in the weekly calendars. Three shared hours a week give the full score.

## Preferences, 15%

60% how you like to meet and 40% how much time you give. Meeting in person counts fully only at the same college.

## Missing information

A part with no information scores 50, and the reason says what is missing. An incomplete profile is neither rewarded nor hidden.

## Three kinds of match

| Kind | Compares | When it is worked out |
|---|---|---|
| Learning | Two students | After each profile change, and saved |
| Project team | The skills a project still needs with the skills students offer | When the lead opens suggestions |
| Opportunity | A student's skills with open projects and listings | When the page is opened |

Learning matches are saved because they must be filtered and sorted. With 3,000 students, updating one student's matches took 0.45 seconds on average. A profile change marks the saved list as out of date, and opening an outdated list updates it first, so results are right even when the worker is down.

Blocked people, hidden profiles, suspended accounts and accounts without a confirmed email never appear in any kind.

## Changing the formula

Change the constants at the top of `scoring.py`, update `tests/test_scoring.py`, then mark every list as out of date:

```bash
python manage.py shell -c "from apps.profiles.models import StudentProfile as P; P.objects.update(matches_stale=True)"
```
