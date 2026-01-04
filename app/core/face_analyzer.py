import cv2
import numpy as np
from collections import deque
import time

class FaceAnalyzer:
    def __init__(self):
        try:
            import mediapipe as mp
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                max_num_faces=1,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            self.use_mediapipe = True
        except:
            self.use_mediapipe = False
            try:
                self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
            except:
                self.face_cascade = None
                self.eye_cascade = None
        
        self.sessions = {}
        self.gaze_tracker = {}
        
    def analyze_frame(self, image, session_id):
        if self.use_mediapipe:
            return self._analyze_with_mediapipe(image, session_id)
        else:
            return self._analyze_with_opencv(image, session_id)
    
    def _analyze_with_mediapipe(self, image, session_id):
        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = self.face_mesh.process(rgb_image)
        
        if not results.multi_face_landmarks:
            return self._handle_no_face(session_id)
        
        face_landmarks = results.multi_face_landmarks[0]
        landmarks = face_landmarks.landmark
        
        left_eye_landmarks = [landmarks[i] for i in [33, 133, 157, 158, 159, 160, 161, 246]]
        right_eye_landmarks = [landmarks[i] for i in [362, 263, 386, 387, 388, 389, 390, 466]]
        
        left_eye_aspect_ratio = self._get_eye_aspect_ratio(left_eye_landmarks)
        right_eye_aspect_ratio = self._get_eye_aspect_ratio(right_eye_landmarks)
        eye_aspect_ratio = (left_eye_aspect_ratio + right_eye_aspect_ratio) / 2.0
        
        mouth_landmarks = [landmarks[i] for i in [61, 291, 0, 17]]
        mouth_aspect_ratio = self._get_mouth_aspect_ratio(mouth_landmarks)
        
        left_eyebrow_landmarks = [landmarks[i] for i in [70, 63, 105, 66, 107]]
        right_eyebrow_landmarks = [landmarks[i] for i in [300, 293, 334, 296, 336]]
        brow_furrow_score = self._get_brow_furrow_score(left_eyebrow_landmarks, right_eyebrow_landmarks)
        
        nose_tip = landmarks[1]
        left_eye_center = np.mean([(l.x, l.y) for l in left_eye_landmarks], axis=0)
        right_eye_center = np.mean([(l.x, l.y) for l in right_eye_landmarks], axis=0)
        eye_center = (left_eye_center + right_eye_center) / 2
        head_tilt = abs(nose_tip.x - eye_center[0])
        
        confusion_score = self._calculate_confusion_score(
            eye_aspect_ratio,
            mouth_aspect_ratio,
            brow_furrow_score,
            head_tilt
        )
        
        gaze_direction = self._estimate_gaze_direction(landmarks, image.shape)
        
        return self._process_results(session_id, gaze_direction, confusion_score, 1)
    
    def _calculate_confusion_score(self, ear, mar, brow_score, head_tilt):
        score = 0.0
        
        if ear < 0.20:
            score += 0.3
        
        if mar < 0.05:
            score += 0.2
        
        if brow_score > 0.4:
            score += 0.3
        
        if head_tilt > 0.1:
            score += 0.2
        
        return min(score, 1.0)
    
    def _get_eye_aspect_ratio(self, eye_landmarks):
        A = np.linalg.norm(np.array([eye_landmarks[1].x, eye_landmarks[1].y]) - 
                           np.array([eye_landmarks[5].x, eye_landmarks[5].y]))
        B = np.linalg.norm(np.array([eye_landmarks[2].x, eye_landmarks[2].y]) - 
                           np.array([eye_landmarks[4].x, eye_landmarks[4].y]))
        C = np.linalg.norm(np.array([eye_landmarks[0].x, eye_landmarks[0].y]) - 
                           np.array([eye_landmarks[3].x, eye_landmarks[3].y]))
        ear = (A + B) / (2.0 * C)
        return ear
    
    def _get_mouth_aspect_ratio(self, mouth_landmarks):
        A = np.linalg.norm(np.array([mouth_landmarks[0].x, mouth_landmarks[0].y]) - 
                           np.array([mouth_landmarks[1].x, mouth_landmarks[1].y]))
        B = np.linalg.norm(np.array([mouth_landmarks[2].x, mouth_landmarks[2].y]) - 
                           np.array([mouth_landmarks[3].x, mouth_landmarks[3].y]))
        mar = B / A if A > 0 else 0
        return mar
    
    def _get_brow_furrow_score(self, left_brow, right_brow):
        left_brow_y = np.mean([p.y for p in left_brow])
        right_brow_y = np.mean([p.y for p in right_brow])
        return abs(left_brow_y - right_brow_y)
    
    def _estimate_gaze_direction(self, landmarks, image_shape):
        left_eye_center = np.mean([(landmarks[i].x, landmarks[i].y) for i in [33, 133]], axis=0)
        right_eye_center = np.mean([(landmarks[i].x, landmarks[i].y) for i in [362, 263]], axis=0)
        eye_center = (left_eye_center + right_eye_center) / 2
        
        image_center_x = image_shape[1] / 2
        gaze_offset = eye_center[0] - image_center_x
        threshold = image_shape[1] * 0.15
        
        if gaze_offset < -threshold:
            return "LEFT"
        elif gaze_offset > threshold:
            return "RIGHT"
        else:
            return "CENTER"
    
    def _handle_no_face(self, session_id):
        return {
            "state": "PROCTOR_ALERT",
            "gaze_direction": "UNKNOWN",
            "confusion_score": 0.0,
            "faces_detected": 0,
            "reason": "No face detected"
        }
    
    def _process_results(self, session_id, gaze_direction, confusion_score, faces_detected):
        if faces_detected == 0:
            return {
                "state": "PROCTOR_ALERT",
                "gaze_direction": gaze_direction,
                "confusion_score": confusion_score,
                "faces_detected": faces_detected,
                "reason": "No face detected"
            }
        elif faces_detected > 1:
            return {
                "state": "PROCTOR_ALERT",
                "gaze_direction": gaze_direction,
                "confusion_score": confusion_score,
                "faces_detected": faces_detected,
                "reason": "Multiple faces detected"
            }
        elif confusion_score > 0.7:
            return {
                "state": "CONFUSED",
                "gaze_direction": gaze_direction,
                "confusion_score": confusion_score,
                "faces_detected": faces_detected,
                "reason": "High confusion score"
            }
        elif gaze_direction != "CENTER":
            current_time = time.time()
            
            if session_id not in self.gaze_tracker:
                self.gaze_tracker[session_id] = {"last_center_time": current_time, "gaze_start_time": None}
            
            if gaze_direction != "CENTER":
                if self.gaze_tracker[session_id]["gaze_start_time"] is None:
                    self.gaze_tracker[session_id]["gaze_start_time"] = current_time
                elif current_time - self.gaze_tracker[session_id]["gaze_start_time"] > 4:
                    return {
                        "state": "PROCTOR_ALERT",
                        "gaze_direction": gaze_direction,
                        "confusion_score": confusion_score,
                        "faces_detected": faces_detected,
                        "reason": f"Looking {gaze_direction} for too long"
                    }
            else:
                self.gaze_tracker[session_id]["gaze_start_time"] = None
                self.gaze_tracker[session_id]["last_center_time"] = current_time
            
            return {
                "state": "FOCUSED" if confusion_score < 0.4 else "CONFUSED",
                "gaze_direction": gaze_direction,
                "confusion_score": confusion_score,
                "faces_detected": faces_detected,
                "reason": ""
            }
        else:
            return {
                "state": "FOCUSED",
                "gaze_direction": gaze_direction,
                "confusion_score": confusion_score,
                "faces_detected": faces_detected,
                "reason": ""
            }
    
    def _analyze_with_opencv(self, image, session_id):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        faces = []
        if self.face_cascade:
            faces = self.face_cascade.detectMultiScale(gray, 1.1, 4)
        
        if len(faces) == 0:
            return self._handle_no_face(session_id)
        
        confusion_score = 0.1
        x, y, w, h = faces[0]
        image_center_x = image.shape[1] / 2
        face_center_x = x + w/2
        gaze_offset = face_center_x - image_center_x
        
        if gaze_offset < -100:
            gaze_direction = "LEFT"
        elif gaze_offset > 100:
            gaze_direction = "RIGHT"
        else:
            gaze_direction = "CENTER"
        
        return self._process_results(session_id, gaze_direction, confusion_score, len(faces))