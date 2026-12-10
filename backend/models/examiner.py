from models import db


class Examiner(db.Model):
    __tablename__ = 'examiner'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    contact_no = db.Column(db.String(30))
    email = db.Column(db.String(120))
    department = db.Column(db.String(100))
    status = db.Column(db.String(10), default='Active')
