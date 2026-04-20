# VisiAttend AI - Automated Attendance System

An intelligent face recognition-based attendance system using OpenCV and Flask-SQLAlchemy. This system automates the process of taking attendance by recognizing students' faces during class sessions.

## Features

✨ **Face Recognition** - Automatic student identification using face encoding
✨ **Attendance Logging** - Records attendance with Present/Absent status
✨ **Class Scheduling** - Manage class details (subject, faculty, timing)
✨ **Real-time Monitoring** - Live display of class details and attendance count
✨ **Database Management** - Three-table schema for organized data storage

---

## Prerequisites

Before you begin, ensure you have the following installed:
- **Python 3.8+** ([Download Python](https://www.python.org/downloads/))
- **Git** (optional, for cloning the repo)
- **PostgreSQL** or **MySQL** (for database)

---

## Project Setup

### Step 1: Clone the Repository

```bash
git clone <your-repo-url>
cd visiAttendAi
```

### Step 2: Create Virtual Environment

#### **On Windows (CMD):**
```bash
python -m venv venv
venv\Scripts\activate
```

#### **On Windows (PowerShell):**
```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
```

#### **On macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

You should see `(venv)` prefix in your terminal once activated.

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- Flask
- Flask-SQLAlchemy
- psycopg2-binary (PostgreSQL driver)
- face_recognition
- opencv-python
- numpy
- python-dotenv
- streamlit

### Step 4: Configure Environment Variables

Create a `.env` file in the project root directory:

```bash
# On Windows
copy .env.example .env

# On macOS/Linux
cp .env.example .env
```

Edit `.env` and set your database URL:

```env
DATABASE_URL=postgresql://username:password@localhost:5432/visiattend
# OR for MySQL
DATABASE_URL=mysql+pymysql://username:password@localhost:3306/visiattend
```

**How to create DATABASE_URL:**
- **PostgreSQL**: `postgresql://user:password@host:port/dbname`
- **MySQL**: `mysql+pymysql://user:password@host:port/dbname`

### Step 5: Initialize Database

```bash
python database.py
```

You should see: `✓ Database tables created successfully!`

This creates three tables:
- `register` - Student information and face encodings
- `attendance_schedule` - Class/session details
- `attendance_log` - Student attendance records

---

## Running the Application

### Start the Streamlit Application

```bash
streamlit run app.py
```

This will open a web interface in your browser at `http://localhost:8501`

### Using the Application

**1. Dashboard** - View system statistics
   - Total registered students
   - Total attendance records

**2. Register Student** - Add new students
   - Enter Roll Number
   - Enter Student Name
   - Click "Start Camera & Register"
   - Look at camera for 20 sample captures
   - Press 'q' to quit

**3. Take Attendance** - Track attendance
   - Enter Subject, Faculty, and Room No
   - Set Start and End time (HH:MM format)
   - Check "Start Scanner" to begin
   - System recognizes faces in real-time
   - Green box = Present, Red box = Unknown
   - Click "Complete Attendance" when done

**4. View Logs** - Access attendance records
   - View attendance by lecture
   - See Present and Absent students
   - Download records as CSV

---

## Project Structure

```
visiAttendAi/
├── app.py                  # Streamlit web application
├── database.py             # Database models and initialization
├── register.py             # Student registration module
├── scanner.py              # Attendance scanning module
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (create manually)
├── .gitignore              # Git ignore rules
└── README.md               # This file
```

---

## Database Schema

### Table 1: register
```
id (PK)           - Auto-increment primary key
roll_no (UNIQUE)  - Student's roll number
name              - Student's full name
face_encoding     - Encoded face data (binary)
```

### Table 2: attendance_schedule
```
id (PK)           - Auto-increment primary key
subject_name      - Class subject
roll_no           - Class/batch number
faculty_name      - Faculty teaching
start_time        - Class start time
end_time          - Class end time
date              - Date of class
created_at        - Record creation timestamp
```

### Table 3: attendance_log
```
id (PK)           - Auto-increment primary key
student_roll_no   - Student's roll (FK to register)
schedule_id       - Schedule reference (FK to attendance_schedule)
status            - "Present" or "Absent"
timestamp         - Attendance recorded time
```

---

## Troubleshooting

### Database Connection Error
```
Error: Could not connect to database
```
**Solution:** Check your `.env` file and ensure:
- Database service is running
- Credentials are correct
- Database exists

### Camera Not Detected
```
Error: Camera not found
```
**Solution:**
- Check if camera is connected
- Try changing the camera index in code (change `0` to `1` or `2`)

### Face Not Being Recognized
**Solution:**
- Ensure good lighting conditions
- Register with multiple angles
- Ensure face is clearly visible in camera
- Position face ~30cm from camera

### Streamlit Connection Issues
**Solution:**
- Ensure Streamlit is installed: `pip install streamlit`
- Check if port 8501 is available
- Try: `streamlit run app.py --logger.level=debug`

### Module Not Found Error
```
Error: No module named 'face_recognition'
```
**Solution:** Reinstall dependencies
```bash
pip install -r requirements.txt
```

---

## Step-by-Step Execution Summary

```
1. Setup Virtual Environment
   ├─ Create venv
   └─ Activate venv

2. Install Dependencies
   └─ pip install -r requirements.txt

3. Configure Database
   ├─ Create .env with DATABASE_URL
   └─ python database.py

4. Start Streamlit App
   └─ streamlit run app.py

5. Use Web Interface
   ├─ Register Students (Dashboard → Register Student)
   ├─ Take Attendance (Dashboard → Take Attendance)
   └─ View Records (Dashboard → View Logs)

6. Query Results
   └─ Check database or export from View Logs
```

---

## API Improvements (Future)

Consider adding:
- REST API for attendance queries
- Web dashboard for viewing reports
- Email notifications
- Mobile app integration

---

## Requirements

See `requirements.txt` for all dependencies:
- streamlit
- flask
- flask-sqlalchemy
- psycopg2-binary
- face_recognition
- opencv-python
- numpy
- python-dotenv

---

## License

This project is licensed under the MIT License.

---

## Support

For issues or questions:
1. Check the Troubleshooting section
2. Review database configuration
3. Ensure all dependencies are installed

---

**Happy Attendance Tracking! 🎓**
