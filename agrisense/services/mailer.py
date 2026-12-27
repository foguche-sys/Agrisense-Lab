"""Outgoing email. Set ONE provider in Render's Environment settings:

  POSTMARK_SERVER_TOKEN=...            (Postmark, https://postmarkapp.com)
  SENDGRID_API_KEY=...                 (SendGrid, https://sendgrid.com)
  SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD   (any SMTP mail server)

and MAIL_FROM (a sender address verified with that provider), e.g. "AgriSense Hub <support@agrisensehub.com>".
Every email is also written to the outbox table (staff can see it on /staff/emails), with secret links removed,
so nothing is lost while no provider is set up yet."""
import json
import os
import re
import smtplib
import ssl
import urllib.request
from email.message import EmailMessage

from ..db import now

SITE_URL = os.environ.get("SITE_URL", "https://lab.agrisensehub.com").rstrip("/")
_SECRET_LINK = re.compile(r"https?://\S*/reset/\S+")


def mail_from():
    return os.environ.get("MAIL_FROM", "AgriSense Hub <support@agrisensehub.com>")


def provider():
    if os.environ.get("POSTMARK_SERVER_TOKEN"):
        return "postmark"
    if os.environ.get("SENDGRID_API_KEY"):
        return "sendgrid"
    if os.environ.get("SMTP_HOST"):
        return "smtp"
    return None


def _testing():
    try:
        from flask import current_app
        return bool(current_app.config.get("TESTING"))
    except RuntimeError:
        return False


def _send_postmark(to, subject, text):
    req = urllib.request.Request("https://api.postmarkapp.com/email", method="POST",
                                 data=json.dumps({"From": mail_from(), "To": to, "Subject": subject, "TextBody": text,
                                                  "MessageStream": "outbound"}).encode(),
                                 headers={"Accept": "application/json", "Content-Type": "application/json",
                                          "X-Postmark-Server-Token": os.environ["POSTMARK_SERVER_TOKEN"]})
    urllib.request.urlopen(req, timeout=10).read()


def _send_sendgrid(to, subject, text):
    m = re.match(r"\s*(.*?)\s*<(.+)>", mail_from())
    sender = {"email": m.group(2), "name": m.group(1)} if m else {"email": mail_from()}
    req = urllib.request.Request("https://api.sendgrid.com/v3/mail/send", method="POST",
                                 data=json.dumps({"personalizations": [{"to": [{"email": to}]}], "from": sender,
                                                  "subject": subject, "content": [{"type": "text/plain", "value": text}]}).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {os.environ['SENDGRID_API_KEY']}"})
    urllib.request.urlopen(req, timeout=10).read()


def _send_smtp(to, subject, text):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = mail_from(), to, subject
    msg.set_content(text)
    port = int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(os.environ["SMTP_HOST"], port, timeout=10) as s:
        if port != 25:
            s.starttls(context=ssl.create_default_context())
        if os.environ.get("SMTP_USER"):
            s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
        s.send_message(msg)


def send(db, to, subject, text, kind=""):
    """Send one plain-text email; returns the status. Never raises (a mail failure must not break the page)."""
    if not to or "@" not in to:
        return "skipped"
    text = text.rstrip() + f"\n\n--\nAgriSense Hub · {SITE_URL}\n"
    p = provider()
    status, err = ("test", None) if _testing() else ("not_configured", None) if not p else ("sent", None)
    if status == "sent":
        try:
            {"postmark": _send_postmark, "sendgrid": _send_sendgrid, "smtp": _send_smtp}[p](to, subject, text)
        except Exception as e:  # noqa: BLE001 - record and carry on
            status, err = "failed", str(e)[:300]
    db.insert("outbox", to_addr=to, subject=subject[:200], body=_SECRET_LINK.sub("[reset link removed]", text)[:4000],
              kind=kind, status=status, provider=p, error=err, created_at=now())
    return status


def owner_emails(db):
    from ..rbac import platform_org_id
    rows = db.q("SELECT DISTINCT u.email FROM memberships m JOIN users u ON u.id = m.user_id "
                "WHERE m.org_id = ? AND m.role = 'owner' AND u.is_active = 1 AND u.email IS NOT NULL", platform_org_id(db))
    extra = [e.strip() for e in os.environ.get("ALERT_EMAIL", "").split(",") if e.strip()]
    return sorted({r["email"] for r in rows} | set(extra))


def alert_owners(db, subject, text):
    """Security and account alerts to every owner (and ALERT_EMAIL, if set)."""
    for e in owner_emails(db):
        send(db, e, f"[AgriSense alert] {subject}", text, kind="alert")


def client_contacts(db, org_id, roles=("client_admin", "billing")):
    rows = db.q(f"""SELECT DISTINCT u.email FROM memberships m JOIN users u ON u.id = m.user_id LEFT JOIN schools s ON s.id = m.school_id
                    WHERE (m.org_id = ? OR s.org_id = ?) AND m.role IN ({','.join('?' * len(roles))}) AND u.is_active = 1
                    AND u.email IS NOT NULL""", org_id, org_id, *roles)
    if not rows:   # small schools: the school admin is the contact
        rows = db.q("""SELECT DISTINCT u.email FROM memberships m JOIN users u ON u.id = m.user_id JOIN schools s ON s.id = m.school_id
                       WHERE s.org_id = ? AND m.role = 'school_admin' AND u.is_active = 1 AND u.email IS NOT NULL""", org_id)
    return [r["email"] for r in rows]
