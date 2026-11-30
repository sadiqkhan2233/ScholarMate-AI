"""Sends email using Gmail with an App Password. Optional."""
import smtplib
from email.message import EmailMessage
from config.settings import get_secret


def email_ready():
    return bool(get_secret("GMAIL_ADDRESS") and get_secret("GMAIL_APP_PASSWORD"))


def send_email(subject, body):
    sender = get_secret("GMAIL_ADDRESS")
    password = get_secret("GMAIL_APP_PASSWORD")
    if not sender or not password:
        raise ValueError("Email is not set up. Add GMAIL_ADDRESS and GMAIL_APP_PASSWORD.")
    to = get_secret("NOTIFY_TO") or sender
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password.replace(" ", ""))
        server.send_message(msg)
