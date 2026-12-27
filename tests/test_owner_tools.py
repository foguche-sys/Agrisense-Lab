"""Password resets, suspend, renewals, notes, alerts, shipments, usage, tickets, idle timeout, export and deletion."""
import io
import re
import zipfile

from conftest import csrf, login


def _flash(html):
    return re.sub(r"\s+", " ", html)


def test_forgot_password_email_link(client, db):
    tok = csrf(client, "/forgot")
    r = client.post("/forgot", data={"_csrf": tok, "email": "teacher@demo.agrisensehub.com"})
    assert "we've sent a link" in r.get_data(as_text=True)
    # unknown email: same answer, no email
    client.post("/forgot", data={"_csrf": tok, "email": "nobody@x.org"})
    mails = db.q("SELECT * FROM outbox WHERE kind = 'reset'")
    assert len(mails) == 1 and "[reset link removed]" in mails[0]["body"]       # secret link never stored
    # use a real token
    from agrisense.auth import start_reset
    u = db.one("SELECT * FROM users WHERE email = 'teacher@demo.agrisensehub.com'")
    with client.application.app_context():
        from agrisense.db import get_db
        token = start_reset(get_db(), u)
        get_db().commit()
    tok = csrf(client, f"/reset/{token}")
    r = client.post(f"/reset/{token}", data={"_csrf": tok, "new": "brand-new-pass-1", "again": "brand-new-pass-1"})
    assert r.status_code == 302
    r = client.post("/login", data={"_csrf": csrf(client), "email": "teacher@demo.agrisensehub.com", "password": "brand-new-pass-1"})
    assert r.status_code == 302
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    assert client.get(f"/reset/{token}").status_code == 302                     # used once only


def test_school_admin_resets_teacher_password(client, db):
    tok = login(client, "admin")
    sid = db.val("SELECT id FROM schools LIMIT 1")
    uid = db.val("SELECT id FROM users WHERE email = 'teacher@demo.agrisensehub.com'")
    r = client.post(f"/admin/user/{uid}/reset-password?school={sid}", data={"_csrf": tok}, follow_redirects=True)
    assert "Temporary password" in r.get_data(as_text=True)
    assert db.val("SELECT must_change_password FROM users WHERE id = ?", uid) == 1
    # but not an AgriSense staff member
    owner = db.val("SELECT id FROM users WHERE email = 'owner@demo.agrisensehub.com'")
    assert client.post(f"/admin/user/{owner}/reset-password?school={sid}", data={"_csrf": tok}).status_code in (403, 404)


def test_owner_suspends_and_reactivates(client, db):
    tok = login(client, "owner")
    oid = db.val("SELECT id FROM orgs WHERE kind = 'client' LIMIT 1")
    client.post(f"/staff/client/{oid}/do", data={"_csrf": tok, "do": "suspend", "reason": "invoice unpaid"})
    assert db.val("SELECT suspended_at FROM orgs WHERE id = ?", oid)
    assert db.val("SELECT COUNT(*) AS n FROM outbox WHERE kind = 'suspend'") >= 1
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    login(client, "teacher")
    r = client.get("/labs/1.1")
    assert r.status_code == 302 and r.headers["Location"].endswith("/suspended")
    assert db.val("SELECT COUNT(*) AS n FROM classes") > 0                       # data kept
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    tok = login(client, "owner")
    client.post(f"/staff/client/{oid}/do", data={"_csrf": tok, "do": "reactivate"})
    assert db.val("SELECT suspended_at FROM orgs WHERE id = ?", oid) is None


def test_notes_renewals_and_reminders(client, db):
    tok = login(client, "owner")
    oid = db.val("SELECT id FROM orgs WHERE kind = 'client' LIMIT 1")
    client.post(f"/staff/client/{oid}/do", data={"_csrf": tok, "do": "note", "kind": "call", "body": "Wants 2 more kits"})
    assert "Wants 2 more kits" in client.get(f"/staff/client/{oid}").get_data(as_text=True)
    # plan ends in 10 days -> appears on the calendar and the 14-day reminder goes once
    from agrisense.db import ahead
    db.run("UPDATE subscriptions SET renews_on = ? WHERE org_id = ?", ahead(days=10)[:10], oid)
    db.commit()
    assert "in 10 days" in client.get("/staff/renewals").get_data(as_text=True) or "in 9 days" in client.get("/staff/renewals").get_data(as_text=True)
    from agrisense.services.renewals import send_due
    with client.application.app_context():
        from agrisense.db import get_db
        assert len(send_due(get_db())) == 1
        assert len(send_due(get_db())) == 0                                      # not twice
        get_db().commit()
    assert db.val("SELECT days FROM renewal_reminders") == 14


def test_alert_on_staff_lockout_and_new_role(client, db):
    tok = login(client, "owner")
    client.post("/staff/staff", data={"_csrf": tok, "email": "new.ops@agrisensehub.com", "name": "New Ops", "role": "ops"})
    assert db.val("SELECT COUNT(*) AS n FROM outbox WHERE kind = 'alert' AND subject LIKE '%New staff role%'") == 1
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    for _ in range(10):
        client.post("/login", data={"_csrf": csrf(client), "email": "ops@demo.agrisensehub.com", "password": "wrong-wrong"})
    assert db.val("SELECT COUNT(*) AS n FROM outbox WHERE kind = 'alert' AND subject LIKE '%locked%'") == 1


def test_ship_devices_and_tickets(client, db):
    tok = login(client, "owner")
    oid = db.val("SELECT id FROM orgs WHERE kind = 'client' LIMIT 1")
    dev = db.val("SELECT id FROM devices WHERE status = 'inventory' AND school_id IS NULL LIMIT 1")
    client.post("/staff/shipments", data={"_csrf": tok, "org_id": oid, "device": dev, "carrier": "UPS", "tracking": "1Z999"})
    assert db.val("SELECT number FROM shipments") == "SH-1001"
    assert "SH-1001" in client.get("/staff/inventory").get_data(as_text=True)
    sid = db.val("SELECT id FROM schools LIMIT 1")
    r = client.post("/staff/tickets", data={"_csrf": tok, "subject": "Pump fault", "school_id": sid, "contact_email": "it@demo.agrisensehub.com"})
    tid = db.val("SELECT id FROM tickets")
    page = client.get(f"/staff/ticket/{tid}").get_data(as_text=True)
    assert "T-1001" in page and "not granted" in page
    client.post(f"/staff/ticket/{tid}", data={"_csrf": tok, "body": "Fit the sensor", "email": "1", "status": "waiting"})
    assert db.val("SELECT COUNT(*) AS n FROM outbox WHERE kind = 'ticket'") == 1
    from agrisense.db import ahead, new_id, now
    db.insert("support_access", id=new_id("sa"), school_id=sid, ticket="T-1001", granted_by="x", expires_at=ahead(hours=4), created_at=now())
    db.commit()
    assert "granted" in client.get(f"/staff/ticket/{tid}").get_data(as_text=True)


def test_usage_counts(client, db):
    login(client, "teacher")
    client.get("/labs/1.1")
    row = db.one("SELECT * FROM usage_daily")
    assert row["signins"] >= 1 and row["lesson_views"] >= 1


def test_staff_idle_timeout(client, db):
    import time
    login(client, "owner")
    with client.session_transaction() as s:
        s["seen"] = time.time() - 3700
    r = client.get("/staff/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    assert db.val("SELECT COUNT(*) AS n FROM audit_log WHERE detail LIKE '%no activity%'") == 1


def test_export_then_delete_school(client, db):
    tok = login(client, "owner")
    oid = db.val("SELECT id FROM orgs WHERE kind = 'client' LIMIT 1")
    sid = db.val("SELECT id FROM schools WHERE org_id = ?", oid)
    name = db.val("SELECT name FROM schools WHERE id = ?", sid)
    r = client.get(f"/staff/client/{oid}/export/{sid}")
    z = zipfile.ZipFile(io.BytesIO(r.data))
    assert "people.csv" in z.namelist() and "readings.csv" in z.namelist()
    assert "password_hash" not in z.read("people.csv").decode()
    # wrong confirmation: nothing deleted
    client.post(f"/staff/client/{oid}/do", data={"_csrf": tok, "do": "delete_school", "school_id": sid, "confirm": "nope"})
    assert db.val("SELECT COUNT(*) AS n FROM schools WHERE id = ?", sid) == 1
    client.post(f"/staff/client/{oid}/do", data={"_csrf": tok, "do": "delete_school", "school_id": sid, "confirm": name, "requested_by": "Dana, 26 Dec"})
    assert db.val("SELECT COUNT(*) AS n FROM schools WHERE id = ?", sid) == 0
    assert db.val("SELECT COUNT(*) AS n FROM classes") == 0
    assert db.val("SELECT COUNT(*) AS n FROM users WHERE email = 'teacher@demo.agrisensehub.com'") == 0
    assert db.val("SELECT COUNT(*) AS n FROM devices WHERE school_id IS NOT NULL") == 0
    assert db.val("SELECT COUNT(*) AS n FROM invoices WHERE org_id = ?", oid) >= 1        # financial records kept
    assert db.val("SELECT COUNT(*) AS n FROM deletions") == 1
    assert db.val("SELECT COUNT(*) AS n FROM outbox WHERE kind = 'deletion'") >= 1
    assert "Deletion records" in client.get(f"/staff/client/{oid}").get_data(as_text=True)
