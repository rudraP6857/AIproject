import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Table 1: Student Register - stores student information
class Student(db.Model):
    __tablename__ = 'register'
    id = db.Column(db.Integer, primary_key=True)
    roll_no = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    face_encoding = db.Column(db.PickleType, nullable=False)

# Table 2: Attendance Schedule - stores class/session details
class AttendanceSchedule(db.Model):
    __tablename__ = 'attendance_schedule'
    id = db.Column(db.Integer, primary_key=True)
    subject_name = db.Column(db.String(100), nullable=False)
    roll_no = db.Column(db.String(20), nullable=False)  # Class/Batch Roll No
    faculty_name = db.Column(db.String(100), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    # Relationship to AttendanceLog
    attendance_logs = db.relationship('AttendanceLog', backref='schedule', lazy=True, cascade='all, delete-orphan')

# Table 3: Attendance Log - stores student attendance records
class AttendanceLog(db.Model):
    __tablename__ = 'attendance_log'
    id = db.Column(db.Integer, primary_key=True)
    student_roll_no = db.Column(db.String(20), db.ForeignKey('register.roll_no'), nullable=False)
    schedule_id = db.Column(db.Integer, db.ForeignKey('attendance_schedule.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False)  # 'Present' or 'Absent'
    timestamp = db.Column(db.DateTime, default=datetime.now)
    
    # Relationship to Student
    student = db.relationship('Student', backref='attendance_records')

def init_db():
    with app.app_context():
        db.create_all()
        print("✓ Database tables created successfully!")

if __name__ == "__main__":
    init_db()