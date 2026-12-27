"""Sign-in: staff/adults by email + password, students by class code + picture password.

Sessions are signed cookies. Every POST form carries a CSRF token; JSON calls from the
pages send it in the X-CSRF header.
"""
import functools
import hashlib
import hmac
import secrets
import time

from flask import abort, current_app, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import ahead, get_db, new_id, now
from .rbac import can, load_memberships

# 16 pictures = 120 possible pairs (was 8 = 28). The first 8 keep their names, so cards already printed still work.
PICTURES = ["Corn", "Bee", "Tractor", "Rain", "Sun", "Seed", "Cow", "Leaf",
            "Apple", "Fish", "Tree", "Moon", "Star", "Carrot", "Pig", "Hen"]

# Per-account lockout, kept in the database so it works across workers and restarts:
# (wrong tries before locking, minutes locked). A teacher can unlock a student straight away.
LOCKOUT = {"student": (5, 15), "staff": (10, 15)}

_attempts = {}   # ip -> [timestamps]; simple brute-force guard (per process)


def hash_password(pw):
    return generate_password_hash(pw)


def picture_hash(pics, user_id):
    pair = "|".join(sorted(pics))
    return hmac.new(current_app.config["SECRET_KEY"].encode(), f"{user_id}:{pair}".encode(), hashlib.sha256).hexdigest()


def hash_key(key):
    return hashlib.sha256(key.encode()).hexdigest()


def new_key(prefix):
    return f"{prefix}_{secrets.token_urlsafe(18)}"


def throttle(ip, limit=10, window=300):
    """True when this address has failed to sign in more than `limit` times in `window` seconds."""
    t = time.time()
    hits = [x for x in _attempts.get(ip, []) if t - x < window]
    _attempts[ip] = hits
    return len(hits) >= limit


def failed_attempt(ip):
    _attempts.setdefault(ip, []).append(time.time())


def login_user(user):
    db = get_db()
    session.clear()
    session["uid"] = user["id"]
    session["csrf"] = secrets.token_urlsafe(24)
    session.permanent = True
    db.run("UPDATE users SET last_login = ? WHERE id = ?", now(), user["id"])
    from .services.accounts import bump
    bump(db, user["id"], "signins")


def load_user():
    g.user = None
    g.memberships = []
    g.pending = False
    g.suspended = None
    uid = session.get("uid")
    if not uid:
        return
    db = get_db()
    u = db.one("SELECT * FROM users WHERE id = ? AND is_active = 1", uid)
    if not u:
        session.clear()
        return
    g.user = u
    g.memberships = load_memberships(db, uid)
    g.pending = waiting_for_approval(db, g.memberships)
    g.suspended = suspended_org(db, g.memberships)


def waiting_for_approval(db, memberships):
    """True when this person's school signed up on the website and AgriSense staff have not approved it yet.
    Until then they can see the public pages and their account, but no lessons, data, AI Lab or downloads."""
    from .rbac import resolve_scope
    orgs = set()
    for m in memberships:
        orgs.add(resolve_scope(db, team_id=m.get("team_id"), class_id=m.get("class_id"),
                               school_id=m.get("school_id"), org_id=m.get("org_id"))[3])
    orgs.discard(None)
    return any(db.val("SELECT approved FROM orgs WHERE id = ?", o) == 0 for o in orgs)


def suspended_org(db, memberships):
    """The suspended client (row) this person belongs to, if any. AgriSense staff are never blocked."""
    from .rbac import resolve_scope
    for m in memberships:
        oid = resolve_scope(db, team_id=m.get("team_id"), class_id=m.get("class_id"),
                            school_id=m.get("school_id"), org_id=m.get("org_id"))[3]
        if oid:
            o = db.one("SELECT id, name, suspended_at, suspended_reason FROM orgs WHERE id = ? AND kind = 'client'", oid)
            if o and o["suspended_at"]:
                return o
    return None


STAFF_IDLE_MINUTES = 60


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


def check_csrf():
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and not request.path.startswith("/api/v1/"):
        sent = request.form.get("_csrf") or request.headers.get("X-CSRF")
        if not sent or not hmac.compare_digest(sent, session.get("csrf", "")):
            abort(400, "Your session expired. Reload the page and try again.")


def login_required(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        if not g.user:
            return redirect(url_for("public.login", next=request.path))
        return fn(*a, **kw)
    return wrapper


def require(perm, **scope_from_view):
    """Decorator: user must hold perm. scope_from_view maps scope names to view kwargs."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(*a, **kw):
            if not g.user:
                return redirect(url_for("public.login", next=request.path))
            scope = {k: kw.get(v) for k, v in scope_from_view.items()}
            if not can(get_db(), g.memberships, perm, **scope):
                abort(403)
            return fn(*a, **kw)
        return wrapper
    return deco


def allowed(perm, **scope):
    return bool(g.user) and can(get_db(), g.memberships, perm, **scope)


def create_user(db, name, email=None, password=None, must_change=False):
    uid = new_id("usr")
    db.insert("users", id=uid, email=email.lower().strip() if email else None, name=name,
              password_hash=hash_password(password) if password else None, is_active=1,
              must_change_password=1 if must_change else 0, created_at=now())
    return uid


def add_membership(db, user_id, role, org_id=None, school_id=None, class_id=None, team_id=None,
                   child_user_id=None, expires_at=None):
    mid = new_id("mem")
    db.insert("memberships", id=mid, user_id=user_id, role=role, org_id=org_id, school_id=school_id,
              class_id=class_id, team_id=team_id, child_user_id=child_user_id, expires_at=expires_at, created_at=now())
    return mid


def is_locked(u):
    return bool(u and u.get("locked_until") and u["locked_until"] > now())


def _failed(db, u, kind):
    """Count a wrong try against this account; lock it after too many."""
    limit, minutes = LOCKOUT[kind]
    n = (u.get("failed_logins") or 0) + 1
    if n >= limit:
        db.update("users", u["id"], failed_logins=0, locked_until=ahead(minutes=minutes))
        from .services.audit import log
        log(db, "signin.locked", f"{kind} account locked for {minutes} min after {n} wrong tries", user_id=u["id"])
        if kind == "staff" and is_platform_staff(db, u["id"]):
            from .services import mailer
            mailer.alert_owners(db, f"Staff account locked: {u.get('email')}",
                                f"{u.get('name')} ({u.get('email')}) had {n} wrong sign-in tries in a row, so the account is locked "
                                f"for {minutes} minutes.\n\nIf this wasn't them, someone may be guessing the password: check the "
                                f"staff audit log and ask them to change it.")
    else:
        db.update("users", u["id"], failed_logins=n)
    db.commit()


def _cleared(db, u):
    if u.get("failed_logins") or u.get("locked_until"):
        db.update("users", u["id"], failed_logins=0, locked_until=None)


def unlock(db, user_id):
    db.update("users", user_id, failed_logins=0, locked_until=None)


def check_staff_login(email, password):
    """Returns (user, None) on success, else (None, "wrong" | "locked")."""
    db = get_db()
    u = db.one("SELECT * FROM users WHERE email = ? AND is_active = 1", (email or "").lower().strip())
    if u and is_locked(u):
        return None, "locked"
    if u and u["password_hash"] and check_password_hash(u["password_hash"], password or ""):
        _cleared(db, u)
        return u, None
    if u:
        _failed(db, u, "staff")
    return None, "wrong"


def check_student_login(class_code, user_id, pics):
    db = get_db()
    cls = db.one("SELECT * FROM classes WHERE code = ?", (class_code or "").upper().strip())
    if not cls or cls.get("archived_at"):
        return None, "wrong"
    m = db.one("SELECT * FROM memberships WHERE user_id = ? AND class_id = ? AND role = 'student'", user_id, cls["id"])
    if not m:
        return None, "wrong"
    u = db.one("SELECT * FROM users WHERE id = ? AND is_active = 1", user_id)
    if u and is_locked(u):
        return None, "locked"
    if u and u["picture_hash"] and len(pics) == 2 and hmac.compare_digest(u["picture_hash"], picture_hash(pics, user_id)):
        _cleared(db, u)
        return u, None
    if u:
        _failed(db, u, "student")
    return None, "wrong"


# ---- Two-step sign-in for AgriSense staff (authenticator app, RFC 6238 TOTP) ----
import base64
import json
import struct

TOTP_STEP = 30
TOTP_ISSUER = "AgriSense Hub"
PENDING_MINUTES = 10


def is_platform_staff(db, user_id):
    from .rbac import PLATFORM_ROLES, platform_org_id
    roles = [m["role"] for m in db.q("SELECT role FROM memberships WHERE user_id = ? AND org_id = ?", user_id, platform_org_id(db))]
    return any(r in PLATFORM_ROLES for r in roles)


def new_totp_secret():
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def totp_code(secret, step):
    key = base64.b32decode(secret + "=" * (-len(secret) % 8))
    h = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    o = h[-1] & 0x0F
    return "%06d" % ((struct.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % 1000000)


def totp_check(secret, code, last_step=None, t=None):
    """Returns the matched time step (to block reuse) or None. Allows one step of clock drift either way."""
    code = "".join(ch for ch in (code or "") if ch.isdigit())
    if not secret or len(code) != 6:
        return None
    now_step = int((t or time.time()) // TOTP_STEP)
    for step in (now_step - 1, now_step, now_step + 1):
        if (last_step is None or step > last_step) and hmac.compare_digest(totp_code(secret, step), code):
            return step
    return None


def totp_uri(secret, email):
    from urllib.parse import quote
    return f"otpauth://totp/{quote(TOTP_ISSUER)}:{quote(email)}?secret={secret}&issuer={quote(TOTP_ISSUER)}&digits=6&period={TOTP_STEP}"


def qr_svg(text):
    import segno
    return segno.make(text, error="m").svg_inline(scale=5, dark="#14301f")


def new_recovery_codes(n=8):
    """(plain codes to show once, JSON of their hashes to store)."""
    codes = [f"{secrets.token_hex(2)}-{secrets.token_hex(2)}" for _ in range(n)]
    return codes, json.dumps([hash_key(c) for c in codes])


def use_recovery_code(db, user, code):
    code = (code or "").strip().lower()
    hashes = json.loads(user.get("totp_recovery") or "[]")
    h = hash_key(code)
    if h in hashes:
        hashes.remove(h)
        db.run("UPDATE users SET totp_recovery = ? WHERE id = ?", json.dumps(hashes), user["id"])
        return len(hashes)
    return None


# ---- Password resets (adults). Nobody can see a password; they can only be replaced. ----
RESET_MINUTES = 60


def start_reset(db, user):
    """Make a one-use reset link token (only its hash is stored). Older unused links stop working."""
    db.run("UPDATE password_resets SET used_at = ? WHERE user_id = ? AND used_at IS NULL", now(), user["id"])
    token = secrets.token_urlsafe(32)
    db.insert("password_resets", id=new_id("pr"), user_id=user["id"], token_hash=hash_key(token),
              expires_at=ahead(minutes=RESET_MINUTES), created_at=now())
    return token


def reset_from_token(db, token):
    """The reset row (with user) for a valid, unused, unexpired token, else None."""
    if not token:
        return None
    return db.one("""SELECT pr.id AS reset_id, u.* FROM password_resets pr JOIN users u ON u.id = pr.user_id
                     WHERE pr.token_hash = ? AND pr.used_at IS NULL AND pr.expires_at > ? AND u.is_active = 1""",
                  hash_key(token), now())


def temp_password(db, user_id):
    """An admin reset: a temporary password shown once; the person must pick their own at next sign-in."""
    temp = secrets.token_urlsafe(9)
    db.update("users", user_id, password_hash=hash_password(temp), must_change_password=1, failed_logins=0, locked_until=None)
    db.run("UPDATE password_resets SET used_at = ? WHERE user_id = ? AND used_at IS NULL", now(), user_id)
    return temp
