from datetime import datetime
from flask import Blueprint, request, jsonify
from sqlalchemy import func
import cache
from models import db
from models.user import User
from models.course import Course
from models.exam import Exam
from models.rubric import Rubric
from models.examiner import Examiner
from models.student import Student
from models.slot import ExamSlot
from models.booking import Booking
from models.marks import Marks
from models.rubric_mark import RubricMark
from routes.auth import role_required, get_user
from routes.exams import class_exams
from routes.slots import slot_range, slot_is_open, slot_dicts
from tasks import send_scorecard, send_student_report

bookings = Blueprint('bookings', __name__, url_prefix='/api')

ACTIVE = ['Booked', 'Completed']


def current_student():
    return Student.query.filter_by(user_id=get_user().id).first()


def current_examiner():
    return Examiner.query.filter_by(user_id=get_user().id).first()


# ---------- student: slots, book, cancel ----------

@bookings.route('/student/exams/<int:exam_id>/slots', methods=['GET'])
@role_required('Student')
def student_slots(exam_id):
    student = current_student()
    exam = next((e for e in class_exams(student) if e.id == exam_id), None)
    if not exam:
        return jsonify({'error': 'Exam not found'}), 404

    slots = ExamSlot.query.filter_by(exam_id=exam.id, status='Active').order_by(ExamSlot.start_time).all()
    result = []
    for s, d in zip(slots, slot_dicts(slots)):
        mine = (Booking.query.filter(Booking.student_id == student.id, Booking.slot_id == s.id,
                                     Booking.status.in_(ACTIVE)).first())
        result.append({
            'id': d['id'], 'exam_date': d['exam_date'],
            'start_time': d['start_time'], 'end_time': d['end_time'],
            'available_seats': d['capacity'] - d['booked'], 'is_open': d['is_open'],
            'booking_id': mine.id if mine else None,
            'evaluated': bool(mine and mine.status == 'Completed')
        })
    return jsonify(result)


@bookings.route('/student/slots/<int:slot_id>/book', methods=['POST'])
@role_required('Student')
def book_slot(slot_id):
    student = current_student()
    slot = db.session.get(ExamSlot, slot_id)
    if not slot or slot.status != 'Active':
        return jsonify({'error': 'Slot not found'}), 404
    exam = next((e for e in class_exams(student) if e.id == slot.exam_id), None)
    if not exam:
        return jsonify({'error': 'Exam not found'}), 404
    if not slot_is_open(slot, exam):
        return jsonify({'error': 'Booking is closed for this slot'}), 400

    mine = Booking.query.filter(Booking.student_id == student.id, Booking.status.in_(ACTIVE)).all()
    start, end = slot_range(exam, slot.start_time)
    for b in mine:
        other_slot = db.session.get(ExamSlot, b.slot_id)
        other = db.session.get(Exam, other_slot.exam_id)
        if other.id == exam.id:
            return jsonify({'error': 'You have already booked a slot for this exam'}), 400
        if other.exam_date == exam.exam_date:
            other_start, other_end = slot_range(other, other_slot.start_time)
            if start < other_end and other_start < end:
                return jsonify({'error': 'This slot clashes with another booking of yours'}), 400

    # take a seat only if one is left
    taken = (ExamSlot.query.filter(ExamSlot.id == slot.id, ExamSlot.available_seats > 0)
             .update({'available_seats': ExamSlot.available_seats - 1}))
    if not taken:
        db.session.rollback()
        return jsonify({'error': 'This slot is full'}), 400

    db.session.add(Booking(student_id=student.id, slot_id=slot.id))
    db.session.commit()
    cache.slot_changed(slot.id)
    cache.bookings_changed()
    return jsonify({'message': 'Slot booked'}), 201


@bookings.route('/student/bookings/<int:id>/cancel', methods=['POST'])
@role_required('Student')
def cancel_booking(id):
    student = current_student()
    booking = db.session.get(Booking, id)
    if not booking or booking.student_id != student.id:
        return jsonify({'error': 'Booking not found'}), 404
    if booking.status == 'Completed':
        return jsonify({'error': 'This booking is already evaluated'}), 400
    if booking.status != 'Booked':
        return jsonify({'error': 'Booking not found'}), 404

    slot = db.session.get(ExamSlot, booking.slot_id)
    if not slot_is_open(slot, db.session.get(Exam, slot.exam_id)):
        return jsonify({'error': 'Booking is closed for this slot'}), 400

    booking.status = 'Cancelled'
    ExamSlot.query.filter(ExamSlot.id == slot.id).update(
        {'available_seats': ExamSlot.available_seats + 1})
    db.session.commit()
    cache.slot_changed(slot.id)
    cache.bookings_changed()
    return jsonify({'message': 'Booking cancelled'})


@bookings.route('/student/report', methods=['POST'])
@role_required('Student')
def student_report():
    student = current_student()
    if not student.email:
        return jsonify({'error': 'Add your email in Profile first'}), 400
    try:
        send_student_report.apply_async(args=[student.id], retry=False)
    except Exception as error:
        print('Could not queue the student report: ' + str(error))
        return jsonify({'error': 'Could not queue the report. Please try again later'}), 503
    return jsonify({'message': 'Your report will be emailed to ' + student.email})


# ---------- booking lists ----------

def booking_query():
    return (db.session.query(Booking, ExamSlot, Exam, Course, Student, User)
            .join(ExamSlot, Booking.slot_id == ExamSlot.id)
            .join(Exam, ExamSlot.exam_id == Exam.id)
            .join(Course, Exam.course_code == Course.code)
            .join(Student, Booking.student_id == Student.id)
            .join(User, Student.user_id == User.id)
            .filter(Exam.status != 'Removed'))


def booking_dict(b, s, e, c, st, u):
    start, end = slot_range(e, s.start_time)
    return {
        'booking_id': b.id, 'username': u.username, 'student_name': st.name,
        'course_code': c.code, 'course_name': c.name, 'exam_name': e.name,
        'date': e.exam_date.isoformat(),
        'start_time': start.strftime('%H:%M'), 'end_time': end.strftime('%H:%M'),
        'booked_on': b.booking_date.strftime('%Y-%m-%d %H:%M'),
        'status': 'Evaluated' if b.status == 'Completed' else b.status,
        'evaluated': b.status == 'Completed'
    }


def examiner_bookings(examiner):
    return booking_query().filter(Exam.examiner_id == examiner.id, ExamSlot.status == 'Active',
                                  Booking.status.in_(ACTIVE))


@bookings.route('/admin/bookings', methods=['GET'])
@role_required('Admin')
def admin_bookings():
    rows = booking_query().order_by(Exam.exam_date, ExamSlot.start_time).all()
    return jsonify([booking_dict(*row) for row in rows])


@bookings.route('/examiner/bookings/all', methods=['GET'])
@role_required('Examiner')
def examiner_all_bookings():
    rows = (booking_query().filter(Exam.examiner_id == current_examiner().id)
            .order_by(Exam.exam_date, ExamSlot.start_time).all())
    return jsonify([booking_dict(*row) for row in rows])


@bookings.route('/student/bookings', methods=['GET'])
@role_required('Student')
def student_bookings():
    rows = (booking_query().filter(Booking.student_id == current_student().id)
            .order_by(Booking.booking_date.desc()).all())
    return jsonify([booking_dict(*row) for row in rows])


@bookings.route('/examiner/bookings', methods=['GET'])
@role_required('Examiner')
def examiner_booking_list():
    rows = examiner_bookings(current_examiner()).all()
    return jsonify([booking_dict(*row) for row in rows])


# ---------- examiner: evaluation ----------

@bookings.route('/examiner/bookings/<int:id>/evaluation', methods=['GET'])
@role_required('Examiner')
def get_evaluation(id):
    row = examiner_bookings(current_examiner()).filter(Booking.id == id).first()
    if not row:
        return jsonify({'error': 'Booking not found'}), 404
    b, s, exam, course, student, user = row

    given = {}
    marks = Marks.query.filter_by(booking_id=b.id).first()
    if marks:
        given = {rm.rubric_id: rm.marks_obtained
                 for rm in RubricMark.query.filter_by(marks_id=marks.id, status='Active')}

    rubrics = Rubric.query.filter_by(exam_id=exam.id, status='Active').all()
    return jsonify({
        'username': user.username, 'student_name': student.name,
        'course_name': course.name, 'exam_name': exam.name, 'total_marks': exam.marks,
        'remarks': marks.remarks if marks else '',
        'rubrics': [{'id': r.id, 'name': r.name, 'max_marks': r.max_marks,
                     'marks_obtained': given.get(r.id)} for r in rubrics]
    })


@bookings.route('/examiner/bookings/<int:id>/evaluation', methods=['POST'])
@role_required('Examiner')
def save_evaluation(id):
    examiner = current_examiner()
    row = examiner_bookings(examiner).filter(Booking.id == id).first()
    if not row:
        return jsonify({'error': 'Booking not found'}), 404
    booking, s, exam, course, student, user = row

    data = request.get_json() or {}
    entered = data.get('marks') or {}
    values = {}
    for r in Rubric.query.filter_by(exam_id=exam.id, status='Active').all():
        try:
            m = float(entered.get(str(r.id)))
        except (TypeError, ValueError):
            return jsonify({'error': 'Enter marks for ' + r.name}), 400
        if m < 0 or m > r.max_marks:
            return jsonify({'error': r.name + ': marks must be between 0 and ' + str(r.max_marks)}), 400
        values[r.id] = m

    marks = Marks.query.filter_by(booking_id=booking.id).first()
    if not marks:
        marks = Marks(booking_id=booking.id, student_id=student.id, exam_id=exam.id)
        db.session.add(marks)
    marks.marks_secured = round(sum(values.values()), 2)
    marks.total_marks = exam.marks
    marks.remarks = (data.get('remarks') or '').strip()
    marks.evaluated_by = examiner.id
    marks.evaluation_date = datetime.now()
    db.session.flush()

    existing = {rm.rubric_id: rm for rm in RubricMark.query.filter_by(marks_id=marks.id)}
    for rubric_id, m in values.items():
        if rubric_id in existing:
            existing[rubric_id].marks_obtained = m
            existing[rubric_id].status = 'Active'
        else:
            db.session.add(RubricMark(marks_id=marks.id, rubric_id=rubric_id, marks_obtained=m))
    for rubric_id, rm in existing.items():
        if rubric_id not in values:
            rm.status = 'Removed'

    booking.status = 'Completed'
    db.session.commit()
    cache.bookings_changed()

    # mail the score card in the background. Saving marks must not fail if Celery is down
    try:
        send_scorecard.apply_async(args=[marks.id], retry=False)
    except Exception as error:
        print('Could not queue the score card mail: ' + str(error))
    return jsonify({'message': 'Marks saved'})


# ---------- results (student) and evaluations (admin) ----------

def marks_dict(m, e, c):
    parts = (db.session.query(RubricMark, Rubric)
             .join(Rubric, RubricMark.rubric_id == Rubric.id)
             .filter(RubricMark.marks_id == m.id, RubricMark.status == 'Active').all())
    return {
        'id': m.id, 'course_name': c.name, 'exam_name': e.name,
        'total_marks': m.total_marks, 'marks_secured': m.marks_secured, 'remarks': m.remarks,
        'rubrics': [{'name': r.name, 'max_marks': r.max_marks,
                     'marks_obtained': rm.marks_obtained} for rm, r in parts]
    }


@bookings.route('/student/results', methods=['GET'])
@role_required('Student')
def student_results():
    student = current_student()
    rows = (db.session.query(Marks, Exam, Course)
            .join(Exam, Marks.exam_id == Exam.id)
            .join(Course, Exam.course_code == Course.code)
            .filter(Marks.student_id == student.id).all())
    return jsonify([marks_dict(m, e, c) for m, e, c in rows])


@bookings.route('/admin/evaluations', methods=['GET'])
@role_required('Admin')
def admin_evaluations():
    rows = (db.session.query(Marks, Exam, Course, Student, User)
            .join(Exam, Marks.exam_id == Exam.id)
            .join(Course, Exam.course_code == Course.code)
            .join(Student, Marks.student_id == Student.id)
            .join(User, Student.user_id == User.id).all())
    result = []
    for m, e, c, st, u in rows:
        item = marks_dict(m, e, c)
        item['username'] = u.username
        item['student_name'] = st.name
        item['examiner_name'] = db.session.get(Examiner, m.evaluated_by).name
        result.append(item)
    return jsonify(result)


# ---------- analytics (admin) ----------

@bookings.route('/admin/analytics', methods=['GET'])
@role_required('Admin')
def analytics():
    data = cache.get('analytics')
    if data is not None:
        return jsonify(data)

    # popular examinations: active bookings per exam
    popular = (db.session.query(Exam.course_code, Exam.name, func.count(Booking.id))
               .join(ExamSlot, ExamSlot.exam_id == Exam.id)
               .join(Booking, Booking.slot_id == ExamSlot.id)
               .filter(Booking.status.in_(ACTIVE), Exam.status != 'Removed')
               .group_by(Exam.id, Exam.course_code, Exam.name)
               .order_by(func.count(Booking.id).desc()).limit(10).all())

    # examiner workload: evaluated and pending bookings per examiner
    counts = {}
    rows = (db.session.query(Exam.examiner_id, Booking.status, func.count(Booking.id))
            .join(ExamSlot, ExamSlot.exam_id == Exam.id)
            .join(Booking, Booking.slot_id == ExamSlot.id)
            .filter(Booking.status.in_(ACTIVE), Exam.status != 'Removed')
            .group_by(Exam.examiner_id, Booking.status).all())
    for examiner_id, status, count in rows:
        counts[(examiner_id, status)] = count
    examiners = Examiner.query.filter_by(status='Active').all()

    # booking trend: bookings made per day
    day = func.date(Booking.booking_date)
    trend = db.session.query(day, func.count(Booking.id)).group_by(day).order_by(day).all()

    data = {
        'popular': {'labels': [code + ' - ' + name for code, name, c in popular],
                    'values': [c for code, name, c in popular]},
        'workload': {'labels': [e.name for e in examiners],
                     'evaluated': [counts.get((e.id, 'Completed'), 0) for e in examiners],
                     'pending': [counts.get((e.id, 'Booked'), 0) for e in examiners]},
        'trend': {'labels': [d for d, c in trend], 'values': [c for d, c in trend]}
    }
    cache.put('analytics', data, cache.ANALYTICS_TTL)
    return jsonify(data)
