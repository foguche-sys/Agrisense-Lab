"""AgriSense Hub staff console: clients and schools, device inventory (make serials + keys), fleet health,
quotes and invoices, leads, staff roles. Support only sees a school while the school has granted access."""
import secrets

from flask import Blueprint, Response, abort, g, redirect, render_template, request, session, url_for

from .. import auth
from ..db import ago, jdump, jload, new_id, now
from ..rbac import PLATFORM_ROLES, can, platform_org_id
from ..services.audit import log
from .util import claim_code, db, err, ok

bp = Blueprint("staff", __name__, url_prefix="/staff")
PREFIX = {"gateway": "GW", "node": "ND", "deck": "DK", "pump": "PM", "trainer": "TR"}


@bp.before_request
def _staff_only():
    if not g.user:
        return redirect(url_for("public.login", next=request.path))
    if not any(m["role"] in PLATFORM_ROLES and m["org_id"] == platform_org_id(db()) for m in g.memberships):
        abort(403)
    if not session.get("mfa"):
        # Signed in before two-step sign-in existed, or by another route: sign in again with the code.
        session.clear()
        err("Staff pages need two-step sign-in. Sign in again.")
        return redirect(url_for("public.login", next=request.path))


def sp(perm):
    return can(db(), g.memberships, perm)


@bp.route("/")
def console():
    d = db()
    clients = d.q("""SELECT o.*, (SELECT COUNT(*) FROM schools s WHERE s.org_id = o.id) AS schools,
                     (SELECT p.name FROM subscriptions su JOIN plans p ON p.id = su.plan_id WHERE su.org_id = o.id ORDER BY su.created_at DESC LIMIT 1) AS plan,
                     (SELECT status FROM privacy_agreements pa WHERE pa.org_id = o.id LIMIT 1) AS dpa
                     FROM orgs o WHERE o.kind = 'client' ORDER BY o.name""") if (sp("platform.clients") or sp("platform.clients.view")) else []
    fleet = {k: d.val("SELECT COUNT(*) AS n FROM devices WHERE status = ?", k) for k in ("inventory", "online", "offline", "retired")}
    stale = d.q("SELECT dv.serial, dv.kind, dv.last_seen, s.name AS school FROM devices dv JOIN schools s ON s.id = dv.school_id "
                "WHERE dv.status != 'retired' AND (dv.last_seen IS NULL OR dv.last_seen < ?) ORDER BY dv.last_seen LIMIT 20", ago(hours=2)) \
        if (sp("platform.fleet") or sp("device.health")) else []
    leads = d.q("SELECT * FROM leads ORDER BY created_at DESC LIMIT 20") if (sp("platform.clients.leads") or sp("platform.clients")) else []
    waiting = d.q("""SELECT o.*, u.name AS person, u.email FROM orgs o
                     LEFT JOIN memberships m ON m.org_id = o.id AND m.role = 'client_admin' LEFT JOIN users u ON u.id = m.user_id
                     WHERE o.kind = 'client' AND o.approved = 0 ORDER BY o.created_at""") if sp("platform.clients") else []
    pilots = d.q("SELECT * FROM pilot_signups ORDER BY created_at DESC LIMIT 50") if (sp("platform.clients.leads") or sp("platform.clients")) else []
    invoices = d.q("SELECT i.*, o.name AS client FROM invoices i JOIN orgs o ON o.id = i.org_id ORDER BY i.created_at DESC LIMIT 30") \
        if (sp("platform.billing") or sp("platform.quotes")) else []
    grants = d.q("SELECT sa.*, s.name AS school FROM support_access sa JOIN schools s ON s.id = sa.school_id WHERE sa.expires_at > ? ORDER BY sa.expires_at", now()) \
        if sp("platform.support") else []
    staff = d.q("SELECT u.name, u.email, u.last_login, u.totp_secret IS NOT NULL AS two_step, m.role, m.id AS mid, m.user_id "
                "FROM memberships m JOIN users u ON u.id = m.user_id WHERE m.org_id = ? ORDER BY u.name",
                platform_org_id(d)) if sp("platform.staff") else []
    alive = d.q("SELECT dv.status, COUNT(*) AS n FROM devices dv GROUP BY dv.status")
    health = None
    if sp("platform.clients") or sp("platform.clients.view"):
        from ..services.accounts import school_rows, summary
        health = summary(school_rows(d))
    return render_template("staff/console.html", clients=clients, fleet=fleet, stale=stale, leads=leads, pilots=pilots, invoices=invoices,
                           grants=grants, staff=staff, alive=alive, roles=PLATFORM_ROLES, waiting=waiting, health=health)


@bp.route("/approve", methods=["POST"])
def approve():
    """Approve (or decline) a school that signed up on the website. Until approved its people see only the
    'waiting for approval' page. Decline locks the sign-up account; nothing else is deleted."""
    if not sp("platform.clients"):
        abort(403)
    d = db()
    org = d.one("SELECT * FROM orgs WHERE id = ? AND kind = 'client'", request.form.get("org_id"))
    if not org:
        abort(404)
    if request.form.get("do") == "approve":
        d.run("UPDATE orgs SET approved = 1, approved_at = ? WHERE id = ?", now(), org["id"])
        d.run("UPDATE subscriptions SET status = 'trial' WHERE org_id = ? AND status = 'pending'", org["id"])
        log(d, "org.approve", org["name"], org_id=org["id"])
        ok(f"{org['name']} approved. Email the teacher that they can sign in.")
    elif request.form.get("do") == "decline":
        d.run("UPDATE users SET is_active = 0 WHERE id IN (SELECT user_id FROM memberships WHERE org_id = ?)", org["id"])
        d.run("UPDATE subscriptions SET status = 'declined' WHERE org_id = ? AND status = 'pending'", org["id"])
        log(d, "org.decline", org["name"], org_id=org["id"])
        ok(f"{org['name']} declined. Its sign-up account can no longer sign in.")
    else:
        abort(400)
    return redirect(url_for("staff.console"))


@bp.route("/inventory", methods=["GET", "POST"])
def inventory():
    if not sp("platform.fleet"):
        abort(403)
    d = db()
    made = []
    if request.method == "POST":
        kind = request.form.get("kind")
        if kind not in PREFIX:
            abort(400)
        n = max(1, min(50, int(request.form.get("count") or 1)))
        for _ in range(n):
            while True:
                serial = f"{PREFIX[kind]}-{secrets.token_hex(2).upper()}"
                if not d.val("SELECT id FROM devices WHERE serial = ?", serial):
                    break
            key = auth.new_key("dev")
            cc = claim_code()
            d.insert("devices", id=new_id("dv"), serial=serial, kind=kind, claim_code=cc, key_hash=auth.hash_key(key),
                     status="inventory", config=jdump({}), created_at=now())
            made.append({"serial": serial, "kind": kind, "claim_code": cc, "key": key})
        log(d, "inventory.add", f"{n} × {kind}", org_id=platform_org_id(d))
        if request.form.get("fmt") == "csv":
            lines = ["serial,kind,claim_code,device_key"] + [f"{m['serial']},{m['kind']},{m['claim_code']},{m['key']}" for m in made]
            return Response("\n".join(lines) + "\n", mimetype="text/csv",
                            headers={"Content-Disposition": f'attachment; filename="agrisense-labels-{now()[:10]}.csv"'})
    devs = d.q("""SELECT dv.*, s.name AS school, (SELECT sh.number || ' to ' || o.name FROM shipment_items si JOIN shipments sh ON sh.id = si.shipment_id
                  JOIN orgs o ON o.id = sh.org_id WHERE si.device_id = dv.id LIMIT 1) AS shipped
                  FROM devices dv LEFT JOIN schools s ON s.id = dv.school_id ORDER BY dv.created_at DESC LIMIT 300""")
    return render_template("staff/inventory.html", made=made, devices=devs, kinds=PREFIX)


@bp.route("/invoices", methods=["POST"])
def invoices():
    if not (sp("platform.billing") or sp("platform.quotes")):
        abort(403)
    d = db()
    f = request.form
    act = f.get("do")
    if act == "create":
        org = d.one("SELECT * FROM orgs WHERE id = ? AND kind = 'client'", f.get("org_id"))
        if not org:
            err("Choose a client.")
            return redirect(url_for("staff.console"))
        lines = []
        for desc, qty, unit in zip(f.getlist("desc"), f.getlist("qty"), f.getlist("unit")):
            if desc.strip():
                try:
                    lines.append({"desc": desc[:120], "qty": int(qty or 1), "unit_cents": int(round(float(unit or 0) * 100))})
                except ValueError:
                    err("Check the quantity and price fields.")
                    return redirect(url_for("staff.console"))
        kind = "quote" if f.get("kind") == "quote" else "invoice"
        seq = (d.val("SELECT COUNT(*) AS n FROM invoices WHERE kind = ?", kind) or 0) + 1
        number = ("Q-" if kind == "quote" else "INV-") + f"{1000 + seq}"
        d.insert("invoices", id=new_id("in"), org_id=org["id"], number=number, kind=kind, lines=jdump(lines),
                 amount_cents=sum(l["qty"] * l["unit_cents"] for l in lines), status="sent", due_on=f.get("due_on") or None, created_at=now())
        log(d, "billing.create", number, org_id=org["id"])
        ok(f"{number} created.")
    elif act in ("paid", "void"):
        if not sp("platform.billing"):
            abort(403)
        inv = d.one("SELECT * FROM invoices WHERE id = ?", f.get("invoice_id"))
        if inv:
            d.update("invoices", inv["id"], status="paid" if act == "paid" else "void", paid_via=f.get("paid_via") or inv["paid_via"])
            log(d, f"billing.{act}", inv["number"], org_id=inv["org_id"])
            ok(f"{inv['number']} marked {act}.")
    return redirect(url_for("staff.console"))


@bp.route("/invoice/<iid>")
def invoice(iid):
    d = db()
    inv = d.one("SELECT i.*, o.name AS client FROM invoices i JOIN orgs o ON o.id = i.org_id WHERE i.id = ?", iid)
    if not inv:
        abort(404)
    if not (sp("platform.billing") or sp("platform.quotes")):
        abort(403)
    return render_template("billing/invoice.html", inv=inv, lines=jload(inv["lines"], []))


@bp.route("/staff", methods=["POST"])
def staff_roles():
    if not sp("platform.staff"):
        abort(403)
    d = db()
    f = request.form
    if f.get("do") == "remove":
        m = d.one("SELECT * FROM memberships WHERE id = ? AND org_id = ?", f.get("mid"), platform_org_id(d))
        if m and m["user_id"] != g.user["id"]:
            d.run("DELETE FROM memberships WHERE id = ?", m["id"])
            who = d.one("SELECT email FROM users WHERE id = ?", m["user_id"])
            log(d, "staff.remove", f"{who['email'] if who else m['user_id']} -> {m['role']}", org_id=platform_org_id(d))
            ok("Staff role removed.")
        return redirect(url_for("staff.console"))
    if f.get("do") == "reset_password":
        m = d.one("SELECT * FROM memberships WHERE id = ? AND org_id = ?", f.get("mid"), platform_org_id(d))
        if m and m["user_id"] != g.user["id"]:
            who = d.one("SELECT email, name FROM users WHERE id = ?", m["user_id"])
            temp = auth.temp_password(d, m["user_id"])
            log(d, "security.password_reset", f"temporary password for {who['email']}", org_id=platform_org_id(d))
            ok(f"Temporary password for {who['name']} (shown once, give it to them in person or by phone): {temp}  "
               "They must choose their own at sign-in. Two-step sign-in is unchanged.")
        return redirect(url_for("staff.console"))
    if f.get("do") == "reset_two_step":
        m = d.one("SELECT * FROM memberships WHERE id = ? AND org_id = ?", f.get("mid"), platform_org_id(d))
        if m and m["user_id"] != g.user["id"]:
            d.update("users", m["user_id"], totp_secret=None, totp_recovery=None, totp_last_step=None)
            who = d.one("SELECT email FROM users WHERE id = ?", m["user_id"])
            log(d, "security.two_step_reset", f"reset for {who['email']}", org_id=platform_org_id(d))
            from ..services import mailer
            mailer.alert_owners(d, f"Two-step sign-in reset for {who['email']}",
                                f"{g.user['name']} reset two-step sign-in for {who['email']}. They will scan a new QR code at their next sign-in.")
            ok(f"Two-step sign-in reset for {who['email']}. They set it up again at their next sign-in.")
        return redirect(url_for("staff.console"))
    role = f.get("role")
    email = (f.get("email") or "").lower().strip()
    if role not in PLATFORM_ROLES or "@" not in email:
        err("Enter an email and pick a role.")
        return redirect(url_for("staff.console"))
    u = d.one("SELECT * FROM users WHERE email = ?", email)
    temp = None
    if not u:
        temp = secrets.token_urlsafe(9)
        uid = auth.create_user(d, f.get("name") or email.split("@")[0], email, temp, must_change=True)
    else:
        uid = u["id"]
    auth.add_membership(d, uid, role, org_id=platform_org_id(d))
    log(d, "staff.grant", f"{email} -> {role}", org_id=platform_org_id(d))
    from ..services import mailer
    mailer.alert_owners(d, f"New staff role: {email} is {PLATFORM_ROLES[role]}",
                        f"{g.user['name']} gave {email} the role {PLATFORM_ROLES[role]} on AgriSense Hub. If this is unexpected, remove it on the console.")
    ok(f"{email} is now {PLATFORM_ROLES[role]}." + (f" Temporary password (shown once): {temp}" if temp else ""))
    return redirect(url_for("staff.console"))


@bp.route("/school/<sid>")
def school(sid):
    """Support view of one school: devices and alerts only, and only while the school has granted access."""
    d = db()
    s = d.one("SELECT * FROM schools WHERE id = ?", sid)
    if not s:
        abort(404)
    granted = d.one("SELECT * FROM support_access WHERE school_id = ? AND expires_at > ?", sid, now())
    if not (sp("platform.clients") or ((sp("platform.support") or sp("device.health")) and granted)):
        abort(403)
    devs = d.q("SELECT * FROM devices WHERE school_id = ? ORDER BY kind, serial", sid)
    alerts = d.q("SELECT * FROM alerts WHERE school_id = ? ORDER BY created_at DESC LIMIT 30", sid)
    log(d, "support.view", s["name"], school_id=sid)
    return render_template("staff/school.html", s=s, devices=devs, alerts=alerts, granted=granted)


def _clients_ok():
    return sp("platform.clients") or sp("platform.clients.view")


def _csv(name, header, rows):
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    w.writerows(rows)
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={name}"})


@bp.route("/schools")
def schools():
    """Every school account: plan, dates, counts, devices, invoices and a health flag. No student names."""
    if not _clients_ok():
        abort(403)
    from ..services.accounts import school_rows, summary
    q = (request.args.get("q") or "").strip()
    rows = school_rows(db(), q=q or None)
    tot = summary(rows)
    want = request.args.get("health")
    if want in ("green", "yellow", "red"):
        rows = [r for r in rows if r["health"] == want]
    if request.args.get("fmt") == "csv":
        log(db(), "staff.export", f"schools.csv ({len(rows)} rows)", org_id=platform_org_id(db()))
        return _csv("agrisense_schools.csv",
                    ["School", "Client", "Type", "City", "State", "Plan", "Plan status", "Renews/ends", "Teachers", "Students",
                     "Classes", "Kits", "Devices", "Devices offline", "Last sign-in", "Unpaid invoices", "Past due", "Privacy agreement",
                     "Health", "Why"],
                    [[r["name"], r["org"], r["client_type"] or "", r["city"] or "", r["state"] or "", r["plan"] or "", r["status"] or "",
                      r["renews_on"] or "", r["teachers"], r["students"], r["classes"], r["kits"], r["devices"], r["devices_offline"],
                      (r["last_active"] or "")[:16], r["unpaid"], r["overdue"], r["dpa"] or "", r["health"], "; ".join(r["reasons"])]
                     for r in rows])
    return render_template("staff/schools.html", rows=rows, tot=tot, q=q, want=want)


@bp.route("/client/<oid>")
def client(oid):
    """One client (district or school): its schools, contacts, plan history, invoices, devices and staff actions."""
    if not _clients_ok():
        abort(403)
    d = db()
    o = d.one("SELECT * FROM orgs WHERE id = ? AND kind = 'client'", oid)
    if not o:
        abort(404)
    from ..services.accounts import school_rows
    rows = school_rows(d, org_id=oid)
    contacts = d.q("""SELECT u.id AS uid, u.name, u.email, u.last_login, m.role FROM memberships m JOIN users u ON u.id = m.user_id
                      LEFT JOIN schools s ON s.id = m.school_id
                      WHERE (m.org_id = ? OR s.org_id = ?) AND m.role IN ('client_admin','billing','privacy','school_admin','it')
                      ORDER BY m.role, u.name""", oid, oid)
    subs = d.q("SELECT su.*, p.name AS plan FROM subscriptions su JOIN plans p ON p.id = su.plan_id WHERE su.org_id = ? ORDER BY su.created_at DESC", oid)
    invoices = d.q("SELECT * FROM invoices WHERE org_id = ? ORDER BY created_at DESC", oid) if (sp("platform.billing") or sp("platform.quotes")) else []
    dpa = d.one("SELECT * FROM privacy_agreements WHERE org_id = ?", oid)
    devices = d.q("""SELECT dv.kind, dv.status, COUNT(*) AS n FROM devices dv JOIN schools s ON s.id = dv.school_id
                     WHERE s.org_id = ? GROUP BY dv.kind, dv.status ORDER BY dv.kind, dv.status""", oid)
    history = d.q("""SELECT a.*, u.name AS who FROM audit_log a LEFT JOIN users u ON u.id = a.user_id
                     WHERE a.org_id = ? AND a.user_id IN (SELECT user_id FROM memberships WHERE org_id = ?)
                     ORDER BY a.created_at DESC LIMIT 30""", oid, platform_org_id(d))
    from ..services.accounts import weekly_usage
    usage = {r["id"]: weekly_usage(d, r["id"]) for r in rows}
    notes = d.q("SELECT n.*, u.name AS who FROM client_notes n LEFT JOIN users u ON u.id = n.user_id WHERE n.org_id = ? "
                "ORDER BY n.contact_on DESC, n.created_at DESC LIMIT 50", oid)
    shipments = d.q("""SELECT sh.*, s.name AS school, (SELECT COUNT(*) FROM shipment_items si WHERE si.shipment_id = sh.id) AS n
                       FROM shipments sh LEFT JOIN schools s ON s.id = sh.school_id WHERE sh.org_id = ? ORDER BY sh.created_at DESC""", oid)
    tickets = d.q("SELECT * FROM tickets WHERE org_id = ? ORDER BY updated_at DESC LIMIT 20", oid)
    deletions = d.q("SELECT del.*, u.name AS who FROM deletions del LEFT JOIN users u ON u.id = del.done_by WHERE del.org_id = ? "
                    "ORDER BY del.created_at DESC", oid)
    import json
    for x in deletions:
        x["items"] = json.loads(x["counts"] or "{}")
    log(d, "staff.view_client", o["name"], org_id=oid)
    return render_template("staff/client.html", o=o, rows=rows, contacts=contacts, subs=subs, invoices=invoices, dpa=dpa,
                           devices=devices, history=history, usage=usage, notes=notes, shipments=shipments, tickets=tickets,
                           deletions=deletions, today=now()[:10])


@bp.route("/client/<oid>/do", methods=["POST"])
def client_do(oid):
    """Owner actions on one client: notes, suspend / reactivate, contact password reset, renewal reminder,
    and deleting a school's data. Every one is logged."""
    d = db()
    o = d.one("SELECT * FROM orgs WHERE id = ? AND kind = 'client'", oid)
    if not o:
        abort(404)
    f = request.form
    act = f.get("do")
    from ..services import mailer
    back = redirect(url_for("staff.client", oid=oid))
    if act == "note":
        if not _clients_ok():
            abort(403)
        body = (f.get("body") or "").strip()
        if not body:
            err("Write what happened.")
            return back
        kind = f.get("kind") if f.get("kind") in ("call", "email", "meeting", "note") else "note"
        day = (f.get("contact_on") or now()[:10])[:10]
        d.insert("client_notes", id=new_id("cn"), org_id=oid, user_id=g.user["id"], kind=kind, body=body[:2000], contact_on=day, created_at=now())
        log(d, "staff.note", f"{kind} on {day}", org_id=oid)
        ok("Note saved.")
        return back
    if not sp("platform.clients"):
        abort(403)
    if act == "suspend":
        reason = (f.get("reason") or "").strip()[:120] or "paused by AgriSense Hub"
        d.run("UPDATE orgs SET suspended_at = ?, suspended_reason = ? WHERE id = ?", now(), reason, oid)
        log(d, "staff.suspend", f"{o['name']}: {reason}", org_id=oid)
        for e in mailer.client_contacts(d, oid, roles=("client_admin", "billing", "school_admin")):
            mailer.send(d, e, "Your AgriSense Lab account is paused",
                        f"Hello,\n\nAgriSense Hub has paused the AgriSense Lab account for {o['name']} ({reason}).\n\n"
                        "Teachers and students can't open lessons until it is turned back on. Nothing has been deleted: classes, "
                        "student work and sensor readings are kept.\n\nReply to this email to sort it out.", kind="suspend")
        ok(f"{o['name']} is suspended. Its people see a 'paused' page; all data is kept.")
    elif act == "reactivate":
        d.run("UPDATE orgs SET suspended_at = NULL, suspended_reason = NULL WHERE id = ?", oid)
        log(d, "staff.reactivate", o["name"], org_id=oid)
        for e in mailer.client_contacts(d, oid, roles=("client_admin", "billing", "school_admin")):
            mailer.send(d, e, "Your AgriSense Lab account is back on",
                        f"Hello,\n\nThe AgriSense Lab account for {o['name']} is active again. Everything is where you left it.", kind="suspend")
        ok(f"{o['name']} is active again.")
    elif act == "reset_contact":
        uid = f.get("uid")
        ok_user = d.one("""SELECT u.* FROM users u JOIN memberships m ON m.user_id = u.id LEFT JOIN schools s ON s.id = m.school_id
                           WHERE u.id = ? AND (m.org_id = ? OR s.org_id = ?) AND u.email IS NOT NULL AND u.is_active = 1""", uid, oid, oid)
        if not ok_user or auth.is_platform_staff(d, uid):
            abort(403)
        how = f.get("how")
        if how == "email":
            token = auth.start_reset(d, ok_user)
            mailer.send(d, ok_user["email"], "Reset your AgriSense Lab password",
                        f"Hi {ok_user['name']},\n\nAgriSense Hub support sent you this link to choose a new password "
                        f"(works once, for {auth.RESET_MINUTES} minutes):\n{mailer.SITE_URL}{url_for('public.reset', token=token)}", kind="reset")
            log(d, "staff.password_link", ok_user["email"], org_id=oid)
            ok(f"Reset link emailed to {ok_user['email']}.")
        else:
            temp = auth.temp_password(d, uid)
            log(d, "staff.password_reset", ok_user["email"], org_id=oid)
            ok(f"Temporary password for {ok_user['name']} (shown once; tell them by phone, never by email): {temp}")
    elif act == "renewal":
        from ..services.renewals import send_one, upcoming
        r = next((x for x in upcoming(d, days=400, past=365) if x["org_id"] == oid), None)
        if not r:
            err("This client has no plan end date to remind them about.")
        else:
            n = send_one(d, r, 0)
            log(d, "staff.renewal_reminder", f"{o['name']} ({n} emails)", org_id=oid)
            ok(f"Renewal reminder sent to {n} contact(s).")
    elif act == "delete_school":
        sid = f.get("school_id")
        sch = d.one("SELECT * FROM schools WHERE id = ? AND org_id = ?", sid, oid)
        if not sch:
            abort(404)
        if (f.get("confirm") or "").strip().lower() != sch["name"].strip().lower():
            err(f'Type the school name exactly ("{sch["name"]}") to confirm. Nothing was deleted.')
            return back
        from ..services.schooldata import delete_school
        contacts = mailer.client_contacts(d, oid, roles=("client_admin", "privacy", "school_admin"))
        school, counts = delete_school(d, sid, g.user["id"], requested_by=f.get("requested_by") or "")
        summary = ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in counts.items())
        log(d, "staff.delete_school", f"{school['name']}: {summary}"[:500], org_id=oid)
        for e in contacts:
            mailer.send(d, e, f"Data deleted: {school['name']}",
                        f"Hello,\n\nAs requested, AgriSense Hub deleted the AgriSense Lab data of {school['name']} on {now()[:10]}.\n\n"
                        f"Removed: {summary}.\n\nKept, as our agreement allows: invoices and the signed privacy agreement. "
                        "Devices were returned to unclaimed status.\n\nThis email is your confirmation of deletion.", kind="deletion")
        ok(f"Deleted all data of {school['name']}. A deletion record is kept on this page and the client's admins were emailed.")
    return back


@bp.route("/client/<oid>/export/<sid>")
def export_school(oid, sid):
    if not sp("platform.clients"):
        abort(403)
    d = db()
    sch = d.one("SELECT * FROM schools WHERE id = ? AND org_id = ?", sid, oid)
    if not sch:
        abort(404)
    from ..services.schooldata import export_zip
    data, counts = export_zip(d, sid)
    log(d, "staff.export", f"full data export of {sch['name']} ({sum(counts.values())} rows)", org_id=oid)
    safe = "".join(ch if ch.isalnum() else "_" for ch in sch["name"])[:40]
    return Response(data, mimetype="application/zip",
                    headers={"Content-Disposition": f"attachment; filename=agrisense_export_{safe}_{now()[:10]}.zip"})


@bp.route("/renewals")
def renewals():
    if not (_clients_ok() or sp("platform.billing")):
        abort(403)
    from ..services.renewals import STEPS, upcoming
    return render_template("staff/renewals.html", rows=upcoming(db(), days=60, past=30), steps=STEPS)


@bp.route("/emails")
def emails():
    """Every email the website sent (or would send, before an email service is connected). Owner only."""
    if not sp("platform.staff"):
        abort(403)
    from ..services import mailer
    rows = db().q("SELECT * FROM outbox ORDER BY id DESC LIMIT 200")
    return render_template("staff/emails.html", rows=rows, provider=mailer.provider(), sender=mailer.mail_from())


@bp.route("/shipments", methods=["GET", "POST"])
def shipments():
    """Ship kits: pick devices from inventory, record who they went to, carrier and tracking."""
    if not sp("platform.fleet"):
        abort(403)
    d = db()
    if request.method == "POST":
        f = request.form
        org = d.one("SELECT * FROM orgs WHERE id = ? AND kind = 'client'", f.get("org_id"))
        ids = request.form.getlist("device")
        if not org or not ids:
            err("Pick a client and at least one device.")
            return redirect(url_for("staff.shipments"))
        school = d.one("SELECT * FROM schools WHERE id = ? AND org_id = ?", f.get("school_id"), org["id"]) if f.get("school_id") else None
        free = {r["id"] for r in d.q(f"""SELECT id FROM devices WHERE id IN ({','.join('?' * len(ids))}) AND status = 'inventory'
                                         AND school_id IS NULL AND id NOT IN (SELECT device_id FROM shipment_items)""", *ids)}
        if not free:
            err("Those devices are already shipped or claimed.")
            return redirect(url_for("staff.shipments"))
        n = (d.val("SELECT COUNT(*) AS n FROM shipments") or 0) + 1001
        sh_id = new_id("sh")
        d.insert("shipments", id=sh_id, number=f"SH-{n}", org_id=org["id"], school_id=school["id"] if school else None,
                 carrier=(f.get("carrier") or "")[:40], tracking=(f.get("tracking") or "")[:80],
                 shipped_on=(f.get("shipped_on") or now()[:10])[:10], note=(f.get("note") or "")[:500], created_by=g.user["id"], created_at=now())
        for did in free:
            d.insert("shipment_items", id=new_id("si"), shipment_id=sh_id, device_id=did)
        log(d, "inventory.ship", f"SH-{n}: {len(free)} devices to {org['name']}", org_id=org["id"])
        ok(f"Shipment SH-{n} recorded: {len(free)} devices to {org['name']}.")
        return redirect(url_for("staff.shipments"))
    stock = d.q("""SELECT * FROM devices WHERE status = 'inventory' AND school_id IS NULL
                   AND id NOT IN (SELECT device_id FROM shipment_items) ORDER BY kind, serial""")
    clients = d.q("SELECT id, name FROM orgs WHERE kind = 'client' ORDER BY name")
    schools = d.q("SELECT s.id, s.name, s.org_id FROM schools s ORDER BY s.name")
    rows = d.q("""SELECT sh.*, o.name AS client, s.name AS school, u.name AS who FROM shipments sh JOIN orgs o ON o.id = sh.org_id
                  LEFT JOIN schools s ON s.id = sh.school_id LEFT JOIN users u ON u.id = sh.created_by ORDER BY sh.created_at DESC LIMIT 100""")
    items = {}
    for r in d.q("""SELECT si.shipment_id, dv.serial, dv.kind, dv.school_id, dv.status FROM shipment_items si JOIN devices dv ON dv.id = si.device_id"""):
        items.setdefault(r["shipment_id"], []).append(r)
    return render_template("staff/shipments.html", stock=stock, clients=clients, schools=schools, rows=rows, items=items, today=now()[:10])


def _ticket_ok():
    return sp("platform.support") or sp("platform.clients")


@bp.route("/tickets", methods=["GET", "POST"])
def tickets():
    if not _ticket_ok():
        abort(403)
    d = db()
    if request.method == "POST":
        f = request.form
        subject = (f.get("subject") or "").strip()
        if not subject:
            err("Give the ticket a subject.")
            return redirect(url_for("staff.tickets"))
        school = d.one("SELECT * FROM schools WHERE id = ?", f.get("school_id")) if f.get("school_id") else None
        org_id = school["org_id"] if school else (f.get("org_id") or None)
        n = (d.val("SELECT COUNT(*) AS n FROM tickets") or 0) + 1001
        tid = new_id("tk")
        d.insert("tickets", id=tid, number=f"T-{n}", org_id=org_id, school_id=school["id"] if school else None, subject=subject[:200],
                 contact_email=(f.get("contact_email") or "").strip()[:200] or None,
                 priority=f.get("priority") if f.get("priority") in ("low", "normal", "urgent") else "normal",
                 status="open", assigned_to=g.user["id"], created_by=g.user["id"], created_at=now(), updated_at=now())
        if (f.get("body") or "").strip():
            d.insert("ticket_notes", id=new_id("tn"), ticket_id=tid, user_id=g.user["id"], body=f["body"].strip()[:4000], created_at=now())
        log(d, "staff.ticket_open", f"T-{n}: {subject}"[:200], org_id=org_id)
        ok(f"Ticket T-{n} opened. If you need to see the school's devices, ask them to grant support access with ticket number T-{n}.")
        return redirect(url_for("staff.ticket", tid=tid))
    want = request.args.get("status") or "open"
    sql = """SELECT t.*, o.name AS client, s.name AS school, u.name AS owner FROM tickets t LEFT JOIN orgs o ON o.id = t.org_id
             LEFT JOIN schools s ON s.id = t.school_id LEFT JOIN users u ON u.id = t.assigned_to"""
    rows = d.q(sql + (" WHERE t.status = ?" if want != "all" else "") + " ORDER BY CASE t.priority WHEN 'urgent' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END, t.updated_at DESC LIMIT 200",
               *([want] if want != "all" else []))
    schools = d.q("SELECT s.id, s.name, o.name AS client FROM schools s JOIN orgs o ON o.id = s.org_id ORDER BY o.name, s.name")
    return render_template("staff/tickets.html", rows=rows, schools=schools, want=want)


@bp.route("/ticket/<tid>", methods=["GET", "POST"])
def ticket(tid):
    if not _ticket_ok():
        abort(403)
    d = db()
    t = d.one("""SELECT t.*, o.name AS client, s.name AS school FROM tickets t LEFT JOIN orgs o ON o.id = t.org_id
                 LEFT JOIN schools s ON s.id = t.school_id WHERE t.id = ?""", tid)
    if not t:
        abort(404)
    if request.method == "POST":
        f = request.form
        body = (f.get("body") or "").strip()
        status = f.get("status") if f.get("status") in ("open", "waiting", "closed") else t["status"]
        emailed = 0
        if body:
            if f.get("email") and t["contact_email"]:
                from ..services import mailer
                mailer.send(d, t["contact_email"], f"[{t['number']}] {t['subject']}",
                            f"{body}\n\n(Reply to this email, or quote {t['number']} when you contact AgriSense support.)", kind="ticket")
                emailed = 1
            d.insert("ticket_notes", id=new_id("tn"), ticket_id=tid, user_id=g.user["id"], body=body[:4000], emailed=emailed, created_at=now())
        d.run("UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?", status, now(), tid)
        log(d, "staff.ticket_update", f"{t['number']}: {status}{' + email' if emailed else ''}", org_id=t["org_id"])
        ok("Ticket updated." + (" The contact was emailed." if emailed else ""))
        return redirect(url_for("staff.ticket", tid=tid))
    notes = d.q("SELECT n.*, u.name AS who FROM ticket_notes n LEFT JOIN users u ON u.id = n.user_id WHERE n.ticket_id = ? ORDER BY n.created_at", tid)
    grant = None
    if t["school_id"]:
        grant = d.one("SELECT * FROM support_access WHERE school_id = ? AND expires_at > ? AND UPPER(ticket) = ? ORDER BY expires_at DESC",
                      t["school_id"], now(), t["number"].upper())
    return render_template("staff/ticket.html", t=t, notes=notes, grant=grant)


@bp.route("/audit")
def audit():
    """Everything AgriSense staff did: sign-ins (good and failed), approvals, invoices, inventory, role changes,
    client views, support views and exports. Owner only."""
    if not sp("platform.staff"):
        abort(403)
    d = db()
    pid = platform_org_id(d)
    staff_ids = [r["user_id"] for r in d.q("SELECT DISTINCT user_id FROM memberships WHERE org_id = ?", pid)]
    who = request.args.get("who") or ""
    kind = request.args.get("kind") or ""
    days = max(1, min(365, request.args.get("days", 30, type=int) or 30))
    from ..db import ago
    sql = """SELECT a.*, u.name AS who, u.email, o.name AS client, s.name AS school FROM audit_log a
             LEFT JOIN users u ON u.id = a.user_id LEFT JOIN orgs o ON o.id = a.org_id LEFT JOIN schools s ON s.id = a.school_id
             WHERE a.created_at >= ?"""
    args = [ago(hours=24 * days)]
    if who and who in staff_ids:
        sql += " AND a.user_id = ?"
        args.append(who)
    elif staff_ids:
        sql += f" AND a.user_id IN ({','.join('?' * len(staff_ids))})"
        args += staff_ids
    if kind:
        sql += " AND a.action LIKE ?"
        args.append(f"{kind}%")
    sql += " ORDER BY a.created_at DESC LIMIT 1000"
    rows = d.q(sql, *args)
    if request.args.get("fmt") == "csv":
        log(d, "staff.export", f"audit.csv ({len(rows)} rows)", org_id=pid)
        return _csv("agrisense_staff_audit.csv", ["Time (UTC)", "Who", "Email", "Action", "Detail", "Client", "School"],
                    [[r["created_at"], r["who"] or "", r["email"] or "", r["action"], r["detail"] or "", r["client"] or "", r["school"] or ""]
                     for r in rows])
    people = d.q("SELECT DISTINCT u.id, u.name FROM users u JOIN memberships m ON m.user_id = u.id WHERE m.org_id = ? ORDER BY u.name", pid)
    kinds = [("", "Everything"), ("signin", "Sign-ins"), ("security", "Two-step changes"), ("staff", "Staff, views and exports"),
             ("org", "Approvals"), ("billing", "Quotes and invoices"), ("inventory", "Inventory"), ("support", "Support views")]
    return render_template("staff/audit.html", rows=rows, people=people, kinds=kinds, who=who, kind=kind, days=days)


@bp.route("/security", methods=["GET", "POST"])
def security():
    """Your own two-step sign-in: status, new recovery codes, recent sign-ins."""
    d = db()
    codes = None
    if request.method == "POST" and request.form.get("do") == "new_codes":
        codes, hashes = auth.new_recovery_codes()
        d.update("users", g.user["id"], totp_recovery=hashes)
        log(d, "security.recovery_codes", "new recovery codes made (old ones stop working)", org_id=platform_org_id(d))
    u = d.one("SELECT * FROM users WHERE id = ?", g.user["id"])
    import json
    left = len(json.loads(u.get("totp_recovery") or "[]"))
    mine = d.q("SELECT * FROM audit_log WHERE user_id = ? AND action LIKE 'signin%' ORDER BY created_at DESC LIMIT 15", g.user["id"])
    return render_template("staff/security.html", u=u, left=left, codes=codes, mine=mine)


@bp.route("/buy-list")
def buy_list():
    """Buy lists for lesson add-on parts, scaled to a number of kits."""
    from ..services.buylist import CHECKED, priced
    kits = max(1, min(500, request.args.get("kits", 1, type=int) or 1))
    return render_template("staff/buylist.html", lists=priced(kits), kits=kits, checked=CHECKED)


@bp.route("/buy-list.csv")
def buy_list_csv():
    import csv, io
    from ..services.buylist import CHECKED, priced
    kits = max(1, min(500, request.args.get("kits", 1, type=int) or 1))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["List", "Lesson", "Part", "SKU", "Per kit", f"Qty for {kits} kit(s)", "Unit price USD", "Line USD", "Estimate", "Link", "Note"])
    for bl in priced(kits):
        for r in bl["rows"]:
            w.writerow([bl["title"], r["lesson"], r["part"], r["sku"], r["per_kit"], r["qty"], f"{r['cents'] / 100:.2f}",
                        f"{r['line'] / 100:.2f}", "yes" if r["est"] else "", r["url"], r["note"]])
        w.writerow([bl["title"], "", "TOTAL", "", "", "", "", f"{bl['total'] / 100:.2f}", "", "", f"Prices checked {CHECKED}"])
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=agrisense_buy_list_{kits}_kits.csv"})


@bp.route("/pilots.csv")
def pilots_csv():
    """All pilot sign-ups as a spreadsheet file."""
    if not (sp("platform.clients.leads") or sp("platform.clients")):
        abort(403)
    import csv, io
    cols = ["created_at", "name", "email", "phone", "school", "district", "county", "role", "students", "interest", "start_term", "site", "notes"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    for r in db().q("SELECT * FROM pilot_signups ORDER BY created_at"):
        w.writerow([("'" + str(r[c])) if str(r[c] or "")[:1] in "=+-@" else r[c] for c in cols])
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=pilot_signups.csv"})
