EXAMINATION MANAGEMENT PORTAL

1. INSTALL (once)
   - Python packages:   cd backend
                        pip install -r requirements.txt
   - Redis server (Celery needs it):
       Windows : install Memurai (Redis for Windows), or use WSL (sudo apt install redis-server),
                 or Docker (docker run -d -p 6379:6379 redis)
       Linux   : sudo apt install redis-server
       Mac     : brew install redis

2. EMAIL SETTINGS  (backend/config.py)
   Fill SMTP_USER, SMTP_PASSWORD (and MAIL_FROM if you want). See the comments in the file.
   Until they are filled, nothing is mailed; the Celery worker just prints "SMTP is not set".

3. RUN  (4 terminals, all from the backend folder, in this order)
   Terminal 1:  redis-server                  (skip if Redis already runs as a service)
   Terminal 2:  python app.py                 -> http://127.0.0.1:5000   (login A1 / A1)
   Terminal 3:  celery -A celery_app worker --loglevel=info --pool=solo
   Terminal 4:  celery -A celery_app beat --loglevel=info

   --pool=solo is needed on Windows. It also works on Linux/Mac.
   Delete backend/instance/emp.db first if you have an older database.

4. REMINDER SCHEDULE  (backend/celery_app.py)
   Now: every 5 minutes (testing). For once a day at 12:00 am, replace
        crontab(minute='*/5')   with   crontab(hour=0, minute=0)
   then restart the beat terminal.

5. MONTHLY REPORT  (admin, automatic)
   Runs on the 1st of every month at 12:10 am and mails the PREVIOUS month's report to the admin.
   The admin must have an email (admin Profile).
   To test it now, from the backend folder (worker must be running):
     python -c "from tasks import send_monthly_report; send_monthly_report.delay(2026, 12)"
   (year, month) is optional; with no arguments it reports the previous month.

6. STUDENT REPORT
   Student navbar -> Report emails the student their own examination report.

7. REDIS CACHING  (backend/cache.py)
   Cached: examinations (5 min), rubrics (15 min), examination schedules / slots (2 min),
   admin analytics (2 min). Change the times at the top of cache.py.
   A cached item is cleared the moment something changes it; the expiry is the safety net.
   If Redis is not running the app still works from the database, only slower.
   See it working (Redis terminal):
     redis-cli --scan --pattern "cache:*"        list cached items
     redis-cli ttl cache:exam:1                  seconds left before it expires
   (Memurai on Windows: use memurai-cli instead of redis-cli.)

