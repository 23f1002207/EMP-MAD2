from models import db


class ExamSlot(db.Model):
    __tablename__ = 'exam_slot'
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam.id'), nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    available_seats = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(10), default='Active')
    booking_status = db.Column(db.String(10), default='Auto')
