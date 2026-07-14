"""
notifier.py
Free, open-source notification channels. No paid services required.

EMAIL: uses Python's built-in smtplib + any free SMTP (Gmail app password works).
TELEGRAM: uses Telegram's free Bot API (just HTTP POST, no library needed).

Set credentials via environment variables (never hardcode secrets):
    SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, ALERT_EMAIL_TO
    TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
"""
import os
import smtplib
import urllib.request
import urllib.parse
from email.mime.text import MIMEText


def send_email(subject: str, body_markdown: str) -> bool:
    host = os.environ.get("SMTP_HOST")
    port = int(os.environ.get("SMTP_PORT", 587))
    user = os.environ.get("SMTP_USER")
    pw = os.environ.get("SMTP_PASS")
    to_addr = os.environ.get("ALERT_EMAIL_TO")

    if not all([host, user, pw, to_addr]):
        print("[notifier] Email not configured (missing env vars) - skipping.")
        return False

    msg = MIMEText(body_markdown, "plain")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to_addr

    try:
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(user, pw)
            server.sendmail(user, [to_addr], msg.as_string())
        print("[notifier] Email sent.")
        return True
    except Exception as e:
        print(f"[notifier] Email failed: {e}")
        return False


def send_telegram(message: str) -> bool:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not all([token, chat_id]):
        print("[notifier] Telegram not configured (missing env vars) - skipping.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": message[:4000],  # Telegram message length limit
        "parse_mode": "Markdown",
    }).encode()
    try:
        urllib.request.urlopen(url, data=data, timeout=10)
        print("[notifier] Telegram sent.")
        return True
    except Exception as e:
        print(f"[notifier] Telegram failed: {e}")
        return False


def notify_all(subject: str, body: str):
    send_email(subject, body)
    send_telegram(f"*{subject}*\n\n{body}")
