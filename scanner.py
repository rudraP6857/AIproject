import cv2
import numpy as np
import face_recognition
from database import db, Student, AttendanceSchedule, AttendanceLog, app
from datetime import datetime, date

def scan_attendance():
    subj = input("Subject Name: ")
    fac = input("Faculty Name: ")
    roll_no = input("ClassRoom Number: ")
    start_time_str = input("Start time (HH:MM): ")
    end_time_str = input("End time (HH:MM): ")
    
    try:
        today = date.today()
        start_hour, start_min = map(int, start_time_str.split(':'))
        end_hour, end_min = map(int, end_time_str.split(':'))
        start_time = datetime.combine(today, datetime.min.time().replace(hour=start_hour, minute=start_min))
        end_time = datetime.combine(today, datetime.min.time().replace(hour=end_hour, minute=end_min))
    except ValueError:
        print("Invalid time format. Please use HH:MM")
        return

    with app.app_context():
        # Create Attendance Schedule entry
        schedule = AttendanceSchedule(
            subject_name=subj,
            roll_no=roll_no,
            faculty_name=fac,
            start_time=start_time,
            end_time=end_time,
            date=today
        )
        db.session.add(schedule)
        db.session.commit()
        schedule_id = schedule.id
        
        # Get all students for face recognition
        students = Student.query.all()
        known_enc = [s.face_encoding for s in students]
        known_rolls = [s.roll_no for s in students]
        known_names = [s.name for s in students]
        total_students = len(students)

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    logged_rolls = set()
    student_status = {}  # To track Present/Absent status
    process_this_frame = True # Optimization flag

    print("Starting attendance scan... Press 's' to stop")

    while True:
        ret, frame = cap.read()
        if not ret: break
        frame = cv2.flip(frame, 1)

        # OPTIMIZATION: Only process every other frame to eliminate lag
        if process_this_frame:
            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

            face_locs = face_recognition.face_locations(rgb_small)
            face_encs = face_recognition.face_encodings(rgb_small, face_locs)

            face_names = []
            face_status = []
            for face_encoding in face_encs:
                # Lower tolerance = more accuracy (0.4 - 0.5 is ideal)
                matches = face_recognition.compare_faces(known_enc, face_encoding, tolerance=0.45)
                name = "Unknown"
                status = "Unknown"

                face_distances = face_recognition.face_distance(known_enc, face_encoding)
                if len(face_distances) > 0:
                    best_match_index = np.argmin(face_distances)
                    if matches[best_match_index]:
                        name = known_names[best_match_index]
                        roll = known_rolls[best_match_index]
                        if roll not in logged_rolls:
                            with app.app_context():
                                # Add attendance log with Present status
                                attendance = AttendanceLog(
                                    student_roll_no=roll,
                                    schedule_id=schedule_id,
                                    status="Present"
                                )
                                db.session.add(attendance)
                                db.session.commit()
                            logged_rolls.add(roll)
                            student_status[roll] = "Present"
                            print(f"✓ {name} ({roll}) marked Present")
                        status = student_status.get(roll, "Present")
                    else:
                        status = "Unknown"
                face_names.append(name)
                face_status.append(status)

        process_this_frame = not process_this_frame # Switch for next frame

        # ===== Display Class Details on Top (Single Row) =====
        y_offset = 35
        cv2.putText(frame, f"Subject: {subj}  |  Faculty: {fac}  |  Class Roll: {roll_no}  |  Time: {start_time_str} - {end_time_str}", 
                    (20, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)
        
        # ===== Display Attendance Summary =====
        y_offset = 65
        present_count = len(logged_rolls)
        absent_count = total_students - present_count
        cv2.rectangle(frame, (20, y_offset - 15), (400, y_offset + 25), (0, 100, 0), -1)
        cv2.putText(frame, f"Present: {present_count} | Absent: {absent_count}", (30, y_offset + 8), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        # ===== Draw Face Recognition Results =====
        for (top, right, bottom, left), name, status in zip(face_locs, face_names, face_status):
            top *= 4; right *= 4; bottom *= 4; left *= 4
            
            # Color based on status
            if status == "Unknown":
                color = (0, 0, 255)  # Red for Unknown
            elif status == "Present":
                color = (0, 255, 0)  # Green for Present
            else:
                color = (0, 0, 255)  # Red for others
            
            # Draw thin border around face (thickness=1)
            cv2.rectangle(frame, (left, top), (right, bottom), color, 1)
            
            # Draw name and status as text only at bottom in green (no background)
            if status == "Present":
                text_color = (0, 255, 0)  # Green for Present
            else:
                text_color = (0, 0, 255)  # Red for Unknown
            
            cv2.putText(frame, f"{name} - {status}", (left + 5, bottom + 25), 
                        cv2.FONT_HERSHEY_DUPLEX, 0.9, text_color, 1)

        cv2.imshow("High-Performance Scanner - VisiAttend AI", frame)
        if cv2.waitKey(1) & 0xFF == ord('s'): break

    cap.release()
    cv2.destroyAllWindows()
    
    # Mark absent students
    with app.app_context():
        all_students = Student.query.all()
        for student in all_students:
            if student.roll_no not in logged_rolls:
                # Check if already marked absent
                existing = AttendanceLog.query.filter_by(
                    student_roll_no=student.roll_no,
                    schedule_id=schedule_id
                ).first()
                if not existing:
                    absent = AttendanceLog(
                        student_roll_no=student.roll_no,
                        schedule_id=schedule_id,
                        status="Absent"
                    )
                    db.session.add(absent)
        db.session.commit()
    
    print(f"\n{'='*50}")
    print(f"Attendance recorded for schedule ID: {schedule_id}")
    print(f"✓ Present: {len(logged_rolls)}")
    print(f"✗ Absent: {total_students - len(logged_rolls)}")
    print(f"{'='*50}")

if __name__ == "__main__":
    scan_attendance()