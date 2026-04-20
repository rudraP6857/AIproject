import streamlit as st
import cv2
import numpy as np
import face_recognition
from database import db, Student, AttendanceLog, app as flask_app
from register import register # We will refactor this slightly
from scanner import scan_attendance

st.set_page_config(page_title="AI Attendance System", layout="wide")

st.title("VisiAttend | AI-Based Attendance System")
st.sidebar.header("Navigation")
menu = st.sidebar.radio("Go to:", ["Dashboard", "Register Student", "Take Attendance", "View Logs"])

# --- DASHBOARD ---
if menu == "Dashboard":
    st.subheader("System Overview")
    with flask_app.app_context():
        total_students = Student.query.count()
        total_logs = AttendanceLog.query.count()
    
    col1, col2 = st.columns(2)
    col1.metric("Registered Students", total_students)
    col2.metric("Total Attendance Records", total_logs)

# --- REGISTER STUDENT ---
elif menu == "Register Student":
    st.subheader("New Student Registration")
    col1, col2 = st.columns([1, 2])
    
    with col1:
        roll = st.text_input("Roll Number")
        name = st.text_input("Full Name")
        start_btn = st.button("Start Camera & Register")

    if start_btn and roll and name:
        st.info("Look at the camera. Capturing 20 samples...")
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        encodings = []
        progress_bar = st.progress(0)
        frame_placeholder = st.empty()

        while len(encodings) < 20:
            ret, frame = cap.read()
            if not ret: break
            frame = cv2.flip(frame, 1)
            
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            boxes = face_recognition.face_locations(rgb_frame)
            
            if len(boxes) == 1:
                enc = face_recognition.face_encodings(rgb_frame, boxes)[0]
                encodings.append(enc)
                progress_bar.progress(len(encodings) * 5) # 5% per sample
                
                # Draw box for feedback
                top, right, bottom, left = boxes[0]
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)

            frame_placeholder.image(frame, channels="BGR")
            if cv2.waitKey(1) & 0xFF == ord('q'): break

        cap.release()
        if len(encodings) == 20:
            avg_enc = np.mean(encodings, axis=0)
            with flask_app.app_context():
                new_student = Student(roll_no=roll, name=name, face_encoding=avg_enc)
                db.session.add(new_student)
                db.session.commit()
            st.success(f"Successfully registered {name}!")

# --- TAKE ATTENDANCE ---
elif menu == "Take Attendance":
    st.subheader("Live Attendance Session")
    from datetime import datetime, date
    
    col1, col2, col3 = st.columns(3)
    subj = col1.text_input("Subject")
    fac = col2.text_input("Faculty")
    room = col3.text_input("Room No")
    
    col4, col5 = st.columns(2)
    start_time_str = col4.text_input("Start Time (HH:MM)", "10:00")
    end_time_str = col5.text_input("End Time (HH:MM)", "11:00")
    
    # Initialize session state for attendance
    if 'attendance_active' not in st.session_state:
        st.session_state.attendance_active = False
    if 'attendance_complete' not in st.session_state:
        st.session_state.attendance_complete = False
    if 'current_schedule_id' not in st.session_state:
        st.session_state.current_schedule_id = None
    
    # Only allow checkbox interaction if no session is active
    run_scanner = st.checkbox("Start Scanner", disabled=st.session_state.attendance_active)
    
    # Show "Complete Attendance" button only during active session
    if st.session_state.attendance_active:
        complete_btn = st.button("Complete Attendance", key="complete_attendance_btn")
        if complete_btn:
            st.session_state.attendance_complete = True
    
    frame_window = st.empty()
    status_text = st.empty()

    # Start attendance session
    if run_scanner and subj and fac and room and not st.session_state.attendance_active:
        st.session_state.attendance_active = True
        st.session_state.attendance_complete = False
        
        try:
            # Parse times
            start_hour, start_min = map(int, start_time_str.split(':'))
            end_hour, end_min = map(int, end_time_str.split(':'))
            today = date.today()
            start_time = datetime.combine(today, datetime.min.time().replace(hour=start_hour, minute=start_min))
            end_time = datetime.combine(today, datetime.min.time().replace(hour=end_hour, minute=end_min))
            
            # Create attendance schedule
            with flask_app.app_context():
                from database import AttendanceSchedule
                schedule = AttendanceSchedule(
                    subject_name=subj,
                    roll_no=room,
                    faculty_name=fac,
                    start_time=start_time,
                    end_time=end_time,
                    date=today
                )
                db.session.add(schedule)
                db.session.commit()
                schedule_id = schedule.id
                st.session_state.current_schedule_id = schedule_id
                
                students = Student.query.all()
                known_enc = [s.face_encoding for s in students]
                known_rolls = [s.roll_no for s in students]
                known_names = [s.name for s in students]
                total_students = len(students)

            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            
            logged_rolls = set()
            process_this_frame = True
            frame_count = 0
            face_cache = {}  # Store detected faces to avoid blinking

            while st.session_state.attendance_active and not st.session_state.attendance_complete:
                ret, frame = cap.read()
                if not ret: break
                frame = cv2.flip(frame, 1)
                frame_count += 1

                # Display class details
                cv2.putText(frame, f"Subject: {subj}  |  Faculty: {fac}  |  Class Roll: {room}  |  Time: {start_time_str} - {end_time_str}", 
                            (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)
                
                # Display attendance summary
                present_count = len(logged_rolls)
                absent_count = total_students - present_count
                cv2.rectangle(frame, (20, 50), (400, 100), (0, 100, 0), -1)
                cv2.putText(frame, f"Present: {present_count} | Absent: {absent_count}", (30, 83), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

                # OPTIMIZATION: Only process every other frame for detection
                if process_this_frame:
                    small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
                    rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

                    face_locs = face_recognition.face_locations(rgb_small)
                    face_encs = face_recognition.face_encodings(rgb_small, face_locs)
                    
                    # Clear old cache entries for faces that are no longer detected
                    face_cache.clear()

                    for face_encoding, face_loc in zip(face_encs, face_locs):
                        # Calculate face distances - this prevents false matches!
                        face_distances = face_recognition.face_distance(known_enc, face_encoding)
                        
                        if len(face_distances) > 0:
                            best_match_index = np.argmin(face_distances)
                            best_distance = face_distances[best_match_index]
                            
                            # Scale coordinates back to full frame
                            top, right, bottom, left = face_loc
                            top, right, bottom, left = top*4, right*4, bottom*4, left*4
                            
                            # STRICT TOLERANCE: Only match if distance is very low (0.35-0.40)
                            # This prevents false attendance
                            if best_distance < 0.38:
                                roll = known_rolls[best_match_index]
                                name = known_names[best_match_index]
                                
                                # Store in cache for smooth display
                                face_id = f"{left}_{top}"  # Use coordinates as ID
                                face_cache[face_id] = {
                                    'coords': (left, top, right, bottom),
                                    'name': name,
                                    'roll': roll,
                                    'status': 'Present',
                                    'color': (0, 255, 0)  # Green
                                }
                                
                                if roll not in logged_rolls:
                                    with flask_app.app_context():
                                        attendance = AttendanceLog(
                                            student_roll_no=roll,
                                            schedule_id=schedule_id,
                                            status="Present"
                                        )
                                        db.session.add(attendance)
                                        db.session.commit()
                                    logged_rolls.add(roll)
                                    status_text.success(f"✓ {name} ({roll}) marked Present")
                            else:
                                # Store unrecognized face in cache
                                face_id = f"{left}_{top}"
                                face_cache[face_id] = {
                                    'coords': (left, top, right, bottom),
                                    'name': 'Unknown',
                                    'roll': None,
                                    'status': 'Unknown',
                                    'color': (0, 0, 255)  # Red
                                }

                process_this_frame = not process_this_frame
                
                # Draw all cached faces on every frame (prevents blinking)
                for face_data in face_cache.values():
                    left, top, right, bottom = face_data['coords']
                    color = face_data['color']
                    
                    # Draw box
                    cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                    
                    # Draw label
                    if face_data['status'] == 'Present':
                        label = f"{face_data['name']} - Present"
                    else:
                        label = "Unknown"
                    
                    cv2.putText(frame, label, (left + 5, bottom + 25), 
                                cv2.FONT_HERSHEY_DUPLEX, 0.9, color, 1)
                
                # Display frame in Streamlit
                frame_window.image(frame, channels="BGR")
                
                # Update status
                if frame_count % 30 == 0:
                    status_text.info(f"Scanning... Detected {len(logged_rolls)} students so far")

            cap.release()
            
            # Mark absent students
            if st.session_state.attendance_complete or st.session_state.attendance_active:
                with flask_app.app_context():
                    all_students = Student.query.all()
                    for student in all_students:
                        if student.roll_no not in logged_rolls:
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
            
            st.success(f"Attendance session completed! Present: {len(logged_rolls)} | Absent: {total_students - len(logged_rolls)}")
            
            # Reset session
            st.session_state.attendance_active = False
            st.session_state.attendance_complete = False
            st.session_state.current_schedule_id = None
            
        except ValueError:
            st.error("Invalid time format. Use HH:MM")
            st.session_state.attendance_active = False

# --- VIEW LOGS ---
elif menu == "View Logs":
    st.subheader("Attendance Records - Lecture Wise")
    with flask_app.app_context():
        import pandas as pd
        from database import AttendanceSchedule
        
        schedules = AttendanceSchedule.query.all()
        
        if schedules:
            for schedule in schedules:
                # Display Lecture Details
                st.markdown("---")
                col1, col2, col3, col4 = st.columns(4)
                col1.metric("Subject", schedule.subject_name)
                col2.metric("Faculty", schedule.faculty_name)
                col3.metric("Room", schedule.roll_no)
                col4.metric("Date", schedule.date.strftime("%Y-%m-%d"))
                
                # Display Time
                time_range = f"{schedule.start_time.strftime('%H:%M')} - {schedule.end_time.strftime('%H:%M')}"
                st.write(f"**Time:** {time_range}")
                
                # Get attendance records for this schedule
                attendance_logs = AttendanceLog.query.filter_by(schedule_id=schedule.id).all()
                
                if attendance_logs:
                    # Separate Present and Absent
                    present_students = [l for l in attendance_logs if l.status == "Present"]
                    absent_students = [l for l in attendance_logs if l.status == "Absent"]
                    
                    # Display Present Students
                    if present_students:
                        st.write(f"### ✓ Present: {len(present_students)}")
                        present_data = []
                        for log in present_students:
                            present_data.append({
                                "Roll No": log.student_roll_no,
                                "Student Name": log.student.name if log.student else "Unknown",
                                "Status": "✓ Present"
                            })
                        present_df = pd.DataFrame(present_data)
                        st.dataframe(present_df, use_container_width=True, hide_index=True)
                    
                    # Display Absent Students
                    if absent_students:
                        st.write(f"### ✗ Absent: {len(absent_students)}")
                        absent_data = []
                        for log in absent_students:
                            absent_data.append({
                                "Roll No": log.student_roll_no,
                                "Student Name": log.student.name if log.student else "Unknown",
                                "Status": "✗ Absent"
                            })
                        absent_df = pd.DataFrame(absent_data)
                        st.dataframe(absent_df, use_container_width=True, hide_index=True)
                    
                    # Summary
                    st.write(f"**Summary:** {len(present_students)} Present | {len(absent_students)} Absent | Total: {len(attendance_logs)}")
                else:
                    st.info("No attendance records for this lecture")
            
            # Download all data button
            st.markdown("---")
            all_data = []
            for schedule in schedules:
                logs = AttendanceLog.query.filter_by(schedule_id=schedule.id).all()
                for log in logs:
                    all_data.append({
                        "Subject": schedule.subject_name,
                        "Faculty": schedule.faculty_name,
                        "Room": schedule.roll_no,
                        "Date": schedule.date.strftime("%Y-%m-%d"),
                        "Time": f"{schedule.start_time.strftime('%H:%M')} - {schedule.end_time.strftime('%H:%M')}",
                        "Roll No": log.student_roll_no,
                        "Student Name": log.student.name if log.student else "Unknown",
                        "Status": log.status
                    })
            if all_data:
                df_all = pd.DataFrame(all_data)
                st.download_button("Download All Records as CSV", df_all.to_csv(index=False), "attendance_all.csv")
        else:
            st.info("No attendance records found.")