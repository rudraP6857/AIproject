import cv2
import numpy as np
import face_recognition
from database import db, Student, app

def register():
    roll = input("Enter unique Roll No: ")
    name = input("Enter Full Name: ")

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    # Set to 720p for better quality
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    cap.set(cv2.CAP_PROP_FPS, 30)
    
    encodings = []
    print("Capturing 20 samples. Move your head slightly...")

    while len(encodings) < 20:
        ret, frame = cap.read()
        if not ret: break
        
        frame = cv2.flip(frame, 1) # Fix Mirroring
        display_frame = frame.copy()

        # Scale down for processing to stop lag
        small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
        rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        boxes = face_recognition.face_locations(rgb_small, model="hog")
        
        if len(boxes) == 1:
            # num_jitters=1 improves accuracy slightly without heavy lag
            encoding = face_recognition.face_encodings(rgb_small, boxes, num_jitters=1)[0]
            encodings.append(encoding)
            
            # Draw UI
            top, right, bottom, left = [v * 4 for v in boxes[0]]
            cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 255, 0), 2)
            cv2.putText(display_frame, f"Saving: {len(encodings)}/20", (50, 50), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        
        cv2.imshow("Registration - Stay Natural", display_frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break

    cap.release()
    cv2.destroyAllWindows()

    if len(encodings) == 20:
        avg_enc = np.mean(encodings, axis=0)
        with app.app_context():
            new_student = Student(roll_no=roll, name=name, face_encoding=avg_enc)
            db.session.add(new_student)
            db.session.commit()
            print(f"Success! {name} registered with high-accuracy profile.")

if __name__ == "__main__":
    register()