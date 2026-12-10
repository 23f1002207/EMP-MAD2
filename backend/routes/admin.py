from flask import Blueprint, request, session, jsonify
from werkzeug.security import generate_password_hash
import cache
from models import db
from models.user import User
from models.admin import Admin
from models.examiner import Examiner
from models.student import Student
from routes.auth import role_required, get_user, check_email

admin = Blueprint('admin', __name__, url_prefix='/api/admin')


# ---------- admins ----------

@admin.route('/admins', methods=['POST'])
@role_required('Admin')
def add_admin():
    data = request.get_json()
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Name is required'}), 400
    email = data.get('email', '').strip()
    if check_email(email):
        return jsonify({'error': check_email(email)}), 400

    username = 'A' + str(Admin.query.count() + 1)

    user = User(username=username, password_hash=generate_password_hash(username), role='Admin')
    db.session.add(user)
    db.session.flush()
    db.session.add(Admin(user_id=user.id, name=name, contact=data.get('contact', '').strip(),
                         email=email))

    # only one admin at a time: the current admin becomes Inactive
    current = get_user()
    Admin.query.filter_by(user_id=current.id).first().status = 'Inactive'
    current.status = 'Inactive'

    db.session.commit()
    session.clear()
    return jsonify({'username': username, 'password': username}), 201


# ---------- examiners ----------

@admin.route('/examiners', methods=['GET'])
@role_required('Admin')
def list_examiners():
    rows = (db.session.query(Examiner, User)
            .join(User, Examiner.user_id == User.id)
            .filter(Examiner.status == 'Active').all())
    return jsonify([{
        'id': e.id, 'username': u.username, 'name': e.name,
        'contact_no': e.contact_no, 'department': e.department, 'email': e.email
    } for e, u in rows])


@admin.route('/examiners', methods=['POST'])
@role_required('Admin')
def add_examiner():
    data = request.get_json()
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Name is required'}), 400
    email = data.get('email', '').strip()
    if check_email(email):
        return jsonify({'error': check_email(email)}), 400

    username = 'E' + str(Examiner.query.count() + 1)

    user = User(username=username, password_hash=generate_password_hash(username), role='Examiner')
    db.session.add(user)
    db.session.flush()

    examiner = Examiner(user_id=user.id, name=name,
                        contact_no=data.get('contact_no', '').strip(),
                        department=data.get('department', '').strip().upper(),
                        email=email)
    db.session.add(examiner)
    db.session.commit()
    cache.delete('analytics')

    return jsonify({'username': username, 'password': username}), 201


@admin.route('/examiners/<int:id>', methods=['PUT'])
@role_required('Admin')
def update_examiner(id):
    examiner = db.session.get(Examiner, id)
    if not examiner or examiner.status != 'Active':
        return jsonify({'error': 'Examiner not found'}), 404

    data = request.get_json()
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Name is required'}), 400
    email = data.get('email', '').strip()
    if check_email(email):
        return jsonify({'error': check_email(email)}), 400

    examiner.name = name
    examiner.contact_no = data.get('contact_no', '').strip()
    examiner.department = data.get('department', '').strip().upper()
    examiner.email = email
    db.session.commit()
    cache.names_changed()
    return jsonify({'message': 'Examiner updated'})


@admin.route('/examiners/<int:id>', methods=['DELETE'])
@role_required('Admin')
def delete_examiner(id):
    examiner = db.session.get(Examiner, id)
    if not examiner:
        return jsonify({'error': 'Examiner not found'}), 404
    examiner.status = 'Inactive'
    db.session.get(User, examiner.user_id).status = 'Inactive'
    db.session.commit()
    cache.delete('analytics')
    return jsonify({'message': 'Examiner deleted'})


# ---------- students ----------

@admin.route('/students', methods=['GET'])
@role_required('Admin')
def list_students():
    rows = (db.session.query(Student, User)
            .join(User, Student.user_id == User.id)
            .filter(Student.status == 'Active').all())
    return jsonify([{
        'id': s.id, 'username': u.username, 'name': s.name, 'class_name': s.class_name,
        'section': s.section, 'academic_year': s.academic_year, 'phone_no': s.phone_no, 'email': s.email
    } for s, u in rows])


@admin.route('/students/<int:id>', methods=['PUT'])
@role_required('Admin')
def update_student(id):
    student = db.session.get(Student, id)
    if not student or student.status != 'Active':
        return jsonify({'error': 'Student not found'}), 404

    data = request.get_json()
    name = data.get('name', '').strip()
    class_name = data.get('class_name', '').strip()
    phone_no = data.get('phone_no', '').strip()
    email = data.get('email', '').strip()
    if not name or not class_name:
        return jsonify({'error': 'Name and class are required'}), 400
    if phone_no and (not phone_no.isdigit() or len(phone_no) != 10):
        return jsonify({'error': 'Phone number must be 10 digits'}), 400
    if check_email(email):
        return jsonify({'error': check_email(email)}), 400

    student.name = name
    student.class_name = class_name
    student.section = data.get('section', '').strip()
    student.academic_year = data.get('academic_year', '').strip()
    student.phone_no = phone_no
    student.email = email
    db.session.commit()
    return jsonify({'message': 'Student updated'})


@admin.route('/students/<int:id>', methods=['DELETE'])
@role_required('Admin')
def delete_student(id):
    student = db.session.get(Student, id)
    if not student:
        return jsonify({'error': 'Student not found'}), 404
    student.status = 'Inactive'
    db.session.get(User, student.user_id).status = 'Inactive'
    db.session.commit()
    return jsonify({'message': 'Student deleted'})
