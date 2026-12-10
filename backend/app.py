import os
from flask import Flask
from sqlalchemy import event
from sqlalchemy.engine import Engine
from werkzeug.security import generate_password_hash
from models import db
from models.user import User
from models.admin import Admin
from models.student import Student
from models.examiner import Examiner
from models.course import Course
from models.exam import Exam
from models.rubric import Rubric
from models.slot import ExamSlot
from models.booking import Booking
from models.marks import Marks
from models.rubric_mark import RubricMark
from routes.auth import auth
from routes.admin import admin
from routes.profile import profile
from routes.exams import exams
from routes.slots import slots
from routes.bookings import bookings

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, '..', 'frontend')


@event.listens_for(Engine, 'connect')
def set_foreign_keys(connection, record):
    connection.execute('PRAGMA foreign_keys=ON')


app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
app.config['SECRET_KEY'] = 'change-this-secret'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///emp.db'

db.init_app(app)
app.register_blueprint(auth)
app.register_blueprint(admin)
app.register_blueprint(profile)
app.register_blueprint(exams)
app.register_blueprint(slots)
app.register_blueprint(bookings)


@app.route('/')
def index():
    return app.send_static_file('index.html')


with app.app_context():
    db.create_all()
    if not User.query.filter_by(role='Admin').first():
        user = User(username='A1', password_hash=generate_password_hash('A1'), role='Admin')
        db.session.add(user)
        db.session.flush()
        db.session.add(Admin(user_id=user.id, name='Admin'))
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)
