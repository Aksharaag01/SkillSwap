# 14. Security and Privacy

## Protection in place

| Risk | Protection |
|---|---|
| Stolen passwords | Argon2 hashing, at least 10 characters, common passwords refused |
| Password guessing | Limits for each account and for each address. See [rate limits](06-api.md#rate-limits) |
| Stolen login tokens | The session is in an HttpOnly, Secure cookie that JavaScript cannot read. A password change ends all other sessions |
| Finding out who has an account | Login and password reset give the same answer for known and unknown emails |
| Forged requests (CSRF) | Token on every write, SameSite cookies, origin check on WebSockets |
| Script injection (XSS) | React escapes all text. A Content-Security-Policy allows scripts only from the site itself. Links must start with `http://` or `https://` |
| SQL injection | Django ORM only |
| Reading other people's data | Each query starts from what this person may see. Hidden items answer 404, not 403 |
| Harmful uploads | The type is decided from the content. Pictures are re-encoded, which removes location data. Size limits |
| Fake proof | See [Reputation](11-reputation.md#protection-against-abuse) |
| Harassment | Block, report, suspend. Chat works only between connected people |
| Administrator mistakes | Every admin action is in an activity log that cannot be edited in the app |

## Who can see what

| Information | Visible to |
|---|---|
| Email address | The person and platform administrators |
| Weekly availability | The person. Others see only shared hours |
| Profile | Logged-in students with a confirmed email, if the person allows it |
| Portfolio | Chosen by the person: anyone, logged-in students (default), or nobody |
| Enrolment documents | The person who decides on them. They are never on a public address |
| Messages | The people in the conversation |

Deleting an account removes the profile, email address, picture and documents. Finished projects, sent messages and reviews stay for the other people under the name "Former member".

## Check results, 27 December 2026

| Check | Result |
|---|---|
| Permission tests | Pass, part of the 142 backend tests |
| Bandit | No medium or high findings |
| npm audit | No known vulnerabilities |
| pip-audit | One finding: CVE-2026-137940 in Pillow 13.0.0, with no fixed version yet. It affects `ImageMath`, which this project does not use. Uploads accept only JPEG, PNG and WebP |
| `manage.py check --deploy` | Two warnings, both about HSTS for subdomains. Turn it on with `SECURE_HSTS_INCLUDE_SUBDOMAINS=true` only when every subdomain uses HTTPS |
| Forged address headers | Do not get around the rate limits |

An outside penetration test has not been done. Plan one before a large launch.

## Known limits

- Ownership of a linked GitHub repository is not checked. The portfolio says that the student added the link.
- There is no two-factor login. For administrators it is the first thing to add.
- Assessments are not supervised. The label says "Assessment-verified", not "Certified".
- Messages are encrypted on the way and not end to end. An administrator sees reported content, not whole chats.

## If something goes wrong

1. Suspend the account under **Users**. The person is locked out at once.
2. If secrets may have leaked, change `SECRET_KEY`, the database password and the email password, then restart. Change the database password inside PostgreSQL too: `ALTER USER skillswap PASSWORD '…'`.
3. Check **Activity** and the server logs.
