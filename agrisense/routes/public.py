"""Public site and sign-in: landing, plans, quote request, pilot sign-up, staff sign-in, student picture sign-in, school sign-up."""
import os
import time

from flask import Blueprint, abort, g, redirect, render_template, request, send_from_directory, session, url_for

from .. import auth
from ..db import jdump, new_id, now
from ..rbac import PLATFORM_ROLES, home_for
from ..services import kits as K
from ..services.catalog import ELECTRICAL_UNIT
from ..services import privacy as PRIV
from ..services.training import is_teacherish
from .util import db, err, ok

bp = Blueprint("public", __name__)


@bp.route("/")
def landing():
    plans = db().q("SELECT * FROM plans ORDER BY COALESCE(price_cents, 99999999)")
    lessons = db().q("SELECT * FROM lessons ORDER BY seq, code")
    by_code = {x["code"]: x for x in lessons}
    by_unit = {}
    for x in lessons:
        by_unit.setdefault(x["code"].split(".")[0], []).append(x)
    return render_template("public/landing.html", plans=plans, by_unit=by_unit,
                           electrical=[by_code[c] for c, _ in ELECTRICAL_UNIT if c in by_code],
                           periods=sum(n for _, n in ELECTRICAL_UNIT))


@bp.route("/kits")
def kits():
    """Kits and pricing: the options, what the school provides, how to buy (quote -> PO -> invoice), FAQ."""
    return render_template("public/kits.html", K=K, video="Video3_Power_Up_Safety_Checks")


@bp.route("/home")
@auth.login_required
def home():
    return redirect(url_for(home_for(g.memberships)))


@bp.route("/quote", methods=["GET", "POST"])
def quote():
    if request.method == "POST":
        f = request.form
        if not f.get("email") or "@" not in f.get("email", ""):
            err("Enter an email so we can send the quote.")
            return render_template("public/quote.html", form=f, quote_choices=K.QUOTE_CHOICES)
        try:
            kits = max(1, int(f.get("kits") or 1))
        except ValueError:
            kits = 1
        db().insert("leads", id=new_id("ld"), name=f.get("name", "")[:120], email=f["email"][:200].lower(),
                    school=f.get("school", "")[:200], state=f.get("state", "")[:40], plan=f.get("plan") if f.get("plan") in K.QUOTE_CODES else "starter",
                    kits=kits, created_at=now())
        return render_template("public/quote.html", sent=True, form={}, quote_choices=K.QUOTE_CHOICES)
    return render_template("public/quote.html", form={"plan": request.args.get("plan", "starter")}, quote_choices=K.QUOTE_CHOICES)


PILOT_ROLES = ["Agriculture teacher", "Science teacher", "Computer science teacher", "CTE director", "School or district leader", "Other"]
PILOT_INTEREST = ["Starter", "Starter + Field add-on", "Virtual only", "Not sure yet"]
PILOT_TERMS = ["Fall 2027", "Spring 2028", "Later"]
PILOT_SITES = ["Greenhouse", "School garden or FFA plot", "Classroom only"]


@bp.route("/pilot", methods=["GET", "POST"])
def pilot():
    """Teacher sign-up for the fall 2027 pilot. Saves contact details only; staff see them in the console."""
    if request.method == "POST":
        f = request.form
        if f.get("website"):                     # hidden field: only bots fill it in
            return render_template("public/pilot.html", sent=True, form={}, **_pilot_lists())
        ip = "pilot:" + (request.remote_addr or "?")
        if auth.throttle(ip, limit=5, window=3600):
            err("Too many sign-ups from this network. Try again in an hour, or email us.")
            return render_template("public/pilot.html", form=f, **_pilot_lists()), 429
        email = (f.get("email") or "").strip().lower()
        if not f.get("name", "").strip() or not f.get("school", "").strip() or "@" not in email or "." not in email.split("@")[-1]:
            err("Please fill in your name, your school and a working email.")
            return render_template("public/pilot.html", form=f, **_pilot_lists()), 400
        try:
            students = max(0, min(5000, int(f.get("students") or 0))) or None
        except ValueError:
            students = None
        pick = lambda key, allowed: f.get(key) if f.get(key) in allowed else None
        db().insert("pilot_signups", id=new_id("pl"), name=f["name"].strip()[:120], email=email[:200],
                    phone=(f.get("phone") or "").strip()[:40], school=f["school"].strip()[:200],
                    district=(f.get("district") or "").strip()[:200], county=(f.get("county") or "").strip()[:80],
                    role=pick("role", PILOT_ROLES), students=students, interest=pick("interest", PILOT_INTEREST),
                    start_term=pick("start_term", PILOT_TERMS), site=pick("site", PILOT_SITES),
                    notes=(f.get("notes") or "").strip()[:1000], created_at=now())
        auth.failed_attempt(ip)                  # counts sign-ups per network for the limit above
        return render_template("public/pilot.html", sent=True, form={}, **_pilot_lists())
    return render_template("public/pilot.html", form={}, **_pilot_lists())


def _pilot_lists():
    return {"roles": PILOT_ROLES, "interests": PILOT_INTEREST, "terms": PILOT_TERMS, "sites": PILOT_SITES}


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if auth.throttle(request.remote_addr or "?", limit=20):
            err("Too many tries. Wait 5 minutes and try again.")
            return render_template("public/login.html"), 429
        u, why = auth.check_staff_login(request.form.get("email"), request.form.get("password"))
        if not u:
            auth.failed_attempt(request.remote_addr or "?")
            known = db().one("SELECT id FROM users WHERE email = ?", (request.form.get("email") or "").lower().strip())
            if known and auth.is_platform_staff(db(), known["id"]):
                _staff_log("signin.failed", "locked" if why == "locked" else "wrong password", known["id"])
            err("Too many wrong tries for this account. Wait 15 minutes, or ask your school admin." if why == "locked"
                else "That email and password don't match.")
            return render_template("public/login.html", email=request.form.get("email", "")), 401
        nxt = request.args.get("next")
        nxt = nxt if (nxt and nxt.startswith("/") and not nxt.startswith("//")) else None
        if auth.is_platform_staff(db(), u["id"]):
            # AgriSense staff: password is step one; the authenticator-app code is step two.
            session.clear()
            session["mfa_uid"] = u["id"]
            session["mfa_until"] = time.time() + auth.PENDING_MINUTES * 60
            session["mfa_next"] = nxt
            return redirect(url_for("public.two_step_setup" if not u.get("totp_secret") else "public.two_step"))
        auth.login_user(u)
        return redirect(nxt or url_for("public.home"))
    return render_template("public/login.html")


def _staff_log(action, detail, user_id):
    from ..rbac import platform_org_id
    from ..services.audit import log
    ua = (request.headers.get("User-Agent") or "")[:80]
    log(db(), action, f"{detail} · {request.remote_addr or '?'} · {ua}", org_id=platform_org_id(db()), user_id=user_id)
    db().commit()


def _pending_staff():
    """The staff member who passed step one in the last few minutes, or None."""
    uid, until = session.get("mfa_uid"), session.get("mfa_until") or 0
    if not uid or time.time() > until:
        return None
    return db().one("SELECT * FROM users WHERE id = ? AND is_active = 1", uid)


def _finish_staff_login(u, how):
    nxt = session.get("mfa_next")
    auth.login_user(u)
    session["mfa"] = True
    _staff_log("signin.ok", f"two-step ({how})", u["id"])
    return redirect(nxt or url_for("staff.console"))


@bp.route("/login/two-step", methods=["GET", "POST"])
def two_step():
    """Step two for AgriSense staff: the 6-digit code from the authenticator app, or a one-time recovery code."""
    u = _pending_staff()
    if not u:
        err("Sign in again: the two-step window has closed.")
        return redirect(url_for("public.login"))
    if not u.get("totp_secret"):
        return redirect(url_for("public.two_step_setup"))
    if request.method == "POST":
        if auth.is_locked(u):
            err("Too many wrong tries for this account. Wait 15 minutes.")
            return render_template("public/two_step.html"), 423
        code = request.form.get("code", "")
        step = auth.totp_check(u["totp_secret"], code, u.get("totp_last_step"))
        if step is not None:
            db().update("users", u["id"], totp_last_step=step)
            return _finish_staff_login(u, "app")
        left = auth.use_recovery_code(db(), u, code) if "-" in code else None
        if left is not None:
            _staff_log("signin.recovery_code", f"{left} recovery codes left", u["id"])
            from ..services import mailer
            mailer.alert_owners(db(), f"Recovery code used: {u['email']}",
                                f"{u['name']} ({u['email']}) signed in with a recovery code instead of the authenticator app. "
                                f"{left} codes left. If they didn't lose their phone, check the staff audit log.")
            if left <= 2:
                err(f"You have {left} recovery codes left. Make new ones on the Two-step sign-in page.")
            return _finish_staff_login(u, "recovery code")
        auth._failed(db(), u, "staff")
        _staff_log("signin.failed", "wrong two-step code", u["id"])
        err("That code didn't work. Check the time on your phone, then try the newest code.")
        return render_template("public/two_step.html"), 401
    return render_template("public/two_step.html")


@bp.route("/login/two-step/setup", methods=["GET", "POST"])
def two_step_setup():
    """First sign-in for a staff member without an authenticator app yet: scan the QR, type a code, save recovery codes."""
    u = _pending_staff()
    if not u:
        err("Sign in again: the two-step window has closed.")
        return redirect(url_for("public.login"))
    if u.get("totp_secret"):
        return redirect(url_for("public.two_step"))
    secret = session.get("mfa_secret") or auth.new_totp_secret()
    session["mfa_secret"] = secret
    if request.method == "POST":
        step = auth.totp_check(secret, request.form.get("code", ""))
        if step is None:
            err("That code didn't match. Make sure you scanned this page's QR code, then type the newest 6 digits.")
        else:
            codes, hashes = auth.new_recovery_codes()
            db().update("users", u["id"], totp_secret=secret, totp_recovery=hashes, totp_last_step=step)
            session.pop("mfa_secret", None)
            _staff_log("security.two_step_on", "authenticator app added", u["id"])
            resp = _finish_staff_login(u, "first setup")
            return render_template("public/two_step_codes.html", codes=codes, next=resp.location)
    uri = auth.totp_uri(secret, u["email"])
    spaced = " ".join(secret[i:i + 4] for i in range(0, len(secret), 4))
    return render_template("public/two_step_setup.html", qr=auth.qr_svg(uri), secret=spaced)


@bp.route("/suspended")
def suspended():
    o = g.suspended if g.user else None
    return render_template("public/suspended.html", o=o)


@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    """Adults: email a one-use link (valid 1 hour) to choose a new password. Same answer whether or not the email exists."""
    if request.method == "POST":
        if auth.throttle(request.remote_addr or "?", limit=10):
            err("Too many tries. Wait 5 minutes and try again.")
            return render_template("public/forgot.html"), 429
        auth.failed_attempt(request.remote_addr or "?")          # counts toward the same per-address limit
        email = (request.form.get("email") or "").lower().strip()
        u = db().one("SELECT * FROM users WHERE email = ? AND is_active = 1", email) if "@" in email else None
        if u and u["password_hash"]:
            from ..services import mailer
            from ..services.audit import log
            token = auth.start_reset(db(), u)
            link = f"{mailer.SITE_URL}{url_for('public.reset', token=token)}"
            mailer.send(db(), u["email"], "Reset your AgriSense Lab password",
                        f"Hi {u['name']},\n\nSomeone (hopefully you) asked to reset the password for {u['email']}.\n\n"
                        f"Choose a new password here (the link works once, for {auth.RESET_MINUTES} minutes):\n{link}\n\n"
                        "If you didn't ask, ignore this email: your password stays the same.", kind="reset")
            log(db(), "signin.reset_requested", u["email"], user_id=u["id"])
            if auth.is_platform_staff(db(), u["id"]):
                _staff_log("signin.reset_requested", "forgot-password email sent", u["id"])
        return render_template("public/forgot.html", sent=True)
    return render_template("public/forgot.html")


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    u = auth.reset_from_token(db(), token)
    if not u:
        err("That reset link has expired or was already used. Ask for a new one.")
        return redirect(url_for("public.forgot"))
    if request.method == "POST":
        new, again = request.form.get("new", ""), request.form.get("again", "")
        if len(new) < 10:
            err("Use at least 10 characters.")
        elif new != again:
            err("The two passwords don't match.")
        else:
            from ..services.audit import log
            db().update("users", u["id"], password_hash=auth.hash_password(new), must_change_password=0, failed_logins=0, locked_until=None)
            db().run("UPDATE password_resets SET used_at = ? WHERE id = ?", now(), u["reset_id"])
            log(db(), "signin.reset_done", u["email"], user_id=u["id"])
            if auth.is_platform_staff(db(), u["id"]):
                _staff_log("signin.reset_done", "password changed by email link (two-step still needed)", u["id"])
                from ..services import mailer
                mailer.alert_owners(db(), f"Staff password reset: {u['email']}",
                                    f"{u['name']} ({u['email']}) reset their password with the forgot-password link. "
                                    "Two-step sign-in is still required. If this wasn't expected, check the staff audit log.")
            ok("Password changed. Sign in with your new password.")
            return redirect(url_for("public.login"))
    return render_template("public/reset.html", who=u)


@bp.route("/login/class", methods=["GET", "POST"])
def student_code():
    """Step 1: type the class code. Step 2: tap your name. Step 3: tap your two pictures."""
    code = (request.values.get("code") or "").upper().strip()
    cls = db().one("SELECT * FROM classes WHERE code = ?", code) if code else None
    if code and not cls:
        err("We couldn't find that class code. Check the board in your classroom.")
    if not cls:
        return render_template("public/student_code.html", code=code)
    students = db().q("SELECT u.id, u.name, t.name AS team FROM memberships m JOIN users u ON u.id = m.user_id "
                      "LEFT JOIN teams t ON t.id = m.team_id WHERE m.class_id = ? AND m.role = 'student' AND u.is_active = 1 "
                      "ORDER BY u.name", cls["id"])
    uid = request.values.get("uid")
    if uid and request.method == "POST" and request.form.get("pics"):
        if auth.throttle(request.remote_addr or "?", limit=60):       # a whole class shares one school address
            err("Too many tries. Ask your teacher.")
            return render_template("public/student_code.html", code=code), 429
        pics = request.form.get("pics").split(",")
        u, why = auth.check_student_login(code, uid, pics)
        if why == "locked":
            err("Too many wrong pictures. Ask your teacher to unlock you.")
            return render_template("public/student_code.html", code=code), 423
        if u:
            auth.login_user(u)
            return redirect(url_for("student.home"))
        auth.failed_attempt(request.remote_addr or "?")
        err("Those aren't your pictures. Try again, or ask your teacher to reset them.")
    me = next((s for s in students if s["id"] == uid), None)
    return render_template("public/student_code.html", code=code, cls=cls, students=students, me=me, pictures=auth.PICTURES)


@bp.route("/logout", methods=["POST"])
def logout():
    if g.user and session.get("mfa"):
        _staff_log("signout", "signed out", g.user["id"])
    session.clear()
    return redirect(url_for("public.landing"))


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    """A teacher or admin starts a school on the Pilot plan. They become the school admin and a teacher."""
    if request.method == "POST":
        f = request.form
        need = ["name", "email", "password", "school", "state"]
        if any(not f.get(k) for k in need):
            err("Fill in every field.")
            return render_template("public/signup.html", form=f)
        if len(f["password"]) < 10:
            err("Use a password of at least 10 characters.")
            return render_template("public/signup.html", form=f)
        d = db()
        if d.val("SELECT id FROM users WHERE email = ?", f["email"].lower().strip()):
            err("That email already has an account. Sign in instead.")
            return render_template("public/signup.html", form=f)
        org = new_id("org")
        d.insert("orgs", id=org, name=f["school"][:200], kind="client", client_type=f.get("client_type") or "school",
                 state=f["state"][:40], created_at=now(), approved=0)
        sch = new_id("sch")
        d.insert("schools", id=sch, org_id=org, name=f["school"][:200], city=f.get("city", "")[:80], state=f["state"][:40],
                 timezone=f.get("timezone") or "America/Chicago", settings=jdump({}), created_at=now())
        uid = auth.create_user(d, f["name"][:120], f["email"], f["password"])
        auth.add_membership(d, uid, "client_admin", org_id=org)
        auth.add_membership(d, uid, "school_admin", school_id=sch)
        plan = d.val("SELECT id FROM plans WHERE code = 'pilot'")
        if plan:
            d.insert("subscriptions", id=new_id("sub"), org_id=org, plan_id=plan, licences=1, status="pending", created_at=now())
        d.insert("privacy_agreements", id=new_id("dpa"), org_id=org, version=PRIV.DPA_VERSION, status="not_started")
        u = d.one("SELECT * FROM users WHERE id = ?", uid)
        auth.login_user(u)
        return redirect(url_for("public.pending"))
    return render_template("public/signup.html", form={})


@bp.route("/pending")
@auth.login_required
def pending():
    """Shown after sign-up until AgriSense staff approve the school (Staff console > Schools waiting for approval)."""
    if not g.pending:
        return redirect(url_for("public.home"))
    return render_template("public/pending.html")


DOWNLOADS = os.path.join(os.path.dirname(os.path.dirname(__file__)), "private_downloads")


@bp.route("/downloads/<name>")
@auth.login_required
def download(name):
    """Teacher files (lab sheets, course PDF, the student Arduino library). Only signed-in teachers and admins of an
    approved school, and AgriSense staff, can download them; they are not in /static, so a shared link does not work."""
    staff = any(m["role"] in PLATFORM_ROLES for m in g.memberships)
    student_file = name == "AgriSenseStudent.zip" and g.user is not None     # students download the coding library too
    if not (staff or is_teacherish(g.memberships) or student_file):
        abort(403)
    if name not in os.listdir(DOWNLOADS):
        abort(404)
    return send_from_directory(DOWNLOADS, name, as_attachment=True)


@bp.route("/privacy")
def privacy():
    return render_template("public/privacy.html", schedule=PRIV.DATA_SCHEDULE, retention=PRIV.RETENTION, version=PRIV.DPA_VERSION)


@bp.route("/standards")
def standards():
    """Public standards alignment: NGSS, CSTA and AFNR for every lesson, for purchasing and curriculum reviews."""
    from ..services import standards as S
    lessons = db().q("SELECT code, title, duration FROM lessons ORDER BY seq, code")
    return render_template("public/standards.html", S=S, lessons=lessons, cov=S.coverage())


@bp.route("/privacy/agreement")
def agreement():
    """The key terms of the Student Data Privacy Agreement, for districts to read before signing."""
    return render_template("public/agreement.html", schedule=PRIV.DATA_SCHEDULE, retention=PRIV.RETENTION, version=PRIV.DPA_VERSION)


@bp.route("/account", methods=["GET", "POST"])
@auth.login_required
def account():
    """Change password. Adults given a temporary password are sent here until they pick their own."""
    from werkzeug.security import check_password_hash
    u = g.user
    if not u["email"]:
        return render_template("public/account.html", student=True)
    if request.method == "POST":
        f = request.form
        if not check_password_hash(u["password_hash"] or "", f.get("current", "")):
            err("Your current password isn't right.")
        elif len(f.get("new", "")) < 10:
            err("Use at least 10 characters for the new password.")
        elif f.get("new") != f.get("again"):
            err("The two new passwords don't match.")
        elif f.get("new") == f.get("current"):
            err("Pick a password different from the temporary one.")
        else:
            db().update("users", u["id"], password_hash=auth.hash_password(f["new"]), must_change_password=0)
            ok("Password changed.")
            return redirect(url_for("public.home"))
    return render_template("public/account.html", forced=bool(u["must_change_password"]))
