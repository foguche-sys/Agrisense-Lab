"""End-to-end flows: hardware in, decisions out, safety limits, data out."""
import io
import json

from openpyxl import load_workbook

from conftest import csrf, device_key, login, login_student


def ids(db):
    return {
        "cls": db.val("SELECT id FROM classes WHERE code = 'AGRI03'"),
        "sim": db.val("SELECT id FROM classes WHERE code = 'AGRI05'"),
        "t1": db.val("SELECT id FROM teams WHERE slug = 'agri03-team-1'"),
        "t2": db.val("SELECT id FROM teams WHERE slug = 'agri03-team-2'"),
        "school": db.val("SELECT id FROM schools WHERE name = 'Columbia Demo High School'"),
    }


# ---------- device API ----------

def test_gateway_ingest_writes_tray_feeds(client, app, db):
    key = device_key(app, "GW-DEMO")
    body = {"firmware": "1.0.1", "readings": [{"node": "ND-DEMB", "moisture": 21.5, "temp": 19.2, "ec": 410, "ph": 6.5, "n": 37, "p": 12, "k": 94, "rssi": -81}]}
    r = client.post("/api/v1/ingest", json=body, headers={"X-Device-Key": key})
    assert r.status_code == 200 and r.json["stored"] == 7
    db.con.commit()
    v = db.val("SELECT last_value FROM feeds WHERE key LIKE '%.tray-b.moisture'")
    assert v == "21.5"
    assert db.val("SELECT rssi FROM devices WHERE serial = 'ND-DEMB'") == -81


def test_dry_soil_skips_ec_and_raises_alert(client, app, db):
    key = device_key(app, "ND-DEMA")
    r = client.post("/api/v1/ingest", json={"moisture": 6.0, "temp": 20, "ec": 55, "ph": 6.8}, headers={"X-Device-Key": key})
    assert r.json["stored"] == 3          # moisture, temp, ph; EC dropped
    assert db.val("SELECT COUNT(*) AS n FROM alerts WHERE kind = 'too_dry' AND resolved_at IS NULL") == 1


def test_bad_key_and_unclaimed(client):
    assert client.post("/api/v1/ingest", json={}, headers={"X-Device-Key": "nope"}).status_code == 401
    assert client.post("/api/v1/ingest", json={}).status_code == 401


def test_sensor_fault(client, app, db):
    r = client.post("/api/v1/ingest", json={"fault": True}, headers={"X-Device-Key": device_key(app, "ND-DEMC")})
    assert r.status_code == 200
    assert db.val("SELECT COUNT(*) AS n FROM alerts WHERE kind = 'sensor_fault'") == 1


# ---------- bench pump: request -> approve -> command ----------

def test_pump_request_approve_command(client, app, db):
    i = ids(db)
    tok = login_student(client, db, "Sofia R.")      # team 2 already has a pending request in the demo
    r = client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "30", "reason": "dry"}, follow_redirects=True)
    assert "already has a request waiting" in r.get_data(as_text=True)
    client.post("/logout", data={"_csrf": tok})
    tok = login_student(client, db, "Maya L.")
    r = client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "999", "reason": "x"}, follow_redirects=True)
    assert "Pick between 1 and 300 seconds" in r.get_data(as_text=True)
    client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "45", "reason": "12 %"})
    client.post("/logout", data={"_csrf": tok})

    tok = login(client, "teacher")
    reqs = db.q("SELECT * FROM pump_requests WHERE class_id = ? AND status = 'pending' ORDER BY created_at", i["cls"])
    assert len(reqs) == 2
    client.post(f"/teach/{i['cls']}/pump/{reqs[0]['id']}", data={"_csrf": tok, "do": "approve"})
    r = client.post(f"/teach/{i['cls']}/pump/{reqs[1]['id']}", data={"_csrf": tok, "do": "approve"}, follow_redirects=True)
    assert "Another tray is being watered" in r.get_data(as_text=True)      # one tray at a time
    pump = device_key(app, "PM-DEMO")
    cmds = client.get("/api/v1/commands", headers={"X-Device-Key": pump}).json["commands"]
    assert cmds == ["RUN,40,B"]
    assert client.get("/api/v1/commands", headers={"X-Device-Key": pump}).json["commands"] == []    # delivered once
    client.post(f"/teach/{i['cls']}/stop", data={"_csrf": tok})
    assert client.get("/api/v1/commands", headers={"X-Device-Key": pump}).json["commands"] == ["STOP"]
    assert db.val("SELECT status FROM pump_requests WHERE id = ?", reqs[0]["id"]) == "stopped"


def test_student_cannot_approve(client, db):
    i = ids(db)
    tok = login_student(client, db)
    rid = db.val("SELECT id FROM pump_requests WHERE status = 'pending'")
    r = client.post(f"/teach/{i['cls']}/pump/{rid}", data={"_csrf": tok, "do": "approve"})
    assert r.status_code in (302, 403)
    assert db.val("SELECT status FROM pump_requests WHERE id = ?", rid) == "pending"


def test_simulated_class_waters_simulation(client, db):
    i = ids(db)
    tok = login_student(client, db, "Liam T.", code="AGRI05")
    client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "60", "reason": "dry spell"})
    client.post("/logout", data={"_csrf": tok})
    tok = login(client, "teacher")
    before = client.get(f"/api/class/{i['sim']}/live").json
    rid = db.val("SELECT id FROM pump_requests WHERE class_id = ? AND status = 'pending'", i["sim"])
    client.post(f"/teach/{i['sim']}/pump/{rid}", data={"_csrf": tok, "do": "approve"})
    assert db.val("SELECT simulated FROM pump_requests WHERE id = ?", rid) == 1
    assert db.val("SELECT COUNT(*) AS n FROM commands") == 0          # no real pump command
    after = client.get(f"/api/class/{i['sim']}/live").json
    tray = db.val("SELECT tray_id FROM pump_requests WHERE id = ?", rid)
    b = next(t for t in before["trays"] if t["id"] == tray)["moisture"]
    a = next(t for t in after["trays"] if t["id"] == tray)["moisture"]
    assert after["simulated"] and a > b



def test_sim_auto_approve_waters_without_teacher(client, db):
    i = ids(db)
    tok = login(client, "teacher")
    client.post(f"/teach/{i['sim']}/settings", data={"_csrf": tok, "do": "sim", "on": "1", "event": "dry_spell", "speed": "60", "auto": "1"})
    assert db.val("SELECT sim_auto_approve FROM classes WHERE id = ?", i["sim"]) == 1
    client.post("/logout", data={"_csrf": tok})
    tok = login_student(client, db, "Liam T.", code="AGRI05")
    r = client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "40", "reason": "below refill", "prediction": "26"}, follow_redirects=True)
    assert b"auto-approved" in r.data
    row = db.one("SELECT * FROM pump_requests WHERE class_id = ? ORDER BY created_at DESC", i["sim"])
    assert row["status"] == "approved" and row["prediction"] == 26.0 and row["simulated"] == 1
    assert db.val("SELECT COUNT(*) AS n FROM commands") == 0          # still no real pump command
    r = client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "40", "reason": "again", "prediction": "28"}, follow_redirects=True)
    assert b"Wait for the result" in r.data                            # one auto run per team per minute
    assert db.val("SELECT COUNT(*) AS n FROM pump_requests WHERE class_id = ?", i["sim"]) == 1


def test_auto_approve_never_applies_to_live_bench(client, db):
    i = ids(db)
    tok = login(client, "teacher")
    client.post(f"/teach/{i['cls']}/settings", data={"_csrf": tok, "do": "sim", "on": "0", "event": "none", "speed": "60", "auto": "1"})
    client.post("/logout", data={"_csrf": tok})
    tok = login_student(client, db)
    client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "30", "reason": "dry", "prediction": "25"})
    row = db.one("SELECT * FROM pump_requests WHERE class_id = ? ORDER BY created_at DESC", i["cls"])
    assert row["status"] == "pending" and row["simulated"] == 0       # the teacher still approves real pump runs
    assert db.val("SELECT COUNT(*) AS n FROM commands") == 0

# ---------- IoT Studio: switches, safety, actions, team key ----------

def test_studio_toggle_locked_then_unlocked(client, app, db):
    i = ids(db)
    tok = login_student(client, db)
    r = client.post(f"/api/studio/{i['t1']}/set", json={"feed": "agri03-team-1.fan", "value": "ON"}, headers={"X-CSRF": tok})
    assert r.status_code == 409 and "locked" in r.json["error"]
    assert client.post(f"/api/studio/{i['t1']}/set", json={"feed": "agri03-team-1.fan", "value": "OFF"}, headers={"X-CSRF": tok}).json["ok"]
    client.post("/logout", data={"_csrf": tok})
    tok = login(client, "teacher")
    client.post(f"/teach/{i['cls']}/settings", data={"_csrf": tok, "do": "unlock", "minutes": "40"})
    client.post("/logout", data={"_csrf": tok})
    tok = login_student(client, db)
    r = client.post(f"/api/studio/{i['t1']}/set", json={"feed": "agri03-team-1.fan", "value": "ON"}, headers={"X-CSRF": tok})
    assert r.json["ok"] and r.json["value"] == "ON"
    trainer = device_key(app, "TR-DEM1")
    cmds = client.get("/api/v1/commands", headers={"X-Device-Key": trainer}).json
    assert "SET,fan,ON" in cmds["commands"] and "pump" in cmds["config"]["components"]
    # other team's outputs are off limits
    r = client.post(f"/api/studio/{i['t2']}/set", json={"feed": "agri03-team-2.fan", "value": "ON"}, headers={"X-CSRF": tok})
    assert r.status_code == 403
    # sensors can't be switched
    r = client.post(f"/api/studio/{i['t1']}/set", json={"feed": "agri03-team-1.moisture", "value": "ON"}, headers={"X-CSRF": tok})
    assert r.status_code == 409


def test_trainer_pump_rules(client, app, db):
    i = ids(db)
    tok = login(client, "teacher")      # teachers may switch without unlocking
    s = lambda v: client.post(f"/api/studio/{i['t1']}/set", json={"feed": "agri03-team-1.pump", "value": v}, headers={"X-CSRF": tok})
    key = device_key(app, "TR-DEM1")
    # the demo pump has only ever reported OFF (never ran) -> no rest
    assert s("ON").json["ok"]
    cmds = client.get("/api/v1/commands", headers={"X-Device-Key": key}).json["commands"]
    assert cmds == ["SET,pump,ON,30"]
    s("OFF")
    # just switched off -> resting
    assert "resting" in s("ON").json["error"]
    # the real switch-off was long ago; the Trainer keeps re-reporting "OFF" every few seconds while idle.
    # Those reports must not restart the 60 s rest (it never ended before this fix).
    db.run("UPDATE datapoints SET created_at = '2020-01-01T00:00:00Z' WHERE value IN ('ON', 'OFF')")
    db.commit()
    for _ in range(3):
        client.post("/api/v1/ingest", json={"feeds": {"pump": "OFF"}}, headers={"X-Device-Key": key})
    assert s("ON").json["ok"]
    client.get("/api/v1/commands", headers={"X-Device-Key": key})
    s("OFF")
    # tank low blocks the pump
    client.post("/api/v1/ingest", json={"feeds": {"tank": "LOW"}}, headers={"X-Device-Key": device_key(app, "TR-DEM1")})
    db.run("UPDATE datapoints SET created_at = '2020-01-01T00:00:00Z' WHERE value = 'OFF'")
    db.commit()
    assert "Tank level is LOW" in s("ON").json["error"]


def test_action_fires_fan_and_pump_needs_approval(client, app, db):
    i = ids(db)
    trainer = device_key(app, "TR-DEM1")
    db.run("UPDATE datapoints SET created_at = '2020-01-01T00:00:00Z' WHERE value = 'OFF'")
    db.run("UPDATE actions SET start_hhmm = '00:00', end_hhmm = '23:59'")
    db.commit()
    post = lambda feeds: client.post("/api/v1/ingest", json={"feeds": feeds}, headers={"X-Device-Key": trainer}).json["commands"]
    cmds = post({"air-temp": 33.0, "moisture": 9.0})      # queued commands come back in the same response
    assert "SET,fan,ON,30" in cmds and not any("pump" in c for c in cmds)       # pump rule not approved yet
    tok = login(client, "teacher")
    aid = db.val("SELECT id FROM actions WHERE name = 'Water when dry'")
    client.post(f"/teach/{i['cls']}/settings", data={"_csrf": tok, "do": "approve_action", "action_id": aid})
    assert "SET,pump,ON,20" in post({"moisture": 8.5})
    # cooldown: a second low reading straight away does nothing
    assert post({"moisture": 8.0}) == []


def test_student_creates_dashboard_block_feed_action_and_key(client, db):
    tok = login_student(client, db)
    r = client.post("/studio/new", data={"_csrf": tok, "name": "Mine", "starter": "1"})
    did = r.headers["Location"].rsplit("/", 1)[-1]
    client.post(f"/studio/dash/{did}", data={"_csrf": tok, "do": "add", "type": "value", "feed": "agri03-team-1.pressure", "title": "P"})
    blocks = json.loads(db.val("SELECT blocks FROM dashboards WHERE id = ?", did))
    assert len(blocks) == 8 and blocks[-1]["title"] == "P"
    client.post("/studio/feeds", data={"_csrf": tok, "name": "Plant height", "unit": "cm"})
    client.post("/studio/feeds/agri03-team-1.plant-height", data={"_csrf": tok, "value": "4.5"})
    assert db.val("SELECT last_value FROM feeds WHERE key = 'agri03-team-1.plant-height'") == "4.5"
    client.post("/studio/actions", data={"_csrf": tok, "do": "create", "name": "Beep", "feed_key": "agri03-team-1.pressure", "op": "gt",
                                         "threshold": "150", "effect": "beep", "rest_seconds": "10"})
    assert db.val("SELECT rest_seconds FROM actions WHERE name = 'Beep'") == 60          # minimum rest enforced
    html = client.post("/studio/code", data={"_csrf": tok, "do": "new"}).get_data(as_text=True)
    key = html.split('<pre id="key">')[1].split("<")[0]
    r = client.post("/api/v1/feeds/plant-height/data", json={"value": 5.1}, headers={"X-Team-Key": key})
    assert r.json["ok"]
    assert client.get("/api/v1/feeds/agri03-team-1.plant-height/data/last", headers={"X-Team-Key": key}).json["value"] == "5.1"
    r = client.post("/api/v1/feeds/fan/data", json={"value": "ON"}, headers={"X-Team-Key": key})
    assert r.status_code == 409          # controls still locked
    assert client.get("/api/v1/feeds/agri03-team-2.fan/data/last", headers={"X-Team-Key": key}).status_code == 404
    assert client.get("/api/v1/feeds", headers={"X-Team-Key": "bad"}).status_code == 401


# ---------- journal + grading ----------

def test_journal_submit_and_grade(client, db):
    i = ids(db)
    tok = login_student(client, db)
    aid = db.val("SELECT id FROM assignments WHERE class_id = ?", i["cls"])
    client.post(f"/me/journal/{aid}", data={"_csrf": tok, "do": "submit", "claim": "Sand dries fastest", "evidence": "A fell 12 % in 24 h",
                                           "reasoning": "Big pores", "row_time": ["Mon 9:00", ""], "row_value": ["21", ""], "row_note": ["", ""]})
    jid = db.val("SELECT id FROM journals WHERE assignment_id = ?", aid)
    assert db.val("SELECT status FROM journals WHERE id = ?", jid) == "submitted"
    client.post("/logout", data={"_csrf": tok})
    tok = login(client, "teacher")
    client.post(f"/teach/{i['cls']}/gradebook", data={"_csrf": tok, "journal_id": jid, "do": "grade", "score": "18", "feedback": "Good"})
    assert db.val("SELECT score FROM journals WHERE id = ?", jid) == 18
    client.post("/logout", data={"_csrf": tok})
    login(client, "parent")
    assert "18/20" in client.get("/me/parent").get_data(as_text=True)


# ---------- admin: claim, class, students, roles ----------

def test_claim_device_and_add_class_and_students(client, db):
    i = ids(db)
    tok = login(client, "admin")
    r = client.post(f"/admin/devices/claim?school={i['school']}", data={"_csrf": tok, "serial": "ND-NEW1", "claim_code": "WRONG"}, follow_redirects=True)
    assert "don't match" in r.get_data(as_text=True).replace("&#39;", "'")
    client.post(f"/admin/devices/claim?school={i['school']}", data={"_csrf": tok, "serial": "nd-new1", "claim_code": "test-claim"})
    assert db.val("SELECT school_id FROM devices WHERE serial = 'ND-NEW1'") == i["school"]
    client.post(f"/admin/classes?school={i['school']}", data={"_csrf": tok, "name": "Period 7", "teams": "3"})
    cid = db.val("SELECT id FROM classes WHERE name = 'Period 7'")
    assert db.val("SELECT COUNT(*) AS n FROM teams WHERE class_id = ?", cid) == 3
    html = client.post(f"/admin/students?school={i['school']}", data={"_csrf": tok, "class_id": cid, "names": "Grace Hopper\nAlan Turing\n"}).get_data(as_text=True)
    assert "Grace H." in html and "Alan T." in html
    assert db.val("SELECT COUNT(*) AS n FROM users WHERE name = 'Grace H.'") == 1     # surname never stored
    r = client.post(f"/admin/staff?school={i['school']}", data={"_csrf": tok, "name": "Sub", "email": "sub@x.org", "role": "substitute", "class_id": cid, "days": "2"})
    assert r.status_code == 302
    assert db.val("SELECT expires_at FROM memberships m JOIN users u ON u.id = m.user_id WHERE u.email = 'sub@x.org'") is not None
    r = client.post(f"/admin/staff?school={i['school']}", data={"_csrf": tok, "name": "X", "email": "x@x.org", "role": "owner"})
    assert r.status_code == 403        # school admins can't make AgriSense staff


def test_teacher_cannot_change_school_settings(client, db):
    i = ids(db)
    tok = login(client, "teacher")
    r = client.post(f"/admin/settings?school={i['school']}", data={"_csrf": tok, "pump_max_seconds": "300"})
    assert r.status_code == 403


def test_support_needs_grant(client, db):
    i = ids(db)
    login(client, "support")
    assert client.get(f"/staff/school/{i['school']}").status_code == 403
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    tok = login(client, "admin")
    client.post(f"/admin/privacy?school={i['school']}", data={"_csrf": tok, "do": "support", "ticket": "T-42", "hours": "4"})
    client.post("/logout", data={"_csrf": tok})
    login(client, "support")
    assert client.get(f"/staff/school/{i['school']}").status_code == 200
    assert db.val("SELECT COUNT(*) AS n FROM audit_log WHERE action = 'support.view'") == 1


def test_signup_creates_school(client, db):
    tok = csrf(client, "/signup")
    r = client.post("/signup", data={"_csrf": tok, "name": "New T", "email": "new@school.org", "password": "longpassword1",
                                     "school": "Rock Bridge HS", "state": "MO"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/pending")
    assert db.val("SELECT COUNT(*) AS n FROM schools WHERE name = 'Rock Bridge HS'") == 1
    # Waiting for approval: only public pages; lessons, admin, AI Lab and downloads go to /pending
    assert "Thanks, your school is signed up" in client.get("/pending").get_data(as_text=True)
    for path in ("/admin/", "/labs/1.1", "/ai/", "/training/", "/downloads/AgriSenseStudent.zip", "/home"):
        r = client.get(path)
        assert r.status_code == 302 and r.headers["Location"].endswith("/pending"), path
    assert client.get("/kits").status_code == 200
    org = db.val("SELECT id FROM orgs WHERE name = 'Rock Bridge HS'")
    assert db.val("SELECT approved FROM orgs WHERE id = ?", org) == 0
    # AgriSense staff approve it
    client.post("/logout", data={"_csrf": csrf(client, "/kits")})
    tok = login(client, "owner")
    assert "Rock Bridge HS" in client.get("/staff/").get_data(as_text=True)
    client.post("/staff/approve", data={"_csrf": tok, "org_id": org, "do": "approve"})
    assert db.val("SELECT approved FROM orgs WHERE id = ?", org) == 1
    assert db.val("SELECT status FROM subscriptions WHERE org_id = ?", org) == "trial"
    client.post("/logout", data={"_csrf": tok})
    tok = csrf(client, "/login")
    client.post("/login", data={"_csrf": tok, "email": "new@school.org", "password": "longpassword1"})
    assert client.get("/admin/").status_code == 200
    assert client.get("/pending").status_code == 302


def test_staff_can_decline_a_signup(client, db):
    tok = csrf(client, "/signup")
    client.post("/signup", data={"_csrf": tok, "name": "Spam", "email": "x@spam.org", "password": "longpassword1",
                                 "school": "Not A School", "state": "MO"})
    org = db.val("SELECT id FROM orgs WHERE name = 'Not A School'")
    client.post("/logout", data={"_csrf": csrf(client, "/kits")})
    tok = login(client, "owner")
    client.post("/staff/approve", data={"_csrf": tok, "org_id": org, "do": "decline"})
    assert db.val("SELECT is_active FROM users WHERE email = 'x@spam.org'") == 0
    assert db.val("SELECT approved FROM orgs WHERE id = ?", org) == 0


def test_teacher_files_need_sign_in(client, db):
    assert client.get("/static/downloads/AgriSense_Lab_Sheets.pdf").status_code == 404
    assert client.get("/downloads/AgriSense_Lab_Sheets.pdf").status_code == 302      # to sign in
    login_student(client, db)
    assert client.get("/downloads/AgriSense_Lab_Sheets.pdf").status_code == 403


def test_inventory_and_invoice(client, db):
    tok = login(client, "owner")
    r = client.post("/staff/inventory", data={"_csrf": tok, "kind": "trainer", "count": "3", "fmt": "csv"})
    lines = r.get_data(as_text=True).strip().splitlines()
    assert lines[0] == "serial,kind,claim_code,device_key" and len(lines) == 4
    org = db.val("SELECT id FROM orgs WHERE kind = 'client'")
    client.post("/staff/invoices", data={"_csrf": tok, "do": "create", "org_id": org, "kind": "quote", "desc": ["Kit", "Licence"], "qty": ["2", "2"], "unit": ["3400", "1200"]})
    assert db.val("SELECT amount_cents FROM invoices WHERE kind = 'quote'") == 920000


# ---------- exports ----------

def test_exports(client, db):
    login(client, "teacher")
    keys = [r["key"] for r in db.q("SELECT key FROM feeds WHERE key LIKE '%.tray-a.moisture' OR key LIKE '%.tray-a.ec'")]
    q = "&".join(f"feed={k}" for k in keys)
    r = client.get(f"/data/download?{q}&range=48h&fmt=csv")
    text = r.get_data(as_text=True)
    assert r.status_code == 200 and text.lstrip("﻿").startswith("time_utc,school")
    assert text.count("\n") > 300
    r = client.get(f"/data/download?{q}&range=48h&fmt=xlsx")
    wb = load_workbook(io.BytesIO(r.data))
    assert wb.sheetnames == ["Readings", "About"] and wb["Readings"].max_row > 300
    r = client.get(f"/data/download?{q}&range=24h&fmt=json")
    assert r.json["rows"] and r.json["names"] == "removed"


def test_observer_gets_deidentified_only(client, db):
    login(client, "observer")
    html = client.get("/data/").get_data(as_text=True)
    assert "Include names" not in html
    key = db.val("SELECT key FROM feeds WHERE key LIKE '%.tray-a.moisture'")
    r = client.get(f"/data/download?feed={key}&fmt=json&named=1")
    assert r.json["names"] == "removed"


def test_school_admin_deletes_teacher_account(client, db):
    i = ids(db)
    tok = login(client, "admin")
    cid = i["cls"]
    client.post(f"/admin/staff?school={i['school']}", data={"_csrf": tok, "name": "Temp T", "email": "temp@x.org", "role": "teacher", "class_id": cid})
    uid = db.val("SELECT id FROM users WHERE email = 'temp@x.org'")
    r = client.post(f"/admin/user/{uid}/delete?school={i['school']}", data={"_csrf": tok}, follow_redirects=True)
    assert "can be added again" in r.get_data(as_text=True)
    assert db.val("SELECT COUNT(*) AS n FROM memberships WHERE user_id = ?", uid) == 0
    assert db.val("SELECT email FROM users WHERE id = ?", uid) is None
    # the email is free again
    client.post(f"/admin/staff?school={i['school']}", data={"_csrf": tok, "name": "Temp T", "email": "temp@x.org", "role": "teacher", "class_id": cid})
    assert db.val("SELECT COUNT(*) AS n FROM users WHERE email = 'temp@x.org'") == 1
    # can't delete self, a district admin, or someone with roles elsewhere
    me = db.val("SELECT id FROM users WHERE email = 'admin@demo.agrisensehub.com'")
    assert "your own account" in client.post(f"/admin/user/{me}/delete?school={i['school']}", data={"_csrf": tok}, follow_redirects=True).get_data(as_text=True)
    dist = db.val("SELECT id FROM users WHERE email = 'district@demo.agrisensehub.com'")
    client.post(f"/admin/user/{dist}/delete?school={i['school']}", data={"_csrf": tok})
    assert db.val("SELECT is_active FROM users WHERE id = ?", dist) == 1
    # a teacher can't use it
    client.post("/logout", data={"_csrf": tok})
    tok = login(client, "teacher")
    co = db.val("SELECT id FROM users WHERE email = 'coteacher@demo.agrisensehub.com'")
    assert client.post(f"/admin/user/{co}/delete?school={i['school']}", data={"_csrf": tok}).status_code == 403
    assert db.val("SELECT is_active FROM users WHERE id = ?", co) == 1


def test_reprint_cards_gives_new_pictures(client, db):
    i = ids(db)
    tok = login(client, "teacher")
    html = client.post(f"/teach/{i['cls']}/teams", data={"_csrf": tok, "do": "reset_all"}).get_data(as_text=True)
    assert html.count('class="login-card"') == 10 and "old cards no longer work" in html
    uid = db.val("SELECT id FROM users WHERE name = 'Maya L.'")
    html = client.post(f"/teach/{i['cls']}/teams", data={"_csrf": tok, "do": "reset_pics", "user_id": uid}).get_data(as_text=True)
    assert html.count('class="login-card"') == 1 and "Maya L." in html


def test_temp_password_must_be_changed_and_parent_needs_child(client, db):
    i = ids(db)
    tok = login(client, "admin")
    r = client.post(f"/admin/staff?school={i['school']}", data={"_csrf": tok, "name": "Pa", "email": "pa@x.org", "role": "parent"}, follow_redirects=True)
    assert "Choose which student" in r.get_data(as_text=True)
    assert db.val("SELECT COUNT(*) AS n FROM users WHERE email = 'pa@x.org'") == 0          # no empty account left behind
    kid = db.val("SELECT id FROM users WHERE name = 'Maya L.'")
    html = client.post(f"/admin/staff?school={i['school']}", data={"_csrf": tok, "name": "Pa", "email": "pa@x.org", "role": "parent", "child_id": kid},
                       follow_redirects=True).get_data(as_text=True)
    temp = html.split("(shown once): ")[1].split("<")[0].strip()
    client.post("/logout", data={"_csrf": tok})
    tok = csrf(client)
    client.post("/login", data={"_csrf": tok, "email": "pa@x.org", "password": temp})
    r = client.get("/me/parent")
    assert r.status_code == 302 and r.headers["Location"].endswith("/account")
    tok = csrf(client, "/account")
    client.post("/account", data={"_csrf": tok, "current": temp, "new": "brand-new-pass-1", "again": "brand-new-pass-1"})
    assert "Maya L." in client.get("/me/parent").get_data(as_text=True)


def test_farm_advisor_and_predict_check(client, db):
    i = ids(db)
    tok = login_student(client, db)                       # team 1, tray A: sandy + lettuce
    html = client.get("/me/tray").get_data(as_text=True)
    assert "Irrigation advisor" in html and "Refill point" in html
    from agrisense.services.agronomy import bands
    b = bands({"soil": "sandy", "crop": "lettuce"})
    assert b["refill"] == 16.5 and b["fc"] == 21.0          # 21 - 0.30 x (21 - 6)
    client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "30", "prediction": "19", "reason": "below refill"})
    assert db.val("SELECT prediction FROM pump_requests WHERE team_id = ? AND status = 'pending'", i["t1"]) == 19.0
    # one-click rule template
    client.post("/studio/actions", data={"_csrf": tok, "do": "template", "tpl": "water"})
    a = db.one("SELECT * FROM actions WHERE name = 'Water at the refill point'")
    assert a["threshold"] == "16.5" and a["approved_by"] is None
    live = client.get(f"/api/class/{i['cls']}/live").json
    assert all("advice" in t for t in live["trays"])


def test_check_fills_actual_after_watering(client, db):
    i = ids(db)
    tok = login_student(client, db, "Liam T.", code="AGRI05")          # simulated class
    client.post("/me/tray", data={"_csrf": tok, "do": "water", "seconds": "60", "prediction": "25", "reason": "dry"})
    client.post("/logout", data={"_csrf": tok})
    tok = login(client, "teacher")
    rid = db.val("SELECT id FROM pump_requests WHERE class_id = ? AND status = 'pending'", i["sim"])
    client.post(f"/teach/{i['sim']}/pump/{rid}", data={"_csrf": tok, "do": "approve"})
    db.run("UPDATE pump_requests SET decided_at = '2020-01-01T00:00:00Z', moisture_before = 10 WHERE id = ?", rid)
    db.commit()
    client.post("/logout", data={"_csrf": tok})
    login_student(client, db, "Liam T.", code="AGRI05")
    html = client.get("/me/tray").get_data(as_text=True)
    assert db.val("SELECT moisture_after FROM pump_requests WHERE id = ?", rid) is not None
    assert "Decision log" in html


def test_migration_adds_new_columns(tmp_path):
    import sqlite3
    from agrisense.db import Database
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE trays (id TEXT PRIMARY KEY, kit_id TEXT NOT NULL, letter TEXT NOT NULL, soil TEXT NOT NULL, label TEXT NOT NULL)")
    con.commit(); con.close()
    Database(f"sqlite:///{path}").init_schema()
    cols = [r[1] for r in sqlite3.connect(path).execute("PRAGMA table_info(trays)")]
    assert "crop" in cols


def test_grow_light_dims_and_clamps(client, app, db):
    i = ids(db)
    tok = login(client, "teacher")
    s = lambda v: client.post(f"/api/studio/{i['t1']}/set", json={"feed": "agri03-team-1.growlight", "value": v}, headers={"X-CSRF": tok}).json
    assert s("150")["value"] == "100"          # clamped to 0-100 %
    assert s("40")["value"] == "40"
    assert s("ON")["value"] == "100" and s("OFF")["value"] == "0"
    cmds = client.get("/api/v1/commands", headers={"X-Device-Key": device_key(app, "TR-DEM1")}).json["commands"]
    assert cmds == ["SET,growlight,100", "SET,growlight,40", "SET,growlight,100", "SET,growlight,0"]


def test_toggle_on_off_works_on_number_outputs(client, app, db):
    """A dashboard toggle sends ON/OFF; motor, LED bar and vent take numbers (was: 'could not convert string to float')."""
    i = ids(db)
    tok = login(client, "teacher")
    s = lambda comp, v: client.post(f"/api/studio/{i['t1']}/set", json={"feed": f"agri03-team-1.{comp}", "value": v}, headers={"X-CSRF": tok}).json
    assert s("motor", "ON")["value"] == "100" and s("motor", "OFF")["value"] == "0"
    assert s("ledbar", "ON")["value"] == "10" and s("ledbar", "OFF")["value"] == "0"
    assert s("vent", "ON")["value"] == "90" and s("vent", "OFF")["value"] == "0"
    assert s("motor", "-40")["value"] == "-40"       # sliders still send numbers


def test_class_rename_change_kit_archive_restore(client, db):
    i = ids(db)
    tok = login(client, "admin")
    client.post(f"/admin/kits?school={i['school']}", data={"_csrf": tok, "name": "Soil bench 2"})
    kit2 = db.val("SELECT id FROM kits WHERE name = 'Soil bench 2'")
    letter = lambda team_id: db.val("SELECT tr.letter FROM teams t JOIN trays tr ON tr.id = t.tray_id WHERE t.id = ?", team_id)
    before = letter(i["t1"])
    r = client.post(f"/admin/classes/{i['cls']}?school={i['school']}", data={"_csrf": tok, "do": "edit", "name": "Period 3 (bench 2)", "kit_id": kit2})
    assert r.status_code == 302
    assert db.val("SELECT kit_id FROM classes WHERE id = ?", i["cls"]) == kit2
    assert db.val("SELECT name FROM classes WHERE id = ?", i["cls"]) == "Period 3 (bench 2)"
    assert letter(i["t1"]) == before                                      # same tray letter, new kit
    assert db.val("SELECT tr.kit_id FROM teams t JOIN trays tr ON tr.id = t.tray_id WHERE t.id = ?", i["t1"]) == kit2
    # archive: hidden from the class list and the roles table, students can't sign in, nothing deleted
    client.post(f"/admin/classes/{i['cls']}?school={i['school']}", data={"_csrf": tok, "do": "archive"})
    html = client.get(f"/admin/people?school={i['school']}").get_data(as_text=True)
    assert "Restore" in html
    assert db.val("SELECT COUNT(*) AS n FROM teams WHERE class_id = ?", i["cls"]) > 0
    from agrisense.rbac import classes_for
    teacher_ms = db.q("SELECT * FROM memberships WHERE class_id = ? AND role = 'teacher'", i["cls"])
    assert i["cls"] not in [c["id"] if isinstance(c, dict) else c for c in (classes_for(db, teacher_ms) or [])]
    client.post(f"/admin/classes/{i['cls']}?school={i['school']}", data={"_csrf": tok, "do": "restore"})
    assert db.val("SELECT archived_at FROM classes WHERE id = ?", i["cls"]) is None


def test_teacher_renames_and_adds_team(client, app):
    tok = login(client, "teacher")
    with app.app_context():
        from agrisense.db import get_db
        d = get_db()
        c = d.one("SELECT * FROM classes WHERE code = 'AGRI03'")
        t = d.one("SELECT * FROM teams WHERE class_id = ? ORDER BY name LIMIT 1", c["id"])
        n = d.val("SELECT COUNT(*) FROM teams WHERE class_id = ?", c["id"])
    page = client.get(f"/teach/{c['id']}/teams").text
    assert 'value="rename_team"' in page and "Add a team" in page
    client.post(f"/teach/{c['id']}/teams", data={"_csrf": tok, "do": "rename_team", "team_id": t["id"], "name": "Tomato Team"})
    client.post(f"/teach/{c['id']}/teams", data={"_csrf": tok, "do": "add_team"})
    with app.app_context():
        from agrisense.db import get_db
        d = get_db()
        t2 = d.one("SELECT * FROM teams WHERE id = ?", t["id"])
        assert t2["name"] == "Tomato Team" and t2["slug"] == t["slug"]
        assert d.val("SELECT COUNT(*) FROM teams WHERE class_id = ?", c["id"]) == n + 1


def test_class_team_count_dropdown(client, db):
    i = ids(db)
    tok = login(client, "admin")
    n = lambda: db.val("SELECT COUNT(*) AS n FROM teams WHERE class_id = ?", i["cls"])
    kit = db.val("SELECT kit_id FROM classes WHERE id = ?", i["cls"])
    start = n()
    url = f"/admin/classes/{i['cls']}?school={i['school']}"
    client.post(url, data={"_csrf": tok, "do": "edit", "name": "P3", "kit_id": kit, "teams": str(start + 3)})
    assert n() == start + 3
    client.post(url, data={"_csrf": tok, "do": "edit", "name": "P3", "kit_id": kit, "teams": "1"})
    # the three new empty teams go; the seeded teams have students so they stay
    assert n() == start
    assert 'name="teams"' in client.get(f"/admin/people?school={i['school']}").get_data(as_text=True)


def test_admin_renames_kit_and_device_nickname(client, db):
    i = ids(db)
    tok = login(client, "admin")
    kit = db.one("SELECT * FROM kits WHERE school_id = ? LIMIT 1", i["school"])
    client.post(f"/admin/kits/{kit['id']}?school={i['school']}", data={"_csrf": tok, "name": "Bench 1, Room 104"})
    assert db.val("SELECT name FROM kits WHERE id = ?", kit["id"]) == "Bench 1, Room 104"
    dev = db.one("SELECT * FROM devices WHERE school_id = ? AND kind = 'gateway' LIMIT 1", i["school"]) or \
        db.one("SELECT * FROM devices WHERE school_id = ? AND kind NOT IN ('node','deck','trainer') LIMIT 1", i["school"])
    if dev:
        client.post(f"/admin/devices/{dev['id']}?school={i['school']}",
                    data={"_csrf": tok, "do": "assign", "name": "Greenhouse gateway", "kit_id": kit["id"]})
        row = db.one("SELECT name, kit_id FROM devices WHERE id = ?", dev["id"])
        assert row["name"] == "Greenhouse gateway" and row["kit_id"] == kit["id"]
    html = client.get(f"/admin/devices?school={i['school']}").get_data(as_text=True)
    assert "Rename kit" in html and "Bench 1, Room 104" in html


def test_owner_buy_list(client, db):
    assert client.get("/staff/buy-list").status_code == 302      # signed out -> login
    login(client, "owner")
    assert "Buy list" in client.get("/staff/").get_data(as_text=True)
    page = client.get("/staff/buy-list?kits=10").get_data(as_text=True)
    assert "Adafruit 4566" in page and "Adafruit 4681" in page and "SEN0193" in page
    csv_text = client.get("/staff/buy-list.csv?kits=10").get_data(as_text=True)
    assert "TOTAL" in csv_text and ",20," in csv_text            # 2 Qwiic cables x 10 kits
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    login(client, "admin")
    assert client.get("/staff/buy-list").status_code == 403      # school admins can't see it
