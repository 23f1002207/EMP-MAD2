from datetime import datetime, timedelta, date
from flask import Blueprint, request, jsonify
import cache
from models import db
from models.exam import Exam
from models.examiner import Examiner
from models.slot import ExamSlot
from models.booking import Booking
from routes.auth import get_user

slots = Blueprint('slots', __name__, url_prefix='/api')


def slot_range(exam, start_time):
    start = datetime.combine(exam.exam_date, start_time)
    return start, start + timedelta(minutes=exam.duration)


def slot_is_open(slot, exam):
    # admin's open/close wins. Otherwise the exam's booking dates decide.
    if slot.booking_status == 'Open':
        return True
    if slot.booking_status == 'Closed':
        return False
    return exam.booking_start_date <= date.today() <= exam.booking_end_date


def parse_time(value):
    try:
        return datetime.strptime(value, '%H:%M').time()
    except (TypeError, ValueError):
        return None


def slot_user():
    # returns (user, examiner). examiner is None for admin. user is None if not allowed.
    user = get_user()
    if not user or user.role not in ('Admin', 'Examiner'):
        return None, None
    examiner = None
    if user.role == 'Examiner':
        examiner = Examiner.query.filter_by(user_id=user.id).first()
    return user, examiner


def can_manage(exam, examiner):
    return examiner is None or exam.examiner_id == examiner.id


def build_slot(slot):
    exam = db.session.get(Exam, slot.exam_id)
    examiner = db.session.get(Examiner, exam.examiner_id)
    start, end = slot_range(exam, slot.start_time)
    return {
        'id': slot.id, 'exam_id': exam.id, 'course_code': exam.course_code,
        'exam_name': exam.name, 'examiner_name': examiner.name,
        'exam_date': exam.exam_date.isoformat(),
        'start_time': start.strftime('%H:%M'), 'end_time': end.strftime('%H:%M'),
        'capacity': slot.capacity, 'booked': slot.capacity - slot.available_seats,
        'is_open': slot_is_open(slot, exam)
    }


def slot_dicts(slots):
    cached = cache.get_many(['slot:%d' % s.id for s in slots])
    result = []
    for slot, data in zip(slots, cached):
        if data is None:
            data = build_slot(slot)
            cache.put('slot:%d' % slot.id, data, cache.SCHEDULE_TTL)
        result.append(data)
    return result


def check_slot(exam, start_time, slot_id=None):
    start, end = slot_range(exam, start_time)
    if end.date() != exam.exam_date:
        return 'Slot must finish on the exam date'

    others = (ExamSlot.query.join(Exam, ExamSlot.exam_id == Exam.id)
              .filter(Exam.examiner_id == exam.examiner_id,
                      Exam.exam_date == exam.exam_date,
                      Exam.status != 'Removed',
                      ExamSlot.status == 'Active').all())
    for other in others:
        if other.id == slot_id:
            continue
        other_start, other_end = slot_range(db.session.get(Exam, other.exam_id), other.start_time)
        if start < other_end and other_start < end:
            return 'This time overlaps another slot of the same examiner'
    return None


def read_capacity(data):
    try:
        capacity = int(data.get('capacity'))
    except (TypeError, ValueError):
        return None
    return capacity if capacity > 0 else None


@slots.route('/slots', methods=['GET'])
def list_slots():
    user, examiner = slot_user()
    if not user:
        return jsonify({'error': 'Not allowed'}), 403

    query = (ExamSlot.query.join(Exam, ExamSlot.exam_id == Exam.id)
             .filter(ExamSlot.status == 'Active', Exam.status != 'Removed'))
    if examiner:
        query = query.filter(Exam.examiner_id == examiner.id)
    rows = query.order_by(Exam.exam_date, ExamSlot.start_time).all()
    return jsonify(slot_dicts(rows))


@slots.route('/slots/exams', methods=['GET'])
def slot_exams():
    user, examiner = slot_user()
    if not user:
        return jsonify({'error': 'Not allowed'}), 403

    query = Exam.query.filter(Exam.status != 'Removed')
    if examiner:
        query = query.filter(Exam.examiner_id == examiner.id)
    return jsonify([{'id': e.id, 'course_code': e.course_code, 'name': e.name,
                     'exam_date': e.exam_date.isoformat(), 'duration': e.duration}
                    for e in query.all()])


@slots.route('/slots', methods=['POST'])
def add_slot():
    user, examiner = slot_user()
    if not user:
        return jsonify({'error': 'Not allowed'}), 403

    data = request.get_json()
    try:
        exam = db.session.get(Exam, int(data.get('exam_id')))
    except (TypeError, ValueError):
        exam = None
    if not exam or exam.status == 'Removed' or not can_manage(exam, examiner):
        return jsonify({'error': 'Select a valid exam'}), 400

    start_time = parse_time(data.get('start_time'))
    capacity = read_capacity(data)
    if not start_time:
        return jsonify({'error': 'Start time is required'}), 400
    if not capacity:
        return jsonify({'error': 'Capacity must be a number above 0'}), 400

    error = check_slot(exam, start_time)
    if error:
        return jsonify({'error': error}), 400

    db.session.add(ExamSlot(exam_id=exam.id, start_time=start_time,
                            capacity=capacity, available_seats=capacity))
    db.session.commit()
    return jsonify({'message': 'Slot added'}), 201


@slots.route('/slots/<int:id>', methods=['PUT'])
def update_slot(id):
    user, examiner = slot_user()
    if not user:
        return jsonify({'error': 'Not allowed'}), 403

    slot = db.session.get(ExamSlot, id)
    exam = db.session.get(Exam, slot.exam_id) if slot else None
    if not slot or slot.status != 'Active' or exam.status == 'Removed' or not can_manage(exam, examiner):
        return jsonify({'error': 'Slot not found'}), 404

    data = request.get_json()
    start_time = parse_time(data.get('start_time'))
    capacity = read_capacity(data)
    if not start_time:
        return jsonify({'error': 'Start time is required'}), 400
    if not capacity:
        return jsonify({'error': 'Capacity must be a number above 0'}), 400

    booked = slot.capacity - slot.available_seats
    if capacity < booked:
        return jsonify({'error': 'Capacity cannot be less than the ' + str(booked) + ' already booked'}), 400

    error = check_slot(exam, start_time, slot.id)
    if error:
        return jsonify({'error': error}), 400

    slot.start_time = start_time
    slot.capacity = capacity
    slot.available_seats = capacity - booked
    db.session.commit()
    cache.slot_changed(slot.id)
    return jsonify({'message': 'Slot updated'})


@slots.route('/slots/<int:id>', methods=['DELETE'])
def delete_slot(id):
    user, examiner = slot_user()
    if not user:
        return jsonify({'error': 'Not allowed'}), 403

    slot = db.session.get(ExamSlot, id)
    exam = db.session.get(Exam, slot.exam_id) if slot else None
    if not slot or slot.status != 'Active' or not can_manage(exam, examiner):
        return jsonify({'error': 'Slot not found'}), 404

    bookings = Booking.query.filter_by(slot_id=slot.id).all()
    if any(b.status == 'Completed' for b in bookings):
        return jsonify({'error': 'This slot has evaluated students and cannot be deleted'}), 400

    for b in bookings:
        if b.status == 'Booked':
            b.status = 'Cancelled'
    slot.status = 'Cancelled'
    db.session.commit()
    cache.slot_changed(slot.id)
    cache.bookings_changed()
    return jsonify({'message': 'Slot deleted and its bookings cancelled'})


@slots.route('/slots/<int:id>/toggle', methods=['POST'])
def toggle_slot(id):
    user, examiner = slot_user()
    if not user or user.role != 'Admin':
        return jsonify({'error': 'Not allowed'}), 403

    slot = db.session.get(ExamSlot, id)
    exam = db.session.get(Exam, slot.exam_id) if slot else None
    if not slot or slot.status != 'Active' or exam.status == 'Removed':
        return jsonify({'error': 'Slot not found'}), 404

    if slot_is_open(slot, exam):
        slot.booking_status = 'Closed'
        message = 'Slot closed'
    else:
        slot.booking_status = 'Open'
        message = 'Slot opened'
    db.session.commit()
    cache.slot_changed(slot.id)
    return jsonify({'message': message})
