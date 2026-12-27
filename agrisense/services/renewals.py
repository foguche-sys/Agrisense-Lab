"""Plans and trials ending soon, and the reminder emails (60, 30, 14, 7 and 1 days before; each sent once)."""
from datetime import date

from ..db import new_id, now

STEPS = (60, 30, 14, 7, 1)


def upcoming(d, days=60, past=30):
    """Latest subscription per client that ends within `days` (or ended in the last `past` days), soonest first."""
    today = date.fromisoformat(now()[:10])
    out = []
    for r in d.q("""SELECT su.*, o.name AS client, o.id AS org_id, o.suspended_at, p.name AS plan FROM subscriptions su
                    JOIN orgs o ON o.id = su.org_id JOIN plans p ON p.id = su.plan_id
                    WHERE o.kind = 'client' AND su.renews_on IS NOT NULL AND su.status != 'cancelled'
                    AND su.created_at = (SELECT MAX(s2.created_at) FROM subscriptions s2 WHERE s2.org_id = su.org_id)"""):
        try:
            left = (date.fromisoformat(r["renews_on"][:10]) - today).days
        except ValueError:
            continue
        if -past <= left <= days:
            r = dict(r, left=left)
            r["sent"] = [x["days"] for x in d.q("SELECT days FROM renewal_reminders WHERE subscription_id = ? ORDER BY days DESC", r["id"])]
            out.append(r)
    return sorted(out, key=lambda x: x["left"])


def _text(r):
    what = "free trial" if r["status"] == "trial" else f"{r['plan']} plan"
    when = "today" if r["left"] == 0 else f"in {r['left']} days, on {r['renews_on'][:10]}" if r["left"] > 0 else f"{-r['left']} days ago"
    return (f"Hello,\n\nYour AgriSense Lab {what} for {r['client']} ends {when}.\n\n"
            "To keep your classes, lessons, dashboards and sensor readings running without a break, reply to this email "
            "or ask us for a renewal quote (a purchase order works). Nothing is deleted when a plan ends.\n\nThank you,\nAgriSense Hub")


def send_one(d, r, days_label):
    from . import mailer
    subject = f"AgriSense Lab: your {'trial' if r['status'] == 'trial' else 'plan'} ends {'soon' if r['left'] > 0 else 'now'}"
    sent = 0
    for e in mailer.client_contacts(d, r["org_id"]):
        mailer.send(d, e, subject, _text(r), kind="renewal")
        sent += 1
    d.insert("renewal_reminders", id=new_id("rr"), subscription_id=r["id"], days=days_label, sent_at=now())
    return sent


def send_due(d):
    """Called by housekeeping: send each step's reminder once. Owners get a copy of the day's list."""
    from . import mailer
    done = []
    for r in upcoming(d, days=60, past=0):
        if r["suspended_at"]:
            continue
        fits = [s for s in STEPS if r["left"] <= s]
        if not fits:
            continue
        step = min(fits)                       # e.g. 25 days left -> the 30-day reminder
        if step in r["sent"] or any(0 < x < step for x in r["sent"]):
            continue
        send_one(d, r, step)
        done.append(f"{r['client']}: {r['plan']} ends {r['renews_on'][:10]} ({r['left']} days)")
    if done:
        mailer.alert_owners(d, f"{len(done)} renewal reminder(s) sent", "Sent to the clients' admins today:\n\n" + "\n".join(done))
    return done
