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
    return ("red" if red else "yellow" if yellow else "green"), red + yellow


def school_rows(d, org_id=None, q=None):
    sql = """SELECT s.id, s.name, s.city, s.state, s.created_at, o.id AS org_id, o.name AS org, o.client_type, o.approved,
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
        r["health"], r["reasons"] = health(r)
        rows.append(r)
    return rows


def summary(rows):
    out = {"green": 0, "yellow": 0, "red": 0}
    for r in rows:
        out[r["health"]] += 1
    return out
