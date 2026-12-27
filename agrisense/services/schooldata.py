"""When a school leaves: export everything it holds, then delete it on request (privacy agreements require both).

Kept after deletion: the client (district) record, invoices and quotes (financial records), the privacy agreement,
AgriSense staff audit entries, and a deletion record saying what was removed, when and by whom.
Devices go back to AgriSense inventory (unclaimed, readings removed); they are not deleted."""
import csv
import io
import json
import zipfile

from ..db import new_id, now


def _ids(rows, key="id"):
    return [r[key] for r in rows]


def _in(col, ids):
    return f"{col} IN ({','.join('?' * len(ids))})" if ids else "1 = 0"


def scope(d, sid):
    kits = _ids(d.q("SELECT id FROM kits WHERE school_id = ?", sid))
    classes = _ids(d.q("SELECT id FROM classes WHERE school_id = ?", sid))
    teams = _ids(d.q(f"SELECT id FROM teams WHERE {_in('class_id', classes)}", *classes))
    trays = _ids(d.q(f"SELECT id FROM trays WHERE {_in('kit_id', kits)}", *kits))
    devices = _ids(d.q("SELECT id FROM devices WHERE school_id = ?", sid))
    feeds = _ids(d.q(f"""SELECT id FROM feeds WHERE school_id = ? OR {_in('kit_id', kits)} OR {_in('team_id', teams)}
                         OR {_in('device_id', devices)}""", sid, *kits, *teams, *devices))
    assignments = _ids(d.q(f"SELECT id FROM assignments WHERE {_in('class_id', classes)}", *classes))
    members = d.q(f"SELECT * FROM memberships WHERE school_id = ? OR {_in('class_id', classes)} OR {_in('team_id', teams)}",
                  sid, *classes, *teams)
    users = sorted({m["user_id"] for m in members})
    return dict(kits=kits, classes=classes, teams=teams, trays=trays, devices=devices, feeds=feeds,
                assignments=assignments, members=_ids(members), users=users)


# (file name, SQL, args builder). Passwords, picture passwords, keys and two-step secrets are never exported.
def _tables(d, sid, s):
    return [
        ("school.csv", "SELECT id, name, city, state, timezone, settings, created_at FROM schools WHERE id = ?", [sid]),
        ("people.csv", f"SELECT id, name, email, is_active, created_at, last_login FROM users WHERE {_in('id', s['users'])}", s["users"]),
        ("roles.csv", f"SELECT user_id, role, school_id, class_id, team_id, child_user_id, expires_at, created_at FROM memberships WHERE {_in('id', s['members'])}", s["members"]),
        ("kits.csv", "SELECT id, name, created_at FROM kits WHERE school_id = ?", [sid]),
        ("trays.csv", f"SELECT * FROM trays WHERE {_in('id', s['trays'])}", s["trays"]),
        ("classes.csv", "SELECT id, name, code, kit_id, archived_at, created_at FROM classes WHERE school_id = ?", [sid]),
        ("teams.csv", f"SELECT id, class_id, name, tray_id FROM teams WHERE {_in('id', s['teams'])}", s["teams"]),
        ("devices.csv", "SELECT serial, kind, name, status, firmware, last_seen, claimed_at FROM devices WHERE school_id = ?", [sid]),
        ("feeds.csv", f"SELECT id, key, name, unit, kind, created_at FROM feeds WHERE {_in('id', s['feeds'])}", s["feeds"]),
        ("readings.csv", f"SELECT f.key AS feed, p.value, p.num, p.source, p.created_at FROM datapoints p JOIN feeds f ON f.id = p.feed_id WHERE {_in('p.feed_id', s['feeds'])} ORDER BY p.created_at", s["feeds"]),
        ("pump_requests.csv", f"SELECT * FROM pump_requests WHERE {_in('class_id', s['classes'])}", s["classes"]),
        ("observations.csv", f"SELECT * FROM observations WHERE {_in('team_id', s['teams'])} OR {_in('tray_id', s['trays'])}", s["teams"] + s["trays"]),
        ("assignments.csv", f"SELECT * FROM assignments WHERE {_in('id', s['assignments'])}", s["assignments"]),
        ("journals.csv", f"SELECT * FROM journals WHERE {_in('assignment_id', s['assignments'])}", s["assignments"]),
        ("dashboards.csv", f"SELECT * FROM dashboards WHERE {_in('team_id', s['teams'])}", s["teams"]),
        ("automation_rules.csv", f"SELECT * FROM actions WHERE {_in('team_id', s['teams'])}", s["teams"]),
        ("ai_predictions.csv", f"SELECT * FROM ai_predictions WHERE {_in('class_id', s['classes'])}", s["classes"]),
        ("ai_results.csv", f"SELECT * FROM ai_results WHERE {_in('class_id', s['classes'])}", s["classes"]),
        ("alerts.csv", "SELECT * FROM alerts WHERE school_id = ?", [sid]),
        ("school_audit_log.csv", "SELECT action, detail, user_id, created_at FROM audit_log WHERE school_id = ? ORDER BY created_at", [sid]),
    ]


def export_zip(d, sid):
    """Bytes of a .zip with one CSV per kind of record, plus a README."""
    s = scope(d, sid)
    school = d.one("SELECT * FROM schools WHERE id = ?", sid)
    buf = io.BytesIO()
    counts = {}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, sql, args in _tables(d, sid, s):
            rows = d.q(sql, *args)
            counts[name] = len(rows)
            out = io.StringIO()
            if rows:
                w = csv.DictWriter(out, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)
            z.writestr(name, out.getvalue())
        z.writestr("README.txt", f"AgriSense Lab data export for {school['name']}\nMade {now()} (UTC)\n\n"
                   "One CSV file per kind of record. Passwords, picture passwords, device keys and two-step secrets are not included.\n\n"
                   + "\n".join(f"{k}: {v} rows" for k, v in counts.items()) + "\n")
    return buf.getvalue(), counts


def delete_school(d, sid, done_by, requested_by=""):
    """Delete everything this school holds. Returns the counts, and writes a deletion record."""
    s = scope(d, sid)
    school = d.one("SELECT * FROM schools WHERE id = ?", sid)
    c = {}

    def rm(table, where, args):
        c[table] = c.get(table, 0) + (d.val(f"SELECT COUNT(*) AS n FROM {table} WHERE {where}", *args) or 0)
        d.run(f"DELETE FROM {table} WHERE {where}", *args)

    rm("datapoints", _in("feed_id", s["feeds"]), s["feeds"])
    rm("feeds", _in("id", s["feeds"]), s["feeds"])
    rm("commands", _in("device_id", s["devices"]), s["devices"])
    rm("journals", _in("assignment_id", s["assignments"]), s["assignments"])
    rm("assignments", _in("id", s["assignments"]), s["assignments"])
    rm("observations", f"{_in('team_id', s['teams'])} OR {_in('tray_id', s['trays'])}", s["teams"] + s["trays"])
    rm("dashboards", _in("team_id", s["teams"]), s["teams"])
    rm("actions", _in("team_id", s["teams"]), s["teams"])
    rm("pump_requests", _in("class_id", s["classes"]), s["classes"])
    rm("ai_predictions", _in("class_id", s["classes"]), s["classes"])
    rm("ai_results", _in("class_id", s["classes"]), s["classes"])
    rm("alerts", "school_id = ?", [sid])
    rm("support_access", "school_id = ?", [sid])
    rm("usage_daily", "school_id = ?", [sid])
    # devices back to AgriSense inventory, unclaimed
    c["devices_returned"] = len(s["devices"])
    if s["devices"]:
        d.run(f"""UPDATE devices SET school_id = NULL, kit_id = NULL, tray_id = NULL, team_id = NULL, name = NULL,
                  status = 'inventory', config = '{{}}', claimed_at = NULL WHERE {_in('id', s['devices'])}""", *s["devices"])
    rm("memberships", _in("id", s["members"]), s["members"])
    rm("teams", _in("id", s["teams"]), s["teams"])
    rm("classes", _in("id", s["classes"]), s["classes"])
    rm("trays", _in("id", s["trays"]), s["trays"])
    rm("kits", _in("id", s["kits"]), s["kits"])
    # people who belonged only here: erase name and sign-in details, close the account
    gone = 0
    for uid in s["users"]:
        if d.val("SELECT COUNT(*) AS n FROM memberships WHERE user_id = ?", uid):
            continue
        d.run("DELETE FROM pd_progress WHERE user_id = ?", uid)
        d.run("DELETE FROM pd_projects WHERE user_id = ?", uid)
        d.run("DELETE FROM password_resets WHERE user_id = ?", uid)
        d.run("""UPDATE users SET name = 'Deleted user', email = NULL, password_hash = NULL, picture_hash = NULL, is_active = 0,
                 totp_secret = NULL, totp_recovery = NULL WHERE id = ?""", uid)
        gone += 1
    c["people_erased"] = gone
    rm("audit_log", "school_id = ? AND action NOT LIKE 'staff.%' AND action NOT LIKE 'support.view%'", [sid])
    d.run("UPDATE audit_log SET school_id = NULL WHERE school_id = ?", sid)
    d.run("UPDATE tickets SET school_id = NULL WHERE school_id = ?", sid)
    d.run("UPDATE shipments SET school_id = NULL WHERE school_id = ?", sid)
    d.run("DELETE FROM schools WHERE id = ?", sid)
    c = {k: v for k, v in c.items() if v}
    d.insert("deletions", id=new_id("del"), org_id=school["org_id"], school_name=school["name"], counts=json.dumps(c),
             requested_by=requested_by[:200], done_by=done_by, created_at=now())
    return school, c
