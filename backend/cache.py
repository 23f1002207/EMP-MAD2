import json
import redis
from config import REDIS_URL

# how long cached data lives (seconds)
EXAM_TTL = 300        # examinations: 5 minutes
SCHEDULE_TTL = 120    # examination schedules (slots): 2 minutes
RUBRIC_TTL = 900      # rubrics: 15 minutes
ANALYTICS_TTL = 120   # admin analytics: 2 minutes

PREFIX = 'cache:'
client = redis.Redis.from_url(REDIS_URL, decode_responses=True,
                              socket_connect_timeout=1, socket_timeout=1)

# If Redis is down every function below quietly does nothing,
# so the app keeps working from the database, just without the speed-up.


def get_many(keys):
    if not keys:
        return []
    try:
        values = client.mget([PREFIX + k for k in keys])
    except redis.RedisError:
        return [None] * len(keys)
    return [json.loads(v) if v is not None else None for v in values]


def get(key):
    return get_many([key])[0]


def put(key, value, seconds):
    try:
        client.setex(PREFIX + key, seconds, json.dumps(value))
    except redis.RedisError:
        pass


def delete(*keys):
    try:
        client.delete(*[PREFIX + k for k in keys])
    except redis.RedisError:
        pass


def delete_prefix(prefix):
    try:
        keys = list(client.scan_iter(match=PREFIX + prefix + '*'))
        if keys:
            client.delete(*keys)
    except redis.RedisError:
        pass


# ---------- what to clear when something changes ----------

def exam_changed(exam_id):
    # an exam or its rubrics were edited or deleted. Its slots show the exam name,
    # date, time and examiner, so slots are cleared too.
    delete('exam:%d' % exam_id, 'rubrics:%d' % exam_id, 'analytics')
    delete_prefix('slot:')


def names_changed():
    # a course or an examiner was renamed. Exams and slots show those names.
    delete_prefix('exam:')
    delete_prefix('slot:')
    delete('analytics')


def slot_changed(slot_id):
    delete('slot:%d' % slot_id)


def bookings_changed():
    delete('analytics')
