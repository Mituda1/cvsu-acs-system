from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False) # 'Student' or 'Officer'
    middle_name = db.Column(db.String(50), nullable=True)
    full_name = db.Column(db.String(150), nullable=True)
    position = db.Column(db.String(100), nullable=True)

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    student_number = db.Column(db.String(50), unique=True, nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=True)
    first_name = db.Column(db.String(80), nullable=True)
    last_name = db.Column(db.String(80), nullable=True)
    year_level = db.Column(db.String(20), nullable=True)
    student_status = db.Column(db.String(20), nullable=True)

class Schedule(db.Model):
    __tablename__ = 'schedules'
    id = db.Column(db.Integer, primary_key=True)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='Available') # Available, Reserved, Unavailable
    officer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

class Appointment(db.Model):
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    schedule_id = db.Column(db.Integer, db.ForeignKey('schedules.id'), nullable=False)
    category = db.Column(db.String(50), nullable=True)
    concern_details = db.Column(db.Text, nullable=True)
    priority = db.Column(db.String(10), default='Medium') # High, Medium, Low
    reschedule_count = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='Pending') # Pending, Approved, Rejected, Completed
    remarks = db.Column(db.Text, nullable=True)
    needs_rescheduling = db.Column(db.Boolean, default=False)

class Announcement(db.Model):
    __tablename__ = 'announcements'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    date_posted = db.Column(db.DateTime, default=datetime.utcnow)
    officer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

class Activity(db.Model):
    __tablename__ = 'activities'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    description = db.Column(db.Text, nullable=True)
    officer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
