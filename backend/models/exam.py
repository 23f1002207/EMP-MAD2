from models import db


class Exam(db.Model):
    __tablename__ = 'exam'
    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), db.ForeignKey('course.code'), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    type = db.Column(db.String(20), nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    marks = db.Column(db.Integer, nullable=False)
    slot_creation_date = db.Column(db.Date, nullable=False)
    booking_start_date = db.Column(db.Date, nullable=False)
    booking_end_date = db.Column(db.Date, nullable=False)
    exam_date = db.Column(db.Date, nullable=False)
    instructions = db.Column(db.Text)
    status = db.Column(db.String(20), default='Not Completed')
