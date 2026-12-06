import smtplib
from email.message import EmailMessage
from urllib.parse import quote

from .config import SAFE_MODE, SMTP_HOST, SMTP_PASSWORD, SMTP_PORT, SMTP_USER, TEST_INBOX


class SendError(Exception):
    pass


def smtp_ready():
    return bool(SMTP_USER and SMTP_PASSWORD)


def resolve_recipient(person_email, profile_email):
    """Where an email actually goes. In safe mode it never reaches the founder."""
    if SAFE_MODE:
        target = TEST_INBOX or profile_email or SMTP_USER
        if not target:
            raise SendError("Safe mode is on but there's no test inbox. Add your email to your profile.")
        return target, True
    if not person_email:
        raise SendError("No verified email for this person yet.")
    return person_email, False


def send(to, subject, body, reply_to=None):
    if not smtp_ready():
        raise SendError("SMTP isn't configured. Set SMTP_USER and SMTP_PASSWORD in .env.")
    msg = EmailMessage()
    msg["From"] = SMTP_USER
    msg["To"] = to
    msg["Subject"] = subject
    if reply_to:
        msg["Reply-To"] = reply_to
    msg.set_content(body)
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.send_message(msg)
    except (smtplib.SMTPException, OSError) as exc:
        raise SendError("SMTP send failed: {}".format(exc))


def gmail_compose_url(to, subject, body):
    return "https://mail.google.com/mail/?view=cm&fs=1&to={}&su={}&body={}".format(
        quote(to or ""), quote(subject or ""), quote(body or ""))
