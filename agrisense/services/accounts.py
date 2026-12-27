"""Owner / staff view of school accounts: account-level facts only (counts, dates, plan, devices, invoices).
No student names, work or readings: looking inside a school still needs the school's support grant."""
from datetime import datetime, timezone

from ..db import ago, now

ADULT_ROLES = ("teacher", "co_teacher", "substitute", "observer", "school_admin", "it")


def _days_since(ts):
    if not ts:
        return None
    try:
        t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - t).days
    except ValueError:
        return None


def _days_until(day):
    d = _days_since(day)
    return None if d is None else -d


def health(row):
    """(colour, [reasons]) from usage recency, devices, invoices, plan dates and paperwork.
    red: needs action now; yellow: watch; green: fine."""
    red, yellow = [], []
    if row.get("suspended_at"):
        return "red", [f"Suspended{': ' + row['suspended_reason'] if row.get('suspended_reason') else ''}"]
    idle = _days_since(row["last_active"])
    if not row["approved"]:
        yellow.append("Waiting for approval")
    if idle is None:
        (yellow if row["created_days"] is not None and row["created_days"] < 14 else red).append("No one has signed in yet")
    elif idle >= 14:
        red.append(f"No sign-ins for {idle} days")
    elif idle >= 7:
        yellow.append(f"No sign-ins for {idle} days")
    if row["devices_offline"]:
        yellow.append(f"{row['devices_offline']} device(s) offline")
    if row["overdue"]:
        red.append(f"{row['overdue']} invoice(s) past due")
    elif row["unpaid"]:
        yellow.append(f"{row['unpaid']} invoice(s) unpaid")
    left = _days_until(row["renews_on"])
    if left is not None:
        label = "Trial" if row["status"] == "trial" else "Plan"
        if left < 0:
            red.append(f"{label} ended {-left} days ago")
        elif left <= (14 if row["status"] == "trial" else 60):
            yellow.append(f"{label} ends in {left} days")
    if row["dpa"] not in ("signed", "countersigned"):
        yellow.append("Privacy agreement not signed")
    drop = row.get("usage_drop")
    if drop is not None and drop >= 50:
        yellow.append(f"Use down {drop}% in the last 2 weeks")
    contact = _days_since(row.get("last_contact"))
    if contact is None and (row["created_days"] or 0) >= 30:
        yellow.append("No contact logged")
    elif contact is not None and contact >= 90:
        yellow.append(f"No contact for {contact} days")
    return ("red" if red else "yellow" if yellow else "green"), red + yellow


def school_rows(d, org_id=None, q=None):
    sql = """SELECT s.id, s.name, s.city, s.state, s.created_at, o.id AS org_id, o.name AS org, o.client_type, o.approved, o.suspended_at, o.suspended_reason,
                (SELECT MAX(contact_on) FROM client_notes cn WHERE cn.org_id = o.id) AS last_contact,
                (SELECT p.name FROM subscriptions su JOIN plans p ON p.id = su.plan_id WHERE su.org_id = o.id ORDER BY su.created_at DESC LIMIT 1) AS plan,
                (SELECT su.status FROM subscriptions su WHERE su.org_id = o.id ORDER BY su.created_at DESC LIMIT 1) AS status,
                (SELECT su.renews_on FROM subscriptions su WHERE su.org_id = o.id ORDER BY su.created_at DESC LIMIT 1) AS renews_on,
                (SELECT status FROM privacy_agreements pa WHERE pa.org_id = o.id LIMIT 1) AS dpa
             FROM schools s JOIN orgs o ON o.id = s.org_id WHERE o.kind = 'client'"""
    args = []
    if org_id:
        sql += " AND o.id = ?"
        args.append(org_id)
    if q:
        like = f"%{q.lower()}%"
        sql += " AND (LOWER(s.name) LIKE ? OR LOWER(o.name) LIKE ? OR LOWER(COALESCE(s.city,'')) LIKE ? OR LOWER(COALESCE(s.state,'')) LIKE ?)"
        args += [like] * 4
    sql += " ORDER BY o.name, s.name"
    rows = []
    stale = ago(hours=2)
    for s in d.q(sql, *args):
        sid = s["id"]
        people = """SELECT DISTINCT m.user_id FROM memberships m LEFT JOIN classes c ON c.id = m.class_id
                    WHERE (m.school_id = ? OR c.school_id = ?)"""
        r = dict(s)
        r["teachers"] = d.val(f"SELECT COUNT(*) AS n FROM ({people} AND m.role IN ({','.join('?' * len(ADULT_ROLES))})) x",
                              sid, sid, *ADULT_ROLES) or 0
        r["students"] = d.val(f"SELECT COUNT(*) AS n FROM ({people} AND m.role = 'student') x", sid, sid) or 0
        r["classes"] = d.val("SELECT COUNT(*) AS n FROM classes WHERE school_id = ? AND archived_at IS NULL", sid) or 0
        r["kits"] = d.val("SELECT COUNT(*) AS n FROM kits WHERE school_id = ?", sid) or 0
        r["devices"] = d.val("SELECT COUNT(*) AS n FROM devices WHERE school_id = ? AND status != 'retired'", sid) or 0
        r["devices_offline"] = d.val("SELECT COUNT(*) AS n FROM devices WHERE school_id = ? AND status != 'retired' "
                                     "AND (status = 'offline' OR last_seen IS NULL OR last_seen < ?)", sid, stale) or 0
        r["last_active"] = d.val(f"SELECT MAX(u.last_login) AS n FROM users u WHERE u.id IN ({people})", sid, sid)
        r["unpaid"] = d.val("SELECT COUNT(*) AS n FROM invoices WHERE org_id = ? AND kind = 'invoice' AND status IN ('sent','due')",
                            s["org_id"]) or 0
        r["overdue"] = d.val("SELECT COUNT(*) AS n FROM invoices WHERE org_id = ? AND kind = 'invoice' AND status IN ('sent','due') "
                             "AND due_on IS NOT NULL AND due_on < ?", s["org_id"], now()[:10]) or 0
        r["created_days"] = _days_since(s["created_at"])
        r["usage_drop"] = usage_drop(d, sid)
        r["health"], r["reasons"] = health(r)
        rows.append(r)
    return rows


def summary(rows):
    out = {"green": 0, "yellow": 0, "red": 0}
    for r in rows:
        out[r["health"]] += 1
    return out


# ---- usage per school per day (sign-ins and lesson pages opened); no names, just counts ----
def schools_of_user(d, user_id):
    rows = d.q("""SELECT DISTINCT COALESCE(m.school_id, c.school_id) AS sid FROM memberships m LEFT JOIN classes c ON c.id = m.class_id
                  WHERE m.user_id = ?""", user_id)
    return [r["sid"] for r in rows if r["sid"]]


def bump(d, user_id, field):
    """Add one sign-in or lesson view to today's count for each school this person belongs to. Never raises."""
    if field not in ("signins", "lesson_views"):
        return
    try:
        day = now()[:10]
        for sid in schools_of_user(d, user_id):
            d.run(f"INSERT INTO usage_daily (school_id, day, {field}) VALUES (?, ?, 1) "
                  f"ON CONFLICT (school_id, day) DO UPDATE SET {field} = usage_daily.{field} + 1", sid, day)
    except Exception:  # noqa: BLE001 - usage counts must never break sign-in or a lesson page
        pass


def weekly_usage(d, sid, weeks=8):
    """[{week, signins, lesson_views, readings}] oldest first, for the last `weeks` weeks (7-day blocks ending today)."""
    from datetime import date, timedelta
    today = date.fromisoformat(now()[:10])
    feeds = [r["id"] for r in d.q("""SELECT f.id FROM feeds f LEFT JOIN kits k ON k.id = f.kit_id LEFT JOIN teams t ON t.id = f.team_id
                                     LEFT JOIN classes c ON c.id = t.class_id WHERE COALESCE(f.school_id, k.school_id, c.school_id) = ?""", sid)]
    out = []
    for i in range(weeks - 1, -1, -1):
        end = today - timedelta(days=7 * i)
        start = end - timedelta(days=6)
        u = d.one("SELECT COALESCE(SUM(signins),0) AS s, COALESCE(SUM(lesson_views),0) AS l FROM usage_daily "
                  "WHERE school_id = ? AND day >= ? AND day <= ?", sid, start.isoformat(), end.isoformat())
        readings = 0
        if feeds:
            readings = d.val(f"SELECT COUNT(*) AS n FROM datapoints WHERE feed_id IN ({','.join('?' * len(feeds))}) "
                             "AND created_at >= ? AND created_at < ?", *feeds, start.isoformat(), (end + timedelta(days=1)).isoformat()) or 0
        out.append({"week": start.strftime("%b %d"), "signins": u["s"], "lesson_views": u["l"], "readings": readings})
    return out


def usage_drop(d, sid):
    """Percent drop in sign-ins + lesson views, last 14 days vs the 14 before, or None if too little use to judge."""
    from datetime import date, timedelta
    today = date.fromisoformat(now()[:10])
    def total(a, b):
        r = d.one("SELECT COALESCE(SUM(signins + lesson_views),0) AS n FROM usage_daily WHERE school_id = ? AND day > ? AND day <= ?",
                  sid, (today - timedelta(days=a)).isoformat(), (today - timedelta(days=b)).isoformat())
        return r["n"]
    recent, before = total(14, 0), total(28, 14)
    if before < 10:
        return None
    return round(100 * (before - recent) / before)
