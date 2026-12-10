import smtplib
from datetime import date, timedelta
from email.message import EmailMessage
from html import escape
from celery_app import celery
from config import SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, MAIL_FROM
from models import db
from models.admin import Admin
from models.course import Course
from models.exam import Exam
from models.examiner import Examiner
from models.student import Student
from models.slot import ExamSlot
from models.booking import Booking
from models.marks import Marks
from models.rubric import Rubric
from models.rubric_mark import RubricMark
from routes.slots import slot_range

# Note: "from app import app" is written inside each task, not here,
# because app.py imports the routes and the routes import this file.


def send_mail(to, subject, html):
    if not SMTP_USER or not SMTP_PASSWORD:
        print('SMTP is not set in config.py. Mail not sent to ' + to + ': ' + subject)
        return False

    message = EmailMessage()
    message['Subject'] = subject
    message['From'] = MAIL_FROM or SMTP_USER
    message['To'] = to
    message.set_content('Please open this mail in a mail app that can show HTML.')
    message.add_alternative(html, subtype='html')

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(message)
    return True


@celery.task
def send_exam_reminders():
    from app import app

    tomorrow = date.today() + timedelta(days=1)
    sent = 0
    with app.app_context():
        rows = (db.session.query(Booking, ExamSlot, Exam, Course, Student)
                .join(ExamSlot, Booking.slot_id == ExamSlot.id)
                .join(Exam, ExamSlot.exam_id == Exam.id)
                .join(Course, Exam.course_code == Course.code)
                .join(Student, Booking.student_id == Student.id)
                .filter(Exam.exam_date == tomorrow, Exam.status != 'Removed',
                        ExamSlot.status == 'Active', Booking.status == 'Booked',
                        Student.status == 'Active').all())

        for booking, slot, exam, course, student in rows:
            if not student.email:
                continue
            start, end = slot_range(exam, slot.start_time)
            examiner = db.session.get(Examiner, exam.examiner_id)
            html = (
                '<h2>Exam reminder: ' + escape(exam.name) + '</h2>'
                '<p>Hello ' + escape(student.name) + ', you have an exam tomorrow.</p>'
                '<table border="1" cellpadding="6" cellspacing="0">'
                '<tr><td><b>Examination</b></td><td>' + escape(exam.name) + ' (' + escape(course.name) + ')</td></tr>'
                '<tr><td><b>Date and time</b></td><td>' + exam.exam_date.isoformat() + ', '
                + start.strftime('%H:%M') + ' - ' + end.strftime('%H:%M') + '</td></tr>'
                '<tr><td><b>Examiner</b></td><td>' + escape(examiner.name) + '</td></tr>'
                '<tr><td><b>Instructions</b></td><td>' + escape(exam.instructions or 'None') + '</td></tr>'
                '</table>'
            )
            try:
                if send_mail(student.email, 'Reminder: ' + exam.name + ' is tomorrow', html):
                    sent += 1
            except Exception as error:
                print('Reminder to ' + student.email + ' failed: ' + str(error))
    return sent


@celery.task
def send_scorecard(marks_id):
    from app import app

    with app.app_context():
        marks = db.session.get(Marks, marks_id)
        student = db.session.get(Student, marks.student_id)
        if not student.email:
            print('Scorecard not sent: ' + student.name + ' has no email')
            return False

        exam = db.session.get(Exam, marks.exam_id)
        course = db.session.get(Course, exam.course_code)
        examiner = db.session.get(Examiner, marks.evaluated_by)
        parts = (db.session.query(RubricMark, Rubric)
                 .join(Rubric, RubricMark.rubric_id == Rubric.id)
                 .filter(RubricMark.marks_id == marks.id, RubricMark.status == 'Active').all())

        rows = ''.join(
            '<tr><td>' + escape(r.name) + '</td><td>' + str(r.max_marks) + '</td><td>'
            + str(rm.marks_obtained) + '</td></tr>' for rm, r in parts)
        percent = round(marks.marks_secured / marks.total_marks * 100, 2) if marks.total_marks else 0

        html = (
            '<h2>Results for ' + escape(exam.name) + '</h2>'
            '<h3>Score card</h3>'
            '<p><b>Student:</b> ' + escape(student.name) + '<br>'
            '<b>Course:</b> ' + escape(course.name) + '<br>'
            '<b>Examination:</b> ' + escape(exam.name) + ' (' + exam.exam_date.isoformat() + ')<br>'
            '<b>Examiner:</b> ' + escape(examiner.name) + '</p>'
            '<table border="1" cellpadding="6" cellspacing="0">'
            '<tr><th>Rubric</th><th>Max marks</th><th>Marks obtained</th></tr>' + rows +
            '<tr><td><b>Total</b></td><td><b>' + str(marks.total_marks) + '</b></td>'
            '<td><b>' + str(marks.marks_secured) + '</b></td></tr>'
            '</table>'
            '<p><b>Percentage:</b> ' + str(percent) + ' %</p>'
            '<p><b>Remarks:</b> ' + escape(marks.remarks or 'No remarks') + '</p>'
        )
        return send_mail(student.email, 'Results for ' + exam.name, html)


def month_range(year=None, month=None):
    # start is the first day of the month, end is the first day of the next month.
    # With no arguments it gives the previous month.
    if year is None or month is None:
        last_day = date.today().replace(day=1) - timedelta(days=1)
        year, month = last_day.year, last_day.month
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    return start, end


@celery.task
def send_monthly_report(year=None, month=None):
    from app import app

    start, end = month_range(year, month)
    with app.app_context():
        admin = Admin.query.filter_by(status='Active').first()
        if not admin or not admin.email:
            print('Monthly report not sent: the admin has no email. Add it in the admin Profile.')
            return False

        # every figure is about exams whose exam date fell in that month
        exams = Exam.query.filter(Exam.exam_date >= start, Exam.exam_date < end,
                                  Exam.status != 'Removed').all()
        rows = (db.session.query(Booking, Exam)
                .join(ExamSlot, Booking.slot_id == ExamSlot.id)
                .join(Exam, ExamSlot.exam_id == Exam.id)
                .filter(Exam.exam_date >= start, Exam.exam_date < end, Exam.status != 'Removed',
                        Booking.status.in_(['Booked', 'Completed'])).all())

        completed = [b for b, e in rows if b.status == 'Completed']
        pending = [b for b, e in rows if b.status == 'Booked']
        students_evaluated = len({b.student_id for b in completed})

        activity = {}
        for e in exams:
            activity.setdefault(e.examiner_id, {'exams': 0, 'evaluated': 0, 'pending': 0})['exams'] += 1
        for b, e in rows:
            key = 'evaluated' if b.status == 'Completed' else 'pending'
            activity[e.examiner_id][key] += 1
        top = sorted(activity.items(), key=lambda item: (item[1]['evaluated'], item[1]['exams']),
                     reverse=True)[:5]

        examiner_rows = ''.join(
            '<tr><td>' + escape(db.session.get(Examiner, examiner_id).name) + '</td><td>'
            + str(a['exams']) + '</td><td>' + str(a['evaluated']) + '</td><td>'
            + str(a['pending']) + '</td></tr>' for examiner_id, a in top)
        if not examiner_rows:
            examiner_rows = '<tr><td colspan="4">No examiner activity</td></tr>'

        title = start.strftime('%B %Y')
        html = (
            '<h2>Monthly Examination Report - ' + title + '</h2>'
            '<p>Exams held from ' + start.isoformat() + ' to ' + (end - timedelta(days=1)).isoformat() + '.</p>'
            '<table border="1" cellpadding="6" cellspacing="0">'
            '<tr><td>Examinations conducted</td><td><b>' + str(len(exams)) + '</b></td></tr>'
            '<tr><td>Students evaluated</td><td><b>' + str(students_evaluated) + '</b></td></tr>'
            '<tr><td>Completed bookings</td><td><b>' + str(len(completed)) + '</b></td></tr>'
            '<tr><td>Pending evaluations</td><td><b>' + str(len(pending)) + '</b></td></tr>'
            '</table>'
            '<h3>Most active examiners</h3>'
            '<table border="1" cellpadding="6" cellspacing="0">'
            '<tr><th>Examiner</th><th>Exams conducted</th><th>Students evaluated</th><th>Pending</th></tr>'
            + examiner_rows + '</table>'
        )
        return send_mail(admin.email, 'Monthly Examination Report - ' + title, html)


@celery.task
def send_student_report(student_id):
    from app import app

    with app.app_context():
        student = db.session.get(Student, student_id)
        if not student.email:
            print('Report not sent: ' + student.name + ' has no email')
            return False

        rows = (db.session.query(Booking, ExamSlot, Exam, Course, Examiner)
                .join(ExamSlot, Booking.slot_id == ExamSlot.id)
                .join(Exam, ExamSlot.exam_id == Exam.id)
                .join(Course, Exam.course_code == Course.code)
                .join(Examiner, Exam.examiner_id == Examiner.id)
                .filter(Booking.student_id == student.id, Exam.status != 'Removed')
                .order_by(Exam.exam_date, ExamSlot.start_time).all())

        table = ''
        for booking, slot, exam, course, examiner in rows:
            start, end = slot_range(exam, slot.start_time)
            marks = Marks.query.filter_by(booking_id=booking.id).first()
            status = 'Evaluated' if booking.status == 'Completed' else booking.status
            score = str(marks.marks_secured) + ' / ' + str(marks.total_marks) if marks else '-'
            table += (
                '<tr><td>' + escape(exam.name) + '</td><td>' + escape(course.name) + '</td><td>'
                + exam.exam_date.isoformat() + ' ' + start.strftime('%H:%M') + '-' + end.strftime('%H:%M')
                + '</td><td>' + escape(examiner.name) + '</td><td>' + status + '</td><td>' + score
                + '</td><td>' + escape(marks.remarks or '' if marks else '') + '</td></tr>')
        if not table:
            table = '<tr><td colspan="7">No bookings yet</td></tr>'

        count = lambda status: len([r for r in rows if r[0].status == status])
        html = (
            '<h2>Examination report</h2>'
            '<p>Hello ' + escape(student.name) + ', here is your examination report.</p>'
            '<p><b>Booked:</b> ' + str(count('Booked')) + ' &nbsp; <b>Evaluated:</b> ' + str(count('Completed'))
            + ' &nbsp; <b>Cancelled:</b> ' + str(count('Cancelled')) + '</p>'
            '<table border="1" cellpadding="6" cellspacing="0">'
            '<tr><th>Exam</th><th>Course</th><th>Date and time</th><th>Examiner</th>'
            '<th>Status</th><th>Marks</th><th>Remarks</th></tr>' + table + '</table>'
        )
        return send_mail(student.email, 'Your Examination Report', html)
