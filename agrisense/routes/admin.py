"""School admin / client admin / IT: overview, people and classes, kits and devices, settings, privacy, billing, audit."""
import secrets

from flask import Blueprint, abort, g, redirect, render_template, request, url_for

from .. import auth
from ..db import ahead, jdump, jload, new_id, now
from ..rbac import ASSIGNABLE_BY, ROLES, can
from ..services import feeds as F
from ..services import privacy as P
from ..services.audit import log
from ..services.safety import school_settings
from .util import class_code, db, err, need, ok, pick_school

bp = Blueprint("admin", __name__, url_prefix="/admin")

SOIL_DEFAULT = [("A", "sandy", "Sandy"), ("B", "loam", "Loam"), ("C", "clay", "Clay"),
                ("D", "fertilized", "Fertilized loam"), ("E", "salty", "Salty loam")]


def _school_perm(perm, school):
    need(perm, school_id=school["id"])


@bp.before_request
def _signed_in():
    if not g.user:
        return redirect(url_for("public.login", next=request.path))


ADMIN_PERMS = ("people.manage", "devices.manage", "device.health", "billing.view", "privacy.manage", "audit.view", "school.settings")


@bp.route("/")
def overview():
    school, ids = pick_school()
    if not any(auth.allowed(p, school_id=school["id"]) for p in ADMIN_PERMS):
        abort(403)
    d = db()
    sid = school["id"]
    stats = {
        "classes": d.val("SELECT COUNT(*) AS n FROM classes WHERE school_id = ? AND archived_at IS NULL", sid),
        "students": d.val("SELECT COUNT(*) AS n FROM memberships m JOIN classes c ON c.id = m.class_id WHERE c.school_id = ? AND m.role = 'student'", sid),
        "teachers": d.val("SELECT COUNT(DISTINCT m.user_id) AS n FROM memberships m JOIN classes c ON c.id = m.class_id WHERE c.school_id = ? AND m.role IN ('teacher','co_teacher')", sid),
        "devices": d.val("SELECT COUNT(*) AS n FROM devices WHERE school_id = ? AND status != 'retired'", sid),
        "online": d.val("SELECT COUNT(*) AS n FROM devices WHERE school_id = ? AND status = 'online'", sid),
    }
    alerts = d.q("SELECT * FROM alerts WHERE school_id = ? AND resolved_at IS NULL ORDER BY created_at DESC LIMIT 10", sid)
    kits = d.q("SELECT * FROM kits WHERE school_id = ? ORDER BY name", sid)
    classes = d.q("SELECT c.*, k.name AS kit_name FROM classes c LEFT JOIN kits k ON k.id = c.kit_id WHERE c.school_id = ? AND c.archived_at IS NULL ORDER BY c.name", sid)
    schools = [d.one("SELECT id, name FROM schools WHERE id = ?", i) for i in ids]
    sub = d.one("SELECT s.*, p.name AS plan FROM subscriptions s JOIN plans p ON p.id = s.plan_id WHERE s.org_id = ? ORDER BY s.created_at DESC", school["org_id"])
    dpa = d.one("SELECT * FROM privacy_agreements WHERE org_id = ?", school["org_id"])
    steps = [("Register your kit", stats["devices"] > 0, url_for("admin.devices", school=sid)),
             ("Create a class", stats["classes"] > 0, url_for("admin.people", school=sid)),
             ("Add students", stats["students"] > 0, url_for("admin.people", school=sid)),
             ("Sign the privacy agreement", bool(dpa and dpa["status"] in ("signed", "countersigned")), url_for("admin.privacy", school=sid))]
    may = lambda *ps: any(auth.allowed(p, school_id=sid) for p in ps)
    opens = [may("devices.manage", "device.health"), may("people.manage"), may("people.manage"), may("privacy.manage", "privacy.request")]
    steps = [s for s, o in zip(steps, opens) if o]     # never show a step this person cannot open
    return render_template("admin/overview.html", school=school, schools=schools, stats=stats, alerts=alerts, kits=kits,
                           classes=classes, sub=sub, steps=steps)


# ---------------- people and classes ----------------

@bp.route("/people")
def people():
    school, ids = pick_school()
    need("people.manage", school_id=school["id"])
    d = db()
    sid = school["id"]
    classes = d.q("""SELECT c.*, k.name AS kit_name, (SELECT COUNT(*) FROM teams t WHERE t.class_id = c.id) AS n_teams
                     FROM classes c LEFT JOIN kits k ON k.id = c.kit_id WHERE c.school_id = ? AND c.archived_at IS NULL ORDER BY c.name""", sid)
    archived = d.q("SELECT * FROM classes WHERE school_id = ? AND archived_at IS NOT NULL ORDER BY name", sid)
    staff = d.q("""SELECT u.id, u.name, u.email, u.last_login, m.role, m.id AS mid, m.class_id, m.expires_at, c.name AS class_name
                   FROM memberships m JOIN users u ON u.id = m.user_id LEFT JOIN classes c ON c.id = m.class_id
                   WHERE (m.school_id = ? OR c.school_id = ?) AND m.role != 'student' AND c.archived_at IS NULL ORDER BY u.name""", sid, sid)
    students = d.q("""SELECT u.id, u.name, u.last_login, c.name AS class_name, t.name AS team FROM memberships m
                      JOIN users u ON u.id = m.user_id JOIN classes c ON c.id = m.class_id LEFT JOIN teams t ON t.id = m.team_id
                      WHERE c.school_id = ? AND m.role = 'student' ORDER BY c.name, u.name""", sid)
    kits = d.q("SELECT * FROM kits WHERE school_id = ?", sid)
    mine = {m["role"] for m in g.memberships}
    assignable = sorted({r for role in mine for r in ASSIGNABLE_BY.get(role, set())} - {"student", "owner", "ops", "support", "finance", "content", "sales"})
    return render_template("admin/people.html", school=school, classes=classes, archived=archived, staff=staff, students=students, kits=kits,
                           assignable=assignable)


@bp.route("/classes/<cid>", methods=["POST"])
def edit_class(cid):
    """Rename a class, move it to another kit (teams keep their tray letter), archive or restore it."""
    school, _ = pick_school()
    need("classes.manage", school_id=school["id"])
    d = db()
    cls = d.one("SELECT * FROM classes WHERE id = ? AND school_id = ?", cid, school["id"])
    if not cls:
        abort(404)
    f = request.form
    act = f.get("do")
    back = redirect(url_for("admin.people", school=school["id"]))
    if act == "archive":
        d.update("classes", cid, archived_at=now())
        log(d, "class.archive", cls["name"], school_id=school["id"])
        ok(f"{cls['name']} ({cls['code']}) is archived. Nothing was deleted: restore it at the bottom of this page.")
        return back
    if act == "restore":
        d.update("classes", cid, archived_at=None)
        log(d, "class.restore", cls["name"], school_id=school["id"])
        ok(f"{cls['name']} ({cls['code']}) is back.")
        return back
    name = (f.get("name") or "").strip()[:120] or cls["name"]
    kit_id = f.get("kit_id") or None
    if kit_id and not d.val("SELECT id FROM kits WHERE id = ? AND school_id = ?", kit_id, school["id"]):
        abort(400)
    cols = {"name": name}
    if kit_id != cls["kit_id"]:
        cols["kit_id"] = kit_id
        cols["sim_enabled"] = 0 if kit_id else 1
        new_trays = d.q("SELECT * FROM trays WHERE kit_id = ? ORDER BY letter", kit_id) if kit_id else []
        by_letter = {t["letter"]: t for t in new_trays}
        for i, team in enumerate(d.q("SELECT * FROM teams WHERE class_id = ? ORDER BY name", cid)):
            old = d.one("SELECT letter FROM trays WHERE id = ?", team["tray_id"]) if team["tray_id"] else None
            tray = by_letter.get(old["letter"]) if old else None
            if not tray and new_trays:
                tray = new_trays[i % len(new_trays)]
            d.update("teams", team["id"], tray_id=tray["id"] if tray else None)
    d.update("classes", cid, **cols)
    msg = f"{name} saved." + (" Teams kept their tray letters on the new kit." if "kit_id" in cols and kit_id else "")
    want = f.get("teams")
    if want and want.isdigit():
        want = max(1, min(20, int(want)))
        teams = sorted(d.q("SELECT * FROM teams WHERE class_id = ?", cid), key=lambda t: (len(t["slug"]), t["slug"]))
        if want > len(teams):
            trays = d.q("SELECT * FROM trays WHERE kit_id = ? ORDER BY letter", kit_id) if kit_id else []
            prefix = cls["code"].lower()
            i = 0
            for n in range(len(teams), want):
                i += 1
                k = n + 1
                while d.val("SELECT id FROM teams WHERE slug = ?", f"{prefix}-team-{k}"):
                    k += 1
                d.insert("teams", id=new_id("tm"), class_id=cid, name=f"Team {k}", slug=f"{prefix}-team-{k}",
                         tray_id=trays[n % len(trays)]["id"] if trays else None)
            msg += f" Added {i} team{'s' if i != 1 else ''}."
        elif want < len(teams):
            # Only unused teams go (no students, no Trainer, no readings, requests, notes or rules), last first.
            # Its empty feeds and dashboards go with it. The first `want` teams are never touched.
            removed, kept = 0, []
            for t in reversed(teams[want:]):
                used = [why for why, sql in (
                    ("students", "SELECT COUNT(*) FROM memberships WHERE team_id = ?"),
                    ("a Trainer", "SELECT COUNT(*) FROM devices WHERE team_id = ?"),
                    ("readings", "SELECT COUNT(*) FROM datapoints dp JOIN feeds f ON f.id = dp.feed_id WHERE f.team_id = ?"),
                    ("pump requests", "SELECT COUNT(*) FROM pump_requests WHERE team_id = ?"),
                    ("observations", "SELECT COUNT(*) FROM observations WHERE team_id = ?"),
                    ("rules", "SELECT COUNT(*) FROM actions WHERE team_id = ?"),
                    ("journals", "SELECT COUNT(*) FROM journals WHERE team_id = ?")) if d.val(sql, t["id"])]
                if used:
                    kept.append(f"{t['name']} ({', '.join(used)})")
                    continue
                d.run("DELETE FROM feeds WHERE team_id = ?", t["id"])
                d.run("DELETE FROM dashboards WHERE team_id = ?", t["id"])
                d.run("DELETE FROM teams WHERE id = ?", t["id"])
                removed += 1
            if removed:
                msg += f" Removed {removed} unused team{'s' if removed != 1 else ''}."
            if kept:
                msg += f" Kept {'; '.join(reversed(kept))}. Move or clear those first if you want them gone."
    log(d, "class.edit", jdump({"name": name, "kit_id": kit_id, "teams": f.get("teams")}), school_id=school["id"])
    ok(msg)
    return back


@bp.route("/classes", methods=["POST"])
def add_class():
    school, _ = pick_school()
    need("classes.manage", school_id=school["id"])
    f = request.form
    if not f.get("name"):
        err("Give the class a name, e.g. Period 3 Ag Science.")
        return redirect(url_for("admin.people", school=school["id"]))
    d = db()
    cid = new_id("cls")
    code = class_code()
    d.insert("classes", id=cid, school_id=school["id"], name=f["name"][:120], code=code, kit_id=f.get("kit_id") or None,
             sim_enabled=0 if f.get("kit_id") else 1, sim_started_at=now(), sim_speed=60, pump_requests_allowed=1, created_at=now())
    teams = max(1, min(10, int(f.get("teams") or 5)))
    trays = d.q("SELECT * FROM trays WHERE kit_id = ? ORDER BY letter", f.get("kit_id")) if f.get("kit_id") else []
    prefix = code.lower()
    for i in range(teams):
        d.insert("teams", id=new_id("tm"), class_id=cid, name=f"Team {i + 1}", slug=f"{prefix}-team-{i + 1}",
                 tray_id=trays[i % len(trays)]["id"] if trays else None)
    if f.get("teacher_email"):
        u = d.one("SELECT * FROM users WHERE email = ?", f["teacher_email"].lower().strip())
        if u:
            auth.add_membership(d, u["id"], "teacher", class_id=cid)
    log(d, "class.create", f["name"], school_id=school["id"])
    ok(f"Class created. Class code: {code}")
    return redirect(url_for("admin.people", school=school["id"]))


@bp.route("/staff", methods=["POST"])
def add_staff():
    """Invite an adult: creates the account with a temporary password shown once."""
    school, _ = pick_school()
    need("people.manage", school_id=school["id"])
    f = request.form
    role = f.get("role")
    if role not in ROLES or not auth.allowed("roles.assign", school_id=school["id"]) and not auth.allowed("roles.assign.class", class_id=f.get("class_id")):
        abort(403)
    if not any(role in ASSIGNABLE_BY.get(m["role"], set()) for m in g.memberships):
        abort(403)
    d = db()
    email = (f.get("email") or "").lower().strip()
    if "@" not in email or not f.get("name"):
        err("Enter a name and an email.")
        return redirect(url_for("admin.people", school=school["id"]))
    class_roles = ("teacher", "co_teacher", "substitute", "observer")
    child = None
    # check everything before creating the account, so a mistake never leaves an empty account behind
    if role in class_roles and (not f.get("class_id") or d.val("SELECT school_id FROM classes WHERE id = ?", f["class_id"]) != school["id"]):
        err("Choose the class for this role.")
        return redirect(url_for("admin.people", school=school["id"]))
    if role == "parent":
        child = d.one("SELECT m.user_id FROM memberships m JOIN classes c ON c.id = m.class_id WHERE m.user_id = ? AND m.role = 'student' AND c.school_id = ?",
                      f.get("child_id"), school["id"])
        if not child:
            err("Choose which student this parent or guardian belongs to.")
            return redirect(url_for("admin.people", school=school["id"]))
    u = d.one("SELECT * FROM users WHERE email = ?", email)
    temp = None
    if not u:
        temp = secrets.token_urlsafe(9)
        uid = auth.create_user(d, f["name"][:120], email, temp, must_change=True)
    else:
        uid = u["id"]
    expires = ahead(days=int(f.get("days") or 7)) if role in ("substitute", "observer") else None
    if role in class_roles:
        auth.add_membership(d, uid, role, class_id=f["class_id"], expires_at=expires)
    elif role in ("client_admin", "billing", "privacy"):
        auth.add_membership(d, uid, role, org_id=school["org_id"])
    elif role == "parent":
        auth.add_membership(d, uid, role, school_id=school["id"], child_user_id=child["user_id"])
    else:
        auth.add_membership(d, uid, role, school_id=school["id"])
    log(d, "role.grant", f"{email} -> {role}", school_id=school["id"])
    ok(f"{f['name']} added as {ROLES[role]}." + (f" Temporary password (shown once): {temp}" if temp else ""))
    return redirect(url_for("admin.people", school=school["id"]))


@bp.route("/membership/<mid>/remove", methods=["POST"])
def remove_membership(mid):
    d = db()
    m = d.one("SELECT * FROM memberships WHERE id = ?", mid)
    if not m:
        abort(404)
    school, _ = pick_school()
    m_school = m["school_id"] or (d.val("SELECT school_id FROM classes WHERE id = ?", m["class_id"]) if m["class_id"] else None)
    if m_school != school["id"]:
        abort(403)
    need("people.manage", school_id=school["id"])
    if m["user_id"] == g.user["id"]:
        err("You can't remove your own role.")
        return redirect(url_for("admin.people", school=school["id"]))
    d.run("DELETE FROM memberships WHERE id = ?", mid)
    log(d, "role.revoke", f"{m['role']} for {m['user_id']}", school_id=school["id"])
    ok("Role removed.")
    return redirect(url_for("admin.people", school=school["id"]))


@bp.route("/user/<uid>/reset-password", methods=["POST"])
def reset_password(uid):
    """A school admin resets a teacher's or staff member's password: a temporary one, shown once, that they must change.
    Only for adults who belong to this school and to no other school or to AgriSense staff."""
    d = db()
    school, _ = pick_school()
    need("people.manage", school_id=school["id"])
    u = d.one("SELECT * FROM users WHERE id = ? AND email IS NOT NULL AND is_active = 1", uid)
    if not u or u["id"] == g.user["id"]:
        abort(404)
    schools = {r["sid"] for r in d.q("""SELECT COALESCE(m.school_id, c.school_id) AS sid FROM memberships m LEFT JOIN classes c ON c.id = m.class_id
                                        WHERE m.user_id = ?""", uid)}
    if schools != {school["id"]} or auth.is_platform_staff(d, uid):
        abort(403)
    temp = auth.temp_password(d, uid)
    log(d, "password.reset_by_admin", u["email"], school_id=school["id"])
    ok(f"Temporary password for {u['name']} (shown once, give it to them in person): {temp}  They must choose their own when they sign in.")
    return redirect(url_for("admin.people", school=school["id"]))


@bp.route("/user/<uid>/delete", methods=["POST"])
def delete_user(uid):
    """Delete an adult's account: remove every role, sign-in and email (the email can be used again).

    Allowed only when all of that person's roles are in this school and are roles the admin may hand out,
    so a school admin can't delete district admins, other schools' staff or AgriSense staff.
    Their name in past records (approvals, grades, activity log) becomes "Deleted user"."""
    school, _ = pick_school()
    need("people.manage", school_id=school["id"])
    d = db()
    back = redirect(url_for("admin.people", school=school["id"]))
    u = d.one("SELECT * FROM users WHERE id = ?", uid)
    if not u or not u["email"]:
        abort(404)
    if uid == g.user["id"]:
        err("You can't delete your own account.")
        return back
    mine = {r for m in g.memberships for r in ASSIGNABLE_BY.get(m["role"], set())}
    theirs = d.q("SELECT * FROM memberships WHERE user_id = ?", uid)
    if not theirs:
        abort(404)
    for m in theirs:
        m_school = m["school_id"] or (d.val("SELECT school_id FROM classes WHERE id = ?", m["class_id"]) if m["class_id"] else None)
        if m_school != school["id"]:
            err(f"{u['name']} also has a role outside {school['name']}, so only their district admin or AgriSense support can delete the account. You can still remove their roles here.")
            return back
        if m["role"] not in mine:
            err(f"You can't delete a {ROLES.get(m['role'], m['role'])} account.")
            return back
    d.run("DELETE FROM memberships WHERE user_id = ?", uid)
    d.update("users", uid, email=None, name="Deleted user", password_hash=None, picture_hash=None, is_active=0)
    log(d, "user.delete", f"{u['email']} ({', '.join(sorted({m['role'] for m in theirs}))})", school_id=school["id"])
    ok(f"{u['name']}'s account was deleted. The email {u['email']} can be added again.")
    return back


# ---------------- kits and devices ----------------

@bp.route("/devices")
def devices():
    school, _ = pick_school()
    if not (auth.allowed("devices.manage", school_id=school["id"]) or auth.allowed("device.health", school_id=school["id"])):
        abort(403)
    d = db()
    kits = d.q("SELECT * FROM kits WHERE school_id = ? ORDER BY name", school["id"])
    for k in kits:
        k["trays"] = d.q("SELECT * FROM trays WHERE kit_id = ? ORDER BY letter", k["id"])
    devs = d.q("""SELECT dv.*, k.name AS kit_name, t.letter AS tray_letter, tm.name AS team_name, c.name AS class_name
                  FROM devices dv LEFT JOIN kits k ON k.id = dv.kit_id LEFT JOIN trays t ON t.id = dv.tray_id
                  LEFT JOIN teams tm ON tm.id = dv.team_id LEFT JOIN classes c ON c.id = tm.class_id
                  WHERE dv.school_id = ? ORDER BY dv.kind, dv.serial""", school["id"])
    teams = d.q("SELECT tm.id, tm.name, c.name AS class_name FROM teams tm JOIN classes c ON c.id = tm.class_id WHERE c.school_id = ? ORDER BY c.name, tm.name", school["id"])
    from ..services.agronomy import CROPS
    return render_template("admin/devices.html", school=school, kits=kits, devices=devs, teams=teams,
                           components=F.TRAINER_COMPONENTS, crops=CROPS)


@bp.route("/kits", methods=["POST"])
def add_kit():
    school, _ = pick_school()
    need("devices.manage", school_id=school["id"])
    d = db()
    kid = new_id("kit")
    d.insert("kits", id=kid, school_id=school["id"], name=(request.form.get("name") or "Soil bench")[:80], created_at=now())
    for letter, soil, label in SOIL_DEFAULT:
        d.insert("trays", id=new_id("tr"), kit_id=kid, letter=letter, soil=soil, label=label)
    log(d, "kit.create", request.form.get("name", ""), school_id=school["id"])
    ok("Kit added with trays A–E. Now claim its gateway and nodes.")
    return redirect(url_for("admin.devices", school=school["id"]))


@bp.route("/kits/<kit_id>", methods=["POST"])
def update_kit(kit_id):
    school, _ = pick_school()
    need("devices.manage", school_id=school["id"])
    d = db()
    kit = d.one("SELECT * FROM kits WHERE id = ? AND school_id = ?", kit_id, school["id"])
    if not kit:
        abort(404)
    name = (request.form.get("name") or "").strip()[:80]
    if name:
        d.update("kits", kit_id, name=name)
        log(d, "kit.rename", f"{kit['name']} -> {name}", school_id=school["id"])
        ok(f"Kit renamed to {name}.")
    return redirect(url_for("admin.devices", school=school["id"]))


@bp.route("/devices/claim", methods=["POST"])
def claim():
    """Register hardware: serial + claim code from the QR label moves the device from AgriSense inventory to this school."""
    school, _ = pick_school()
    need("devices.manage", school_id=school["id"])
    d = db()
    serial = (request.form.get("serial") or "").upper().strip()
    code = (request.form.get("claim_code") or "").upper().strip()
    dev = d.one("SELECT * FROM devices WHERE serial = ?", serial)
    if not dev or dev["claim_code"] != code:
        err("That serial and claim code don't match. Check the label on the device.")
        return redirect(url_for("admin.devices", school=school["id"]))
    if dev["school_id"] and dev["school_id"] != school["id"]:
        err("That device is registered to another school. Contact AgriSense support to transfer it.")
        return redirect(url_for("admin.devices", school=school["id"]))
    d.update("devices", dev["id"], school_id=school["id"], status="offline", claimed_at=now(),
             kit_id=request.form.get("kit_id") or None, name=request.form.get("name") or serial)
    log(d, "device.claim", serial, school_id=school["id"])
    ok(f"{serial} registered. Power it on; it shows Online after its first report.")
    return redirect(url_for("admin.devices", school=school["id"]))


@bp.route("/devices/<dev_id>", methods=["POST"])
def update_device(dev_id):
    school, _ = pick_school()
    d = db()
    dev = d.one("SELECT * FROM devices WHERE id = ? AND school_id = ?", dev_id, school["id"])
    if not dev:
        abort(404)
    f = request.form
    act = f.get("do")
    if act == "assign":
        if not (auth.allowed("devices.manage", school_id=school["id"]) or auth.allowed("devices.assign_tray", school_id=school["id"])):
            abort(403)
        tray = f.get("tray_id") or None
        if tray and d.one("SELECT id FROM devices WHERE tray_id = ? AND id != ? AND status != 'retired'", tray, dev_id):
            err("Another node already reads that tray. Unassign it first.")
            return redirect(url_for("admin.devices", school=school["id"]))
        kit = d.val("SELECT kit_id FROM trays WHERE id = ?", tray) if tray else (f.get("kit_id") or dev["kit_id"])
        d.update("devices", dev_id, tray_id=tray, kit_id=kit, team_id=f.get("team_id") or None)
        if "name" in f and auth.allowed("devices.manage", school_id=school["id"]):
            d.update("devices", dev_id, name=(f.get("name") or "").strip()[:60] or dev["serial"])
        ok("Saved.")
    elif act == "components":
        need("devices.manage", school_id=school["id"])
        comps = [c for c in f.getlist("components") if c in F.TRAINER_COMPONENTS]
        cfg = jload(dev["config"], {}) or {}
        cfg["components"] = comps
        d.update("devices", dev_id, config=jdump(cfg))
        ok("Trainer components saved.")
    elif act == "restart":
        if not (auth.allowed("devices.manage", school_id=school["id"]) or auth.allowed("device.restart", school_id=school["id"])):
            abort(403)
        d.insert("commands", device_id=dev_id, command="RESTART", created_by=g.user["id"], created_at=now(), expires_at=ahead(minutes=10))
        ok("Restart sent. The device picks it up on its next check-in.")
    elif act == "retire":
        need("devices.manage", school_id=school["id"])
        d.update("devices", dev_id, status="retired", tray_id=None, team_id=None)
        ok("Device retired. Its data stays in your records.")
    log(d, f"device.{act}", dev["serial"], school_id=school["id"])
    return redirect(url_for("admin.devices", school=school["id"]))


@bp.route("/trays/<tray_id>", methods=["POST"])
def update_tray(tray_id):
    school, _ = pick_school()
    need("devices.manage", school_id=school["id"])
    d = db()
    tray = d.one("SELECT t.* FROM trays t JOIN kits k ON k.id = t.kit_id WHERE t.id = ? AND k.school_id = ?", tray_id, school["id"])
    if not tray:
        abort(404)
    soil = request.form.get("soil")
    from ..services.simulate import SOILS
    from ..services.agronomy import CROPS
    if soil in SOILS:
        crop = request.form.get("crop") if request.form.get("crop") in CROPS else tray.get("crop")
        d.update("trays", tray_id, soil=soil, crop=crop, label=(request.form.get("label") or soil.title())[:40])
        ok(f"Tray {tray['letter']} saved.")
    return redirect(url_for("admin.devices", school=school["id"]))


# ---------------- settings, privacy, billing, audit ----------------

@bp.route("/settings", methods=["GET", "POST"])
def settings():
    school, _ = pick_school()
    need("school.settings", school_id=school["id"])
    d = db()
    s = school_settings(d, school["id"])
    if request.method == "POST":
        f = request.form
        try:
            s["pump_max_seconds"] = max(5, min(300, int(f.get("pump_max_seconds") or 300)))
            s["retention_days"] = max(30, min(3650, int(f.get("retention_days") or 365)))
        except ValueError:
            err("Use whole numbers.")
            return redirect(url_for("admin.settings", school=school["id"]))
        s["class_hours_only"] = f.get("class_hours_only") == "1"
        s["class_hours"] = [f.get("hours_from") or "07:00", f.get("hours_to") or "16:30"]
        s["parents_enabled"] = f.get("parents_enabled") == "1"
        from ..services.privacy import NAME_MODES
        if f.get("student_names") in NAME_MODES:
            s["student_names"] = f["student_names"]
        d.update("schools", school["id"], settings=jdump(s), timezone=f.get("timezone") or school["timezone"])
        log(d, "school.settings", jdump(s), school_id=school["id"])
        ok("Settings saved.")
        return redirect(url_for("admin.settings", school=school["id"]))
    s.setdefault("retention_days", 365)
    from ..services.privacy import NAME_MODES, name_mode
    return render_template("admin/settings.html", school=school, s=s, name_modes=NAME_MODES, name_mode=name_mode(s))


@bp.route("/privacy", methods=["GET", "POST"])
def privacy():
    school, _ = pick_school()
    d = db()
    if not (auth.allowed("privacy.manage", school_id=school["id"]) or auth.allowed("privacy.request", school_id=school["id"])):
        abort(403)
    dpa = d.one("SELECT * FROM privacy_agreements WHERE org_id = ?", school["org_id"])
    # names to codes and class deletion: the school's privacy lead, or a school admin who manages its people
    can_minimize = auth.allowed("privacy.manage", school_id=school["id"]) or auth.allowed("people.manage", school_id=school["id"])
    if request.method == "POST":
        if request.form.get("do") == "sign":
            need("privacy.manage", school_id=school["id"])
            if not dpa:
                d.insert("privacy_agreements", id=new_id("dpa"), org_id=school["org_id"], version=P.DPA_VERSION, status="signed",
                         signed_by=g.user["name"], signed_at=now())
            else:
                d.update("privacy_agreements", dpa["id"], status="signed", version=P.DPA_VERSION, signed_by=g.user["name"], signed_at=now())
            log(d, "privacy.sign", "DPA " + P.DPA_VERSION, school_id=school["id"])
            ok("Agreement signed. AgriSense Hub will countersign and email a copy.")
        elif request.form.get("do") == "support":
            need("privacy.manage", school_id=school["id"]) if not auth.allowed("people.manage", school_id=school["id"]) else None
            d.insert("support_access", id=new_id("sa"), school_id=school["id"], ticket=(request.form.get("ticket") or "")[:40],
                     granted_by=g.user["id"], expires_at=ahead(hours=int(request.form.get("hours") or 24)), created_at=now())
            log(d, "support.grant", request.form.get("ticket", ""), school_id=school["id"])
            ok("Support can see your school for the time you chose. You can end it any time.")
        elif request.form.get("do") == "codes":
            if not can_minimize:
                abort(403)
            st = school_settings(d, school["id"])
            st["student_names"] = "code"
            d.update("schools", school["id"], settings=jdump(st))
            n = P.codes_for_school(d, school["id"])
            log(d, "privacy.codes", f"{n} student names replaced with codes", school_id=school["id"])
            ok(f"Minimal-data mode is on. {n} student names were replaced with codes, and new students get codes too.")
        elif request.form.get("do") == "delete_class":
            if not can_minimize:
                abort(403)
            cls = d.one("SELECT * FROM classes WHERE id = ? AND school_id = ?", request.form.get("class_id"), school["id"])
            if not cls:
                abort(404)
            if (request.form.get("confirm") or "").strip().lower() != cls["name"].strip().lower():
                err(f"Type the class name exactly (\"{cls['name']}\") to confirm. Nothing was deleted.")
            else:
                c = P.delete_class_student_data(d, cls["id"])
                log(d, "privacy.delete_class", f"{cls['name']}: {c['students']} students, {c.get('journals', 0)} journals", school_id=school["id"])
                ok(f"Deleted the student data of {cls['name']}: {c['students']} students and their work. Sensor readings were kept.")
        elif request.form.get("do") == "end_support":
            d.run("UPDATE support_access SET expires_at = ? WHERE school_id = ? AND expires_at > ?", now(), school["id"], now())
            ok("Support access ended.")
        return redirect(url_for("admin.privacy", school=school["id"]))
    grants = d.q("SELECT * FROM support_access WHERE school_id = ? ORDER BY created_at DESC LIMIT 10", school["id"])
    classes = d.q("SELECT c.id, c.name, (SELECT COUNT(*) FROM memberships m WHERE m.class_id = c.id AND m.role = 'student') AS students "
                  "FROM classes c WHERE c.school_id = ? ORDER BY c.name", school["id"])
    return render_template("admin/privacy.html", school=school, dpa=dpa, grants=grants, nowts=now(), classes=classes,
                           mode=P.name_mode(school_settings(d, school["id"])), modes=P.NAME_MODES, version=P.DPA_VERSION,
                           can_manage=can_minimize)


@bp.route("/billing", methods=["GET", "POST"])
def billing():
    school, _ = pick_school()
    if not auth.allowed("billing.view", school_id=school["id"]):
        abort(403)
    d = db()
    if request.method == "POST":
        need("billing.manage", school_id=school["id"])
        inv = d.one("SELECT * FROM invoices WHERE id = ? AND org_id = ?", request.form.get("invoice_id"), school["org_id"])
        if inv and request.form.get("do") == "po":
            po = (request.form.get("po_number") or "").strip()[:40]
            if not po:
                err("Enter the purchase order number.")
            else:
                d.update("invoices", inv["id"], po_number=po, status="accepted" if inv["kind"] == "quote" else inv["status"])
                log(d, "billing.po", f"{inv['number']} PO {po}", school_id=school["id"])
                ok("PO recorded. Our finance team will invoice against it.")
        return redirect(url_for("admin.billing", school=school["id"]))
    sub = d.one("SELECT s.*, p.name AS plan, p.price_cents FROM subscriptions s JOIN plans p ON p.id = s.plan_id WHERE s.org_id = ? ORDER BY s.created_at DESC", school["org_id"])
    invoices = d.q("SELECT * FROM invoices WHERE org_id = ? ORDER BY created_at DESC", school["org_id"])
    plans = d.q("SELECT * FROM plans ORDER BY COALESCE(price_cents, 99999999)")
    return render_template("admin/billing.html", school=school, sub=sub, invoices=invoices, plans=plans)


@bp.route("/audit")
def audit():
    school, _ = pick_school()
    if not (auth.allowed("audit.view", school_id=school["id"]) or auth.allowed("audit.devices", school_id=school["id"])):
        abort(403)
    rows = db().q("SELECT a.*, u.name AS who FROM audit_log a LEFT JOIN users u ON u.id = a.user_id WHERE a.school_id = ? ORDER BY a.id DESC LIMIT 300", school["id"])
    if not auth.allowed("audit.view", school_id=school["id"]):
        rows = [r for r in rows if r["action"].startswith("device.")]
    return render_template("admin/audit.html", school=school, rows=rows)


@bp.route("/students", methods=["POST"])
def add_students():
    """Paste a list of names (one per line); each gets a random two-picture password, printed on cards."""
    d = db()
    cls = d.one("SELECT * FROM classes WHERE id = ?", request.form.get("class_id"))
    if not cls:
        abort(404)
    if not (auth.allowed("people.manage", class_id=cls["id"])):
        abort(403)
    names = [n.strip()[:60] for n in (request.form.get("names") or "").splitlines() if n.strip()][:60]
    teams = d.q("SELECT * FROM teams WHERE class_id = ? ORDER BY name", cls["id"])
    cards = []
    count = d.val("SELECT COUNT(*) AS n FROM memberships WHERE class_id = ? AND role = 'student'", cls["id"])
    mode = P.name_mode(school_settings(d, cls["school_id"]))
    for i, nm in enumerate(names):
        short = P.display_name(nm, mode, count + i + 1)       # first name + last initial, or a code: never the full name
        uid = auth.create_user(d, short)
        pics = secrets.SystemRandom().sample(auth.PICTURES, 2)
        d.update("users", uid, picture_hash=auth.picture_hash(pics, uid))
        team = teams[(count + i) % len(teams)] if teams else None
        auth.add_membership(d, uid, "student", class_id=cls["id"], team_id=team["id"] if team else None)
        cards.append({"name": short, "pics": pics, "team": team["name"] if team else ""})
    log(d, "students.add", f"{len(cards)} to {cls['name']}", school_id=cls["school_id"])
    return render_template("admin/cards.html", cls=cls, cards=cards)
