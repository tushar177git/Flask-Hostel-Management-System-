import os
from datetime import date
from flask_sqlalchemy import SQLAlchemy

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

db = SQLAlchemy()


class Warden(db.Model):
    __tablename__ = 'accounts_warden'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    username = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(100), nullable=False)
    photo = db.Column(db.String(255), nullable=True)

    def __str__(self):
        return self.name


class Room(db.Model):
    __tablename__ = 'rooms_room'

    id = db.Column(db.Integer, primary_key=True)
    room_number = db.Column(db.String(20), nullable=False)
    room_type = db.Column(db.String(50), nullable=False)
    floor = db.Column(db.Integer, nullable=False)
    total_beds = db.Column(db.Integer, nullable=False)
    available_beds = db.Column(db.Integer, nullable=False)
    rent = db.Column(db.Integer, nullable=False)
    room_image = db.Column(db.String(255), nullable=True)

    students = db.relationship('Student', back_populates='room', lazy='select')

    def __str__(self):
        return self.room_number


class Student(db.Model):
    __tablename__ = 'students_student'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    address = db.Column(db.Text, nullable=False)
    college = db.Column(db.String(100), nullable=False)
    course = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(100), nullable=True)
    password = db.Column(db.String(100), nullable=True)
    photo = db.Column(db.String(255), nullable=True)
    id_proof = db.Column(db.String(255), nullable=True)
    joining_date = db.Column(db.Date, nullable=True)
    room_id = db.Column(db.Integer, db.ForeignKey('rooms_room.id'), nullable=True)

    room = db.relationship('Room', back_populates='students', lazy='joined')
    fees = db.relationship('Fee', back_populates='student', lazy='select')
    complaints = db.relationship('Complaint', back_populates='student', lazy='select')

    def __str__(self):
        return self.name


class Fee(db.Model):
    __tablename__ = 'fees_fee'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students_student.id'), nullable=False)
    month = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Pending')
    payment_date = db.Column(db.Date, nullable=True)

    student = db.relationship('Student', back_populates='fees', lazy='joined')

    def __str__(self):
        return self.student.name if self.student else ''


class Complaint(db.Model):
    __tablename__ = 'complaints_complaint'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students_student.id'), nullable=False)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Pending')
    date = db.Column(db.Date, nullable=False, default=date.today)

    student = db.relationship('Student', back_populates='complaints', lazy='joined')

    def __str__(self):
        return self.title


class Notice(db.Model):
    __tablename__ = 'notice_notice'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    date = db.Column(db.Date, nullable=False, default=date.today)

    def __str__(self):
        return self.title
