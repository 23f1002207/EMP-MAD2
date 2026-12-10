# ---------- Redis (Celery broker) ----------
REDIS_URL = 'redis://localhost:6379/0'

# ---------- SMTP (outgoing mail) ----------
# Fill these in. While SMTP_USER or SMTP_PASSWORD is empty, no mail is sent;
# the worker only prints "SMTP is not set" so nothing crashes.
SMTP_HOST = 'smtp.gmail.com'          # Gmail: smtp.gmail.com | Outlook: smtp.office365.com
SMTP_PORT = 587                       # 587 (STARTTLS) for both
SMTP_USER = 'shareshwaran@gmail.com'                        # your full email address, e.g. yourname@gmail.com
SMTP_PASSWORD = 'jbvy skem ijfo stxy'                    # Gmail: a 16-character App Password (not your login password)
MAIL_FROM = 'shareshwaran@gmail.com'                        # shown as the sender. Leave empty to use SMTP_USER
