"""
Transactional Gmail & HTTPS Email Notification Engine for CAP Compass.

Sends official branded HTML + Plaintext email notifications directly to a user's
Gmail address when an administrator suspends or reactivates their account.

Delivery Priority (Zero external pip dependencies — pure Python stdlib):
  1. Brevo HTTPS Transactional API (`BREVO_API_KEY` + `BREVO_SENDER_EMAIL` / `GMAIL_SENDER_EMAIL`)
     — Runs over HTTPS port 443 (works on Render Free Tier & supports verified @gmail.com senders).
  2. Resend HTTPS API (`RESEND_API_KEY` + `RESEND_FROM_EMAIL`)
     — Runs over HTTPS port 443 (works on Render Free Tier with custom domain).
  3. Gmail / Custom TLS SMTP (`GMAIL_SENDER_EMAIL` + `GMAIL_APP_PASSWORD`, or `SMTP_HOST`/`SMTP_USER`/`SMTP_PASSWORD`)
     — Connects via SSL (465) or STARTTLS (587) using a 16-character Google App Password.
  4. Always generates a pre-filled 1-click Gmail Web Compose link (`gmail_compose_url`)
     as an instant zero-config fallback for the Admin Console.
"""

from __future__ import annotations

import html
import json
import os
import smtplib
import ssl
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage
from email.utils import formataddr
from typing import Any, Dict, Optional, Tuple

from .security import sanitize_email, sanitize_text

PLATFORM_URL = os.environ.get("CAP_PUBLIC_APP_URL", "https://cap-campus.vercel.app").strip()
SUPPORT_WHATSAPP = "+91 9920627188"
SUPPORT_WA_URL = "https://wa.me/919920627188"
SENDER_DISPLAY_NAME = "CAP Compass Security & Support"


def _scrub_header(val: str, max_len: int = 160) -> str:
    """Prevent CRLF / SMTP header injection."""
    clean = (val or "").replace("\r", " ").replace("\n", " ").strip()
    return clean[:max_len]


def _resolve_provider_config() -> Tuple[str, Optional[str]]:
    """Return (provider_name, sender_email) based on configured environment variables."""
    brevo_key = os.environ.get("BREVO_API_KEY", "").strip()
    brevo_sender = sanitize_email(
        os.environ.get("BREVO_SENDER_EMAIL", "").strip()
        or os.environ.get("GMAIL_SENDER_EMAIL", "").strip()
        or os.environ.get("SMTP_USER", "").strip()
    )
    if brevo_key and brevo_sender:
        return ("brevo_api", brevo_sender)

    resend_key = os.environ.get("RESEND_API_KEY", "").strip()
    resend_sender = sanitize_email(
        os.environ.get("RESEND_FROM_EMAIL", "").strip()
    )
    if resend_key and resend_sender:
        return ("resend_api", resend_sender)

    gmail_user = sanitize_email(
        os.environ.get("GMAIL_SENDER_EMAIL", "").strip()
        or os.environ.get("SMTP_USER", "").strip()
    )
    gmail_pass = (
        os.environ.get("GMAIL_APP_PASSWORD", "").strip()
        or os.environ.get("SMTP_PASSWORD", "").strip()
    ).replace(" ", "")
    if gmail_user and gmail_pass:
        return ("gmail_smtp", gmail_user)

    return ("unconfigured", None)


def get_email_delivery_status() -> Dict[str, Any]:
    """Non-sensitive email notification diagnostics for /api/admin/overview."""
    provider, sender = _resolve_provider_config()
    return {
        "configured": provider != "unconfigured",
        "provider": provider,
        "sender_email": sender,
    }


def _build_account_status_content(
    *,
    recipient_email: str,
    full_name: str,
    is_suspended: bool,
    reason: Optional[str] = None,
) -> Tuple[str, str, str]:
    """Build (subject, plain_text, html_body) with strict HTML escaping."""
    safe_name = sanitize_text(full_name, max_len=80) or "Student"
    safe_reason = (
        sanitize_text(reason, max_len=350)
        or "Administrative policy review / Terms of Service enforcement."
    )

    esc_name = html.escape(safe_name)
    esc_email = html.escape(recipient_email)
    esc_reason = html.escape(safe_reason)

    if is_suspended:
        subject = "CAP Compass — Your Account Has Been Suspended"
        plain_text = (
            f"Hello {safe_name},\n\n"
            f"Your CAP Compass account ({recipient_email}) has been suspended by an administrator.\n\n"
            f"Reason: {safe_reason}\n\n"
            f"What this means:\n"
            f"- Active sign-in sessions for {recipient_email} have been signed out.\n"
            f"- Access to CAP Compass tools, predictors, and the AI Counsellor is paused until your account is reactivated.\n\n"
            f"If you believe this was done in error or wish to request a review, simply reply to this email "
            f"or message CAP Compass Support on WhatsApp at {SUPPORT_WHATSAPP}.\n\n"
            f"{PLATFORM_URL}\n\n"
            f"Regards,\n"
            f"CAP Compass Administration Team"
        )
        html_body = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:24px 12px;background-color:#F8FAFC;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1E293B;">
  <div style="max-width:560px;margin:0 auto;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:16px;overflow:hidden;">
    <div style="background:#172554;padding:22px 26px;color:#FFFFFF;">
      <div style="font-size:11px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#C7D2FE;">CAP Compass Account Update</div>
      <h1 style="margin:6px 0 0;font-size:20px;font-weight:800;color:#FFFFFF;">Account Suspended</h1>
    </div>
    <div style="padding:26px;font-size:14px;line-height:1.6;color:#334155;">
      <p style="margin:0 0 14px;">Hello <strong style="color:#172554;">{esc_name}</strong>,</p>
      <p style="margin:0 0 16px;">
        Your <strong>CAP Compass</strong> account (<span style="font-family:monospace;color:#172554;">{esc_email}</span>)
        has been suspended by an administrator.
      </p>
      <div style="background:#F8FAFC;border:1px solid #CBD5E1;border-left:4px solid #DC2626;border-radius:10px;padding:12px 16px;margin:0 0 18px;">
        <div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#DC2626;margin-bottom:4px;">Reason</div>
        <div style="font-size:13px;color:#1E293B;font-weight:600;">{esc_reason}</div>
      </div>
      <p style="margin:0 0 16px;font-size:13px;color:#475569;">
        Your active workspace sessions have been paused. If you believe this was in error or would like to request reactivation, please reply directly to this email or contact CAP Compass Support on WhatsApp at <strong style="color:#172554;">{SUPPORT_WHATSAPP}</strong>.
      </p>
      <a href="{PLATFORM_URL}" style="display:inline-block;background:#4F46E5;color:#FFFFFF;text-decoration:none;font-size:13px;font-weight:700;padding:10px 18px;border-radius:10px;">
        Visit CAP Compass &rarr;
      </a>
    </div>
    <div style="background:#F8FAFC;border-top:1px solid #E2E8F0;padding:14px 26px;font-size:11px;color:#94A3B8;">
      CAP Compass Admission Intelligence &bull; <a href="{PLATFORM_URL}" style="color:#4F46E5;text-decoration:none;">{PLATFORM_URL}</a>
    </div>
  </div>
</body>
</html>"""
    else:
        subject = "CAP Compass — Your Account Has Been Reactivated"
        plain_text = (
            f"Hello {safe_name},\n\n"
            f"Good news! Your CAP Compass account ({recipient_email}) has been reactivated by an administrator.\n\n"
            f"You can now sign back in with Google to access all predictors, college insights, your saved shortlist, "
            f"and the AI Counsellor at:\n{PLATFORM_URL}/login\n\n"
            f"Regards,\n"
            f"CAP Compass Administration Team"
        )
        html_body = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"></head>
<body style="margin:0;padding:24px 12px;background-color:#F8FAFC;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#1E293B;">
  <div style="max-width:560px;margin:0 auto;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:16px;overflow:hidden;">
    <div style="background:#172554;padding:22px 26px;color:#FFFFFF;">
      <div style="font-size:11px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#A7F3D0;">CAP Compass Account Update</div>
      <h1 style="margin:6px 0 0;font-size:20px;font-weight:800;color:#FFFFFF;">Account Reactivated</h1>
    </div>
    <div style="padding:26px;font-size:14px;line-height:1.6;color:#334155;">
      <p style="margin:0 0 14px;">Hello <strong style="color:#172554;">{esc_name}</strong>,</p>
      <p style="margin:0 0 18px;">
        Your <strong>CAP Compass</strong> account (<span style="font-family:monospace;color:#172554;">{esc_email}</span>)
        has been reactivated. Full access to your workspace, predictors, shortlist, and the AI Counsellor has been restored.
      </p>
      <a href="{PLATFORM_URL}/login" style="display:inline-block;background:#4F46E5;color:#FFFFFF;text-decoration:none;font-size:13px;font-weight:700;padding:10px 18px;border-radius:10px;">
        Sign In to CAP Compass &rarr;
      </a>
    </div>
    <div style="background:#F8FAFC;border-top:1px solid #E2E8F0;padding:14px 26px;font-size:11px;color:#94A3B8;">
      CAP Compass Admission Intelligence &bull; <a href="{PLATFORM_URL}" style="color:#4F46E5;text-decoration:none;">{PLATFORM_URL}</a>
    </div>
  </div>
</body>
</html>"""

    return (_scrub_header(subject), plain_text, html_body)


def _send_via_brevo(
    api_key: str,
    sender_email: str,
    recipient_email: str,
    recipient_name: str,
    subject: str,
    plain_text: str,
    html_body: str,
) -> None:
    payload = {
        "sender": {"name": SENDER_DISPLAY_NAME, "email": sender_email},
        "replyTo": {"name": SENDER_DISPLAY_NAME, "email": sender_email},
        "to": [{"email": recipient_email, "name": _scrub_header(recipient_name, 80) or "Student"}],
        "subject": subject,
        "textContent": plain_text,
        "htmlContent": html_body,
    }
    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "CAP-Compass-Mailer/1.0",
            "api-key": api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"Brevo API returned HTTP {resp.status}")


def _send_via_resend(
    api_key: str,
    sender_email: str,
    recipient_email: str,
    subject: str,
    plain_text: str,
    html_body: str,
) -> None:
    payload = {
        "from": formataddr((SENDER_DISPLAY_NAME, sender_email)),
        "to": [recipient_email],
        "subject": subject,
        "text": plain_text,
        "html": html_body,
    }
    req = urllib.request.Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        if resp.status >= 300:
            raise RuntimeError(f"Resend API returned HTTP {resp.status}")


def _send_via_smtp(
    sender_email: str,
    app_password: str,
    recipient_email: str,
    subject: str,
    plain_text: str,
    html_body: str,
) -> None:
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com").strip() or "smtp.gmail.com"
    try:
        port = int(os.environ.get("SMTP_PORT", "465").strip() or "465")
    except ValueError:
        port = 465

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((SENDER_DISPLAY_NAME, sender_email))
    msg["To"] = recipient_email
    msg.set_content(plain_text)
    msg.add_alternative(html_body, subtype="html")

    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=10, context=ctx) as server:
            server.login(sender_email, app_password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=10) as server:
            server.ehlo()
            server.starttls(context=ctx)
            server.ehlo()
            server.login(sender_email, app_password)
            server.send_message(msg)


def send_account_status_email(
    *,
    recipient_email: str,
    full_name: str,
    is_suspended: bool,
    reason: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Dispatch an account suspension or reactivation email to `recipient_email`.
    Never raises — always returns structured delivery status plus a 1-click
    Gmail Web compose fallback URL so the admin action itself never fails.
    """
    clean_recipient = sanitize_email(recipient_email)
    if not clean_recipient:
        return {
            "attempted": False,
            "sent": False,
            "provider": "invalid_recipient",
            "recipient": recipient_email,
            "message": "Recipient email address is invalid.",
        }

    subject, plain_text, html_body = _build_account_status_content(
        recipient_email=clean_recipient,
        full_name=full_name,
        is_suspended=is_suspended,
        reason=reason,
    )

    gmail_compose_url = (
        "https://mail.google.com/mail/?view=cm&fs=1"
        f"&to={urllib.parse.quote(clean_recipient)}"
        f"&su={urllib.parse.quote(subject)}"
        f"&body={urllib.parse.quote(plain_text)}"
    )
    mailto_url = (
        f"mailto:{urllib.parse.quote(clean_recipient)}"
        f"?subject={urllib.parse.quote(subject)}"
        f"&body={urllib.parse.quote(plain_text)}"
    )

    # Try configured providers in order: Brevo HTTPS -> Resend HTTPS -> Gmail/TLS SMTP
    errors = []

    brevo_key = os.environ.get("BREVO_API_KEY", "").strip()
    brevo_sender = sanitize_email(
        os.environ.get("BREVO_SENDER_EMAIL", "").strip()
        or os.environ.get("GMAIL_SENDER_EMAIL", "").strip()
        or os.environ.get("SMTP_USER", "").strip()
    )
    if brevo_key and brevo_sender:
        try:
            _send_via_brevo(
                brevo_key,
                brevo_sender,
                clean_recipient,
                full_name,
                subject,
                plain_text,
                html_body,
            )
            return {
                "attempted": True,
                "sent": True,
                "provider": "brevo_api",
                "recipient": clean_recipient,
                "subject": subject,
                "gmail_compose_url": gmail_compose_url,
                "mailto_url": mailto_url,
                "message": f"Notification emailed to {clean_recipient} via Brevo HTTPS API.",
            }
        except urllib.error.HTTPError as exc:
            detail_hint = f"HTTP {exc.code}"
            try:
                err_json = json.loads(exc.read().decode("utf-8", "ignore") or "{}")
                msg_raw = sanitize_text(str(err_json.get("message") or ""), max_len=140) or ""
                if "unrecognized ip" in msg_raw.lower() or "authorised_ips" in msg_raw.lower():
                    detail_hint = (
                        f"HTTP {exc.code} — Brevo blocked Render's IP. Open app.brevo.com/security/authorised_ips and click 'Deactivate blocking'"
                    )
                elif "key not found" in msg_raw.lower():
                    detail_hint = (
                        f"HTTP {exc.code} — Invalid BREVO_API_KEY (ensure you used an 'xkeysib-...' key from the API Keys tab, not the SMTP key)"
                    )
                elif msg_raw:
                    detail_hint = f"HTTP {exc.code} ({msg_raw})"
            except Exception:
                pass
            errors.append(f"brevo_api: {detail_hint}")
        except Exception as exc:
            errors.append(f"brevo_api: {type(exc).__name__}")

    resend_key = os.environ.get("RESEND_API_KEY", "").strip()
    resend_sender = sanitize_email(os.environ.get("RESEND_FROM_EMAIL", "").strip())
    if resend_key and resend_sender:
        try:
            _send_via_resend(
                resend_key,
                resend_sender,
                clean_recipient,
                subject,
                plain_text,
                html_body,
            )
            return {
                "attempted": True,
                "sent": True,
                "provider": "resend_api",
                "recipient": clean_recipient,
                "subject": subject,
                "gmail_compose_url": gmail_compose_url,
                "mailto_url": mailto_url,
                "message": f"Notification emailed to {clean_recipient} via Resend HTTPS API.",
            }
        except Exception as exc:
            errors.append(f"resend_api: {type(exc).__name__}")

    gmail_user = sanitize_email(
        os.environ.get("GMAIL_SENDER_EMAIL", "").strip()
        or os.environ.get("SMTP_USER", "").strip()
    )
    gmail_pass = (
        os.environ.get("GMAIL_APP_PASSWORD", "").strip()
        or os.environ.get("SMTP_PASSWORD", "").strip()
    ).replace(" ", "")
    if gmail_user and gmail_pass:
        try:
            _send_via_smtp(
                gmail_user,
                gmail_pass,
                clean_recipient,
                subject,
                plain_text,
                html_body,
            )
            return {
                "attempted": True,
                "sent": True,
                "provider": "gmail_smtp",
                "recipient": clean_recipient,
                "subject": subject,
                "gmail_compose_url": gmail_compose_url,
                "mailto_url": mailto_url,
                "message": f"Notification emailed to {clean_recipient} via Gmail SMTP.",
            }
        except Exception as exc:
            errors.append(f"gmail_smtp: {type(exc).__name__}")

    if errors:
        return {
            "attempted": True,
            "sent": False,
            "provider": "delivery_failed",
            "recipient": clean_recipient,
            "subject": subject,
            "gmail_compose_url": gmail_compose_url,
            "mailto_url": mailto_url,
            "message": (
                f"Account updated, but automatic email delivery encountered an error ({', '.join(errors)}). "
                "Use the 1-click Gmail Compose button to send the notice directly."
            ),
        }

    return {
        "attempted": False,
        "sent": False,
        "provider": "unconfigured",
        "recipient": clean_recipient,
        "subject": subject,
        "gmail_compose_url": gmail_compose_url,
        "mailto_url": mailto_url,
        "message": (
            "Account updated. Configure GMAIL_SENDER_EMAIL + GMAIL_APP_PASSWORD (or BREVO_API_KEY) "
            "for automatic background emails, or click 'Send in Gmail' to notify the user immediately."
        ),
    }
