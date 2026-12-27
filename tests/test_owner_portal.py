"""Owner portal: two-step sign-in for staff, all schools, client page, health flags, staff audit log."""
import re

from conftest import csrf, login, staff_code, two_step


def _password_only(client, who):
    tok = csrf(client)
    return client.post("/login", data={"_csrf": tok, "email": f"{who}@demo.agrisensehub.com", "password": "agrisense-demo-2026"})


def test_staff_password_alone_is_not_enough(client, db):
    r = _password_only(client, "owner")
    assert r.status_code == 302 and r.headers["Location"].endswith("/login/two-step/setup")
    r = client.get("/staff/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]          # not signed in yet


def test_teachers_sign_in_without_two_step(client):
    r = _password_only(client, "teacher")
    assert r.status_code == 302 and "two-step" not in r.headers["Location"]


def test_two_step_setup_then_code_and_logging(client, db):
    login(client, "owner")                                  # first time: setup
    owner = db.one("SELECT * FROM users WHERE email = 'owner@demo.agrisensehub.com'")
    assert owner["totp_secret"] and len(owner["totp_recovery"]) > 10
    assert client.get("/staff/").status_code == 200
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    # wrong code: refused and logged
    _password_only(client, "owner")
    tok = csrf(client, "/login/two-step")
    r = client.post("/login/two-step", data={"_csrf": tok, "code": "000000"})
    assert r.status_code == 401
    # right code: in
    r = client.post("/login/two-step", data={"_csrf": tok, "code": staff_code(client, "owner")})
    assert r.status_code == 302
    acts = [a["action"] for a in db.q("SELECT action FROM audit_log WHERE user_id = ? ORDER BY id", owner["id"])]
    for a in ("security.two_step_on", "signin.ok", "signout", "signin.failed"):
        assert a in acts, a
    page = client.get("/staff/audit?kind=signin").get_data(as_text=True)
    assert "signin.failed" in page and "wrong two-step code" in page


def test_recovery_code_works_once(client, db):
    _password_only(client, "owner")
    html = client.get("/login/two-step/setup").get_data(as_text=True)
    tok = re.search(r'name="csrf" content="([^"]+)"', html).group(1)
    import time
    from agrisense.auth import totp_code
    with client.session_transaction() as s:
        secret = s["mfa_secret"]
    page = client.post("/login/two-step/setup", data={"_csrf": tok, "code": totp_code(secret, int(time.time() // 30))}).get_data(as_text=True)
    code = re.findall(r"<div>([0-9a-f]{4}-[0-9a-f]{4})</div>", page)[0]
    for expect in (302, 401):
        client.post("/logout", data={"_csrf": csrf(client, "/")})
        _password_only(client, "owner")
        r = client.post("/login/two-step", data={"_csrf": csrf(client, "/login/two-step"), "code": code})
        assert r.status_code == expect


def test_owner_can_reset_staff_two_step(client, db):
    login(client, "support")                                # support sets up two-step
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    assert db.val("SELECT totp_secret FROM users WHERE email = 'support@demo.agrisensehub.com'")
    tok = login(client, "owner")
    mid = db.val("SELECT m.id FROM memberships m JOIN users u ON u.id = m.user_id WHERE u.email = 'support@demo.agrisensehub.com'")
    client.post("/staff/staff", data={"_csrf": tok, "do": "reset_two_step", "mid": mid})
    assert db.val("SELECT totp_secret FROM users WHERE email = 'support@demo.agrisensehub.com'") is None
    assert db.val("SELECT COUNT(*) AS n FROM audit_log WHERE action = 'security.two_step_reset'") == 1


def test_all_schools_and_client_page(client, db):
    login(client, "owner")
    page = client.get("/staff/schools").get_data(as_text=True)
    assert "All schools" in page and "Boone County" in page
    assert re.search(r'pill (ok|warn|bad)">(green|yellow|red)', page)
    # account facts only: no student names on the owner pages
    student = db.val("SELECT u.name FROM users u JOIN memberships m ON m.user_id = u.id WHERE m.role = 'student' LIMIT 1")
    assert student not in page
    csv_text = client.get("/staff/schools?fmt=csv").get_data(as_text=True)
    assert csv_text.startswith("School,Client") and "Boone County" in csv_text
    oid = db.val("SELECT id FROM orgs WHERE kind = 'client' LIMIT 1")
    page = client.get(f"/staff/client/{oid}").get_data(as_text=True)
    assert "Contacts" in page and "Plan and privacy" in page and student not in page
    acts = [a["action"] for a in db.q("SELECT action FROM audit_log")]
    assert "staff.view_client" in acts and "staff.export" in acts


def test_audit_is_owner_only_and_schools_need_client_permission(client):
    login(client, "finance")
    assert client.get("/staff/audit").status_code == 403
    assert client.get("/staff/schools").status_code == 200       # finance has clients.view
    client.post("/logout", data={"_csrf": csrf(client, "/")})
    login(client, "admin")                                         # a school admin: not staff
    assert client.get("/staff/schools").status_code == 403


def test_health_rules():
    from agrisense.services.accounts import health
    base = dict(approved=1, last_active=None, created_days=40, devices_offline=0, overdue=0, unpaid=0,
                renews_on=None, status="active", dpa="signed")
    assert health(base)[0] == "red"                               # never used after 40 days
    from agrisense.db import now
    ok = dict(base, last_active=now(), last_contact=now()[:10])
    assert health(ok) == ("green", [])
    assert health(dict(ok, last_contact=None))[1] == ["No contact logged"]
    assert health(dict(ok, usage_drop=60))[0] == "yellow"
    assert health(dict(ok, suspended_at=now()))[0] == "red"
    assert health(dict(ok, devices_offline=2))[0] == "yellow"
    assert health(dict(ok, overdue=1))[0] == "red"
