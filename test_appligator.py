"""Run: python test_appligator.py  (no network, no API key needed)"""
import os
from datetime import datetime

os.environ["APPLIGATOR_DB"] = ":memory:"
import appligator as a

# email guessing
assert a.guess_email("Ananya Rao", "www.Stripe.com") == "ananya.rao@stripe.com"
assert a.guess_email("José María López", "acme.io") == "jose.lopez@acme.io"
assert a.guess_email("Cher", "acme.io") == "cher@acme.io"
assert a.guess_email("Ananya Rao", "") == ""

# send window: Mon-Fri, 9:00-17:59
mon_10, mon_18, sat_10 = datetime(2026, 12, 14, 10), datetime(2026, 12, 14, 18), datetime(2026, 12, 19, 10)
assert a.in_window(mon_10, [0, 1, 2, 3, 4], [9, 18])
assert not a.in_window(mon_18, [0, 1, 2, 3, 4], [9, 18])
assert not a.in_window(sat_10, [0, 1, 2, 3, 4], [9, 18])

# follow-ups: 3 days after the first message, then 7 days after the follow-up, then stop
day = 86400
c = {"status": "active", "step": 1, "last_sent": 0}
assert not a.followup_due(c, [3, 7], 3 * day - 1)
assert a.followup_due(c, [3, 7], 3 * day)
assert a.followup_due({**c, "step": 2}, [3, 7], 7 * day)
assert not a.followup_due({**c, "step": 3}, [3, 7], 99 * day)
assert not a.followup_due({**c, "status": "replied"}, [3, 7], 99 * day)

# daily job cap
assert a.cap_allows(5, {1, 2, 3}, 4)
assert not a.cap_allows(5, {1, 2, 3, 4}, 4)
assert a.cap_allows(2, {1, 2, 3, 4}, 4)  # already-started job keeps going

# reply cleanup drops quoted history
reply = "Sure, happy to refer you.\nSend your resume.\n\nOn Mon, 14 Dec 2026 at 10:00, Me <me@x.com> wrote:\n> Hi Ananya"
assert a.clean_reply(reply) == "Sure, happy to refer you.\nSend your resume."

# job intake: guessed email, explicit email, validation
a.save_profile({"name": "Test", "resume": "Python, 5 years", "followup_days": ["2"]})
assert a.profile()["followup_days"] == [2]
a.draft_async = lambda cid, kind: None  # no Claude calls in tests
a.add_job({"company": "Stripe", "role": "SWE", "domain": "stripe.com",
           "contacts": "Ananya Rao, Senior Engineer\nRahul Khanna, rahul@stripe.com, Lead Recruiter"})
rows = a.q("SELECT name, title, email, email_guessed FROM contacts ORDER BY id")
assert rows == [{"name": "Ananya Rao", "title": "Senior Engineer", "email": "ananya.rao@stripe.com", "email_guessed": 1},
                {"name": "Rahul Khanna", "title": "Lead Recruiter", "email": "rahul@stripe.com", "email_guessed": 0}], rows
try:
    a.add_job({"company": "X", "role": "Y", "contacts": "No Domain Person"})
    raise AssertionError("should need an email or domain")
except ValueError:
    pass

print("all checks passed")
