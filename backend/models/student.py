from models import db


class Student(db.Model):
    __tablename__ = 'student'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    class_name = db.Column(db.String(50))
    section = db.Column(db.String(20))
    academic_year = db.Column(db.String(20))
    phone_no = db.Column(db.String(10))
    email = db.Column(db.String(120))
    status = db.Column(db.String(10), default='Active')
