# 16. Administrator Guide

Administrators are created on the server, never by signing up:

```bash
python manage.py create_admin you@example.com --name "Your Name"
```

Log in on the normal login page. You arrive on **Overview**.

![Overview](images/admin.png)

| Page | What you do there |
|---|---|
| Overview | See the North Star metric, activity, colleges and skills. Definitions are in [Metrics](12-metrics.md) |
| Users | Find an account. Suspend or restore it, with a reason that the person will see |
| Reports | Decide on reports: dismiss, warn, remove the content, or suspend. The page also shows [suspicious patterns](11-reputation.md#protection-against-abuse) |
| Verification | Check proof of enrolment and achievements. Approve or decline |
| Directory | Colleges, their email domains, and skills |
| Opportunities | Companies and their listings. Students see a listing when it is published and not past its closing date |
| Activity | Every action by every administrator |
| Settings | Open or close sign-up. Show an announcement at the top of every page |

## Daily routine

The menu shows a number beside **Reports** and **Verification** when something is waiting. Start there.

**Proof of enrolment.** Compare the name, college and date with the profile. Decline if any of them is missing, and say what to upload instead. The student sees your reason.

**Achievements.** Open the link and check that it names the student. An approved achievement adds to their reputation.

**Reports.** Look at the reported content and at earlier reports. A warning is enough for most first cases. Suspend for harassment, threats or impersonation. A suspended person is locked out at once and hidden from everyone.

**Suspicious patterns.** They are hints, not proof. Two close friends can look like a fake pair.

## Take care with

- **College email domains.** Everyone with a confirmed address on a domain is verified for that college without a check. Add only domains that the college gives to its students and staff.
- **Turning off a skill.** Students keep it on their profile, but nobody can add it any more.

## College administrators

`create_admin someone@college.ac.in --college "Exact College Name"` creates an account that sees only the verification queue of that college. The full college portal comes later.
