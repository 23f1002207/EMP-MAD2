import os
import sys
from celery import Celery
from celery.schedules import crontab
from config import REDIS_URL

# Celery removes this folder from the path after loading, but the tasks
# import app.py later, so keep the folder on the path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

celery = Celery('emp', broker=REDIS_URL, include=['tasks'])

celery.conf.timezone = 'Asia/Kolkata'

# if Redis is down, give up quickly so saving marks is not slowed down
celery.conf.broker_transport_options = {'max_retries': 1, 'interval_start': 0, 'interval_step': 0.2}

celery.conf.beat_schedule = {
    'exam-reminder': {
        'task': 'tasks.send_exam_reminders',
        # testing: every 5 minutes
        'schedule': crontab(minute='*/5'),
        # final: once a day at 12:00 am. Replace the line above with
        # 'schedule': crontab(hour=0, minute=0),
    },
    'monthly-report': {
        'task': 'tasks.send_monthly_report',
        # 1st day of every month at 12:10 am. Reports on the previous month.
        'schedule': crontab(day_of_month=1, hour=0, minute=10),
    },
}
