from models import db


class RubricMark(db.Model):
    __tablename__ = 'rubric_mark'
    id = db.Column(db.Integer, primary_key=True)
    marks_id = db.Column(db.Integer, db.ForeignKey('marks.id'), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey('rubric.id'), nullable=False)
    marks_obtained = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(10), default='Active')
