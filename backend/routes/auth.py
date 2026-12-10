from functools import wraps
from flask import Blueprint, request, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from models import db
from models.user import User
from models.student import Student

auth = Blueprint('auth', __name__, url_prefix='/api')


def check_email(email):
    if email and (' ' in email or '@' not in email or '.' not in email.split('@')[-1]):
        return 'Enter a valid email address'
    return None


def get_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    user = db.session.get(User, user_id)
    if not user or user.status != 'Active':
        return None
    return user


def role_required(role):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user = get_user()
            if not user or user.role != role:
                return jsonify({'error': 'Not allowed'}), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator


@auth.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(username=data.get('username')).first()

    if not user or not check_password_hash(user.password_hash, data.get('password', '')):
        return jsonify({'error': 'Invalid username or password'}), 401
    if user.status != 'Active':
        return jsonify({'error': 'Account is inactive'}), 403

    session['user_id'] = user.id
    session['role'] = user.role
    return jsonify({'username': user.username, 'role': user.role})


@auth.route('/register', methods=['POST'])
def register():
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

    username = 'S' + str(Student.query.count() + 1)

    user = User(username=username, password_hash=generate_password_hash(username), role='Student')
    db.session.add(user)
    db.session.flush()

    student = Student(user_id=user.id, name=name, class_name=class_name,
                      section=data.get('section'), academic_year=data.get('academic_year'),
                      phone_no=phone_no, email=email)
    db.session.add(student)
    db.session.commit()

    session['user_id'] = user.id
    session['role'] = user.role
    return jsonify({'username': username, 'role': 'Student'}), 201


@auth.route('/change-password', methods=['POST'])
def change_password():
    user = get_user()
    if not user:
        return jsonify({'error': 'Not allowed'}), 403

    data = request.get_json()
    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')
    confirm_password = data.get('confirm_password', '')

    if not check_password_hash(user.password_hash, old_password):
        return jsonify({'error': 'Current password is wrong'}), 400
    if not new_password:
        return jsonify({'error': 'New password is required'}), 400
    if new_password != confirm_password:
        return jsonify({'error': 'New passwords do not match'}), 400

    user.password_hash = generate_password_hash(new_password)
    db.session.commit()
    return jsonify({'message': 'Password changed'})


@auth.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out'})
