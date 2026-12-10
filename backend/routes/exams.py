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
from routes.auth import role_required, get_user

exams = Blueprint('exams', __name__, url_prefix='/api')

EXAM_TYPES = ['Viva', 'Practical', 'Project Demo', 'Assessment']


def dept_matches(code, dept):
    code = code.upper()
    dept = (dept or '').upper()
    if not dept:
        return False
    if dept in code:
        return True
    if dept == 'SCI':
        return any(s in code for s in ('CHE', 'PHY', 'BIO'))
    return False


def parse_date(value):
    try:
        return datetime.strptime(value, '%Y-%m-%d').date()
    except (TypeError, ValueError):
        return None


def build_exam(exam):
    course = db.session.get(Course, exam.course_code)
    examiner = db.session.get(Examiner, exam.examiner_id)
    return {
        'id': exam.id,
        'course_code': exam.course_code,
        'course_name': course.name,
        'class_name': course.class_name,
        'name': exam.name,
        'type': exam.type,
        'duration': exam.duration,
        'marks': exam.marks,
        'examiner_id': exam.examiner_id,
        'examiner_name': examiner.name,
        'slot_creation_date': exam.slot_creation_date.isoformat(),
        'booking_start_date': exam.booking_start_date.isoformat(),
        'booking_end_date': exam.booking_end_date.isoformat(),
        'exam_date': exam.exam_date.isoformat(),
        'instructions': exam.instructions
    }


def build_rubrics(exam_id):
    rubrics = Rubric.query.filter_by(exam_id=exam_id, status='Active').all()
    return [{'id': r.id, 'name': r.name, 'max_marks': r.max_marks,
             'weightage': r.weightage, 'description': r.description} for r in rubrics]


def exam_dicts(exams):
    # exam details and rubrics are cached separately, each with its own expiry
    details = cache.get_many(['exam:%d' % e.id for e in exams])
    rubrics = cache.get_many(['rubrics:%d' % e.id for e in exams])
    result = []
    for exam, detail, rubric in zip(exams, details, rubrics):
        if detail is None:
            detail = build_exam(exam)
            cache.put('exam:%d' % exam.id, detail, cache.EXAM_TTL)
        if rubric is None:
            rubric = build_rubrics(exam.id)
            cache.put('rubrics:%d' % exam.id, rubric, cache.RUBRIC_TTL)
        result.append(dict(detail, rubrics=rubric))
    return result


def read_exam(data, course_code):
    name = (data.get('name') or '').strip()
    exam_type = data.get('type')
    if not name:
        return None, 'Exam name is required'
    if exam_type not in EXAM_TYPES:
        return None, 'Select a valid exam type'

    try:
        duration = int(data.get('duration'))
        marks = int(data.get('marks'))
    except (TypeError, ValueError):
        return None, 'Duration and marks must be numbers'
    if duration <= 0 or marks <= 0:
        return None, 'Duration and marks must be above 0'

    creation = parse_date(data.get('slot_creation_date'))
    start = parse_date(data.get('booking_start_date'))
    end = parse_date(data.get('booking_end_date'))
    exam_date = parse_date(data.get('exam_date'))
    if not (creation and start and end and exam_date):
        return None, 'All dates are required'
    if creation > start:
        return None, 'Slot creation date must be on or before booking start date'
    if start > end:
        return None, 'Booking start date must be on or before booking end date'
    if end > exam_date:
        return None, 'Booking end date must be on or before exam date'

    try:
        examiner = db.session.get(Examiner, int(data.get('examiner_id')))
    except (TypeError, ValueError):
        examiner = None
    if not examiner or examiner.status != 'Active' or not dept_matches(course_code, examiner.department):
        return None, 'Select an examiner from the course department'

    rubrics = []
    total_marks = 0
    for r in data.get('rubrics') or []:
        rname = (r.get('name') or '').strip()
        try:
            max_marks = float(r.get('max_marks'))
        except (TypeError, ValueError):
            return None, 'Rubric marks must be numbers'
        if not rname or max_marks <= 0:
            return None, 'Each rubric needs a name and marks above 0'
        rubrics.append({'id': r.get('id'), 'name': rname, 'max_marks': max_marks,
                        'weightage': round(max_marks / marks * 100, 2),
                        'description': (r.get('description') or '').strip()})
        total_marks += max_marks

    if not rubrics:
        return None, 'Add at least one rubric'
    if round(total_marks, 2) != marks:
        return None, 'Total rubric marks must equal the exam marks (100%)'

    return {
        'name': name, 'type': exam_type, 'duration': duration, 'marks': marks,
        'examiner_id': examiner.id, 'slot_creation_date': creation,
        'booking_start_date': start, 'booking_end_date': end, 'exam_date': exam_date,
        'instructions': (data.get('instructions') or '').strip(),
        'rubrics': rubrics
    }, None


def save_rubrics(exam, rubrics):
    existing = {r.id: r for r in Rubric.query.filter_by(exam_id=exam.id, status='Active')}
    keep = set()
    for r in rubrics:
        if r['id'] in existing:
            rubric = existing[r['id']]
            rubric.name = r['name']
            rubric.max_marks = r['max_marks']
            rubric.weightage = r['weightage']
            rubric.description = r['description']
            keep.add(r['id'])
        else:
            db.session.add(Rubric(exam_id=exam.id, name=r['name'], max_marks=r['max_marks'],
                                  weightage=r['weightage'], description=r['description']))
    for rid, rubric in existing.items():
        if rid not in keep:
            rubric.status = 'Removed'


# ---------- courses (admin) ----------

@exams.route('/admin/courses', methods=['GET'])
@role_required('Admin')
def list_courses():
    courses = Course.query.filter_by(status='Current').all()
    return jsonify([{'code': c.code, 'name': c.name, 'class_name': c.class_name,
                     'description': c.description} for c in courses])


@exams.route('/admin/courses', methods=['POST'])
@role_required('Admin')
def add_course():
    data = request.get_json()
    code = (data.get('code') or '').strip().upper()
    name = (data.get('name') or '').strip()
    class_name = (data.get('class_name') or '').strip()
    if not code or not name or not class_name:
        return jsonify({'error': 'Course ID, name and class are required'}), 400
    if db.session.get(Course, code):
        return jsonify({'error': 'Course ID already exists'}), 400

    db.session.add(Course(code=code, name=name, class_name=class_name,
                          description=(data.get('description') or '').strip()))
    db.session.commit()
    return jsonify({'message': 'Course added'}), 201


@exams.route('/admin/courses/<code>', methods=['PUT'])
@role_required('Admin')
def update_course(code):
    course = db.session.get(Course, code.upper())
    if not course or course.status != 'Current':
        return jsonify({'error': 'Course not found'}), 404

    data = request.get_json()
    name = (data.get('name') or '').strip()
    class_name = (data.get('class_name') or '').strip()
    if not name or not class_name:
        return jsonify({'error': 'Course name and class are required'}), 400

    course.name = name
    course.class_name = class_name
    course.description = (data.get('description') or '').strip()
    db.session.commit()
    cache.names_changed()
    return jsonify({'message': 'Course updated'})


@exams.route('/admin/courses/<code>', methods=['DELETE'])
@role_required('Admin')
def delete_course(code):
    course = db.session.get(Course, code.upper())
    if not course:
        return jsonify({'error': 'Course not found'}), 404
    if Exam.query.filter(Exam.course_code == course.code, Exam.status != 'Removed').count() > 0:
        return jsonify({'error': 'Delete the exams of this course first'}), 400

    course.status = 'Removed'
    db.session.commit()
    return jsonify({'message': 'Course deleted'})


@exams.route('/admin/courses/<code>/examiners', methods=['GET'])
@role_required('Admin')
def course_examiners(code):
    rows = (db.session.query(Examiner, User)
            .join(User, Examiner.user_id == User.id)
            .filter(Examiner.status == 'Active').all())
    return jsonify([{'id': e.id, 'username': u.username, 'name': e.name, 'department': e.department}
                    for e, u in rows if dept_matches(code, e.department)])


# ---------- exams (admin) ----------

@exams.route('/admin/exams', methods=['GET'])
@role_required('Admin')
def list_exams():
    rows = Exam.query.filter(Exam.status != 'Removed').all()
    return jsonify(exam_dicts(rows))


@exams.route('/admin/exams', methods=['POST'])
@role_required('Admin')
def add_exam():
    data = request.get_json()
    course = db.session.get(Course, (data.get('course_code') or '').upper())
    if not course or course.status != 'Current':
        return jsonify({'error': 'Select a valid course'}), 400

    clean, error = read_exam(data, course.code)
    if error:
        return jsonify({'error': error}), 400

    rubrics = clean.pop('rubrics')
    exam = Exam(course_code=course.code, **clean)
    db.session.add(exam)
    db.session.flush()
    save_rubrics(exam, rubrics)
    db.session.commit()
    return jsonify({'message': 'Exam added'}), 201


@exams.route('/admin/exams/<int:id>', methods=['PUT'])
@role_required('Admin')
def update_exam(id):
    exam = db.session.get(Exam, id)
    if not exam or exam.status == 'Removed':
        return jsonify({'error': 'Exam not found'}), 404

    clean, error = read_exam(request.get_json(), exam.course_code)
    if error:
        return jsonify({'error': error}), 400

    rubrics = clean.pop('rubrics')
    for key, value in clean.items():
        setattr(exam, key, value)
    save_rubrics(exam, rubrics)
    db.session.commit()
    cache.exam_changed(exam.id)
    return jsonify({'message': 'Exam updated'})


@exams.route('/admin/exams/<int:id>', methods=['DELETE'])
@role_required('Admin')
def delete_exam(id):
    exam = db.session.get(Exam, id)
    if not exam:
        return jsonify({'error': 'Exam not found'}), 404
    exam.status = 'Removed'
    db.session.commit()
    cache.exam_changed(exam.id)
    return jsonify({'message': 'Exam deleted'})


# ---------- exams (examiner and student) ----------

@exams.route('/examiner/exams', methods=['GET'])
@role_required('Examiner')
def examiner_exams():
    examiner = Examiner.query.filter_by(user_id=get_user().id).first()
    rows = Exam.query.filter(Exam.examiner_id == examiner.id, Exam.status != 'Removed').all()
    return jsonify(exam_dicts(rows))


def class_exams(student):
    return (Exam.query.join(Course, Exam.course_code == Course.code)
            .filter(func.lower(Course.class_name) == (student.class_name or '').lower(),
                    Exam.status != 'Removed').all())


@exams.route('/student/exams', methods=['GET'])
@role_required('Student')
def student_exams():
    student = Student.query.filter_by(user_id=get_user().id).first()
    return jsonify(exam_dicts(class_exams(student)))
