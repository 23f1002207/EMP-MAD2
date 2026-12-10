from flask import Blueprint, request, jsonify
import cache
from models import db
from models.admin import Admin
from models.examiner import Examiner
from models.student import Student
from routes.auth import get_user, check_email

profile = Blueprint('profile', __name__, url_prefix='/api')


def get_profile(user):
    if user.role == 'Admin':
        return Admin.query.filter_by(user_id=user.id).first()
    if user.role == 'Student':
        return Student.query.filter_by(user_id=user.id).first()
    return Examiner.query.filter_by(user_id=user.id).first()


@profile.route('/profile', methods=['GET'])
def view_profile():
    user = get_user()
    if not user:
        return jsonify({'error': 'Not allowed'}), 403
    p = get_profile(user)

    result = {'username': user.username, 'role': user.role, 'name': p.name, 'email': p.email}
    if user.role == 'Admin':
        result['contact'] = p.contact
    elif user.role == 'Student':
        result.update({'class_name': p.class_name, 'section': p.section,
                       'academic_year': p.academic_year, 'phone_no': p.phone_no})
    else:
        result.update({'contact_no': p.contact_no, 'department': p.department})
    return jsonify(result)


@profile.route('/profile', methods=['PUT'])
def edit_profile():
    user = get_user()
    if not user:
        return jsonify({'error': 'Not allowed'}), 403
    p = get_profile(user)

    data = request.get_json()
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Name is required'}), 400
    email = data.get('email', '').strip()
    if check_email(email):
        return jsonify({'error': check_email(email)}), 400

    if user.role == 'Admin':
        p.contact = data.get('contact', '').strip()
    elif user.role == 'Student':
        class_name = data.get('class_name', '').strip()
        phone_no = data.get('phone_no', '').strip()
        if not class_name:
            return jsonify({'error': 'Class is required'}), 400
        if phone_no and (not phone_no.isdigit() or len(phone_no) != 10):
            return jsonify({'error': 'Phone number must be 10 digits'}), 400
        p.class_name = class_name
        p.section = data.get('section', '').strip()
        p.academic_year = data.get('academic_year', '').strip()
        p.phone_no = phone_no
    else:
        p.contact_no = data.get('contact_no', '').strip()
        p.department = data.get('department', '').strip().upper()

    p.name = name
    p.email = email
    db.session.commit()
    if user.role == 'Examiner':
        cache.names_changed()
    return jsonify({'message': 'Profile saved'})
