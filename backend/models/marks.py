from models import db


class Marks(db.Model):
    __tablename__ = 'marks'
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), unique=True, nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam.id'), nullable=False)
    marks_secured = db.Column(db.Float)
    total_marks = db.Column(db.Float)
    remarks = db.Column(db.Text)
    evaluated_by = db.Column(db.Integer, db.ForeignKey('examiner.id'))
    evaluation_date = db.Column(db.DateTime)
