from models import db


class Rubric(db.Model):
    __tablename__ = 'rubric'
    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exam.id'), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    weightage = db.Column(db.Float, nullable=False)
    max_marks = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(10), default='Active')
