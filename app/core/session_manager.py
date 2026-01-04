from collections import deque
import time
import threading

class SessionManager:
    def __init__(self, max_len=300):
        self.sessions = {}
        self.max_len = max_len
        self.lock = threading.Lock()
        self.gaze_timers = {}

    def start(self, session_id: str):
        with self.lock:
            if session_id not in self.sessions:
                self.sessions[session_id] = {
                    "data": deque(maxlen=self.max_len),
                    "created_at": time.time(),
                    "last_activity": time.time(),
                    "gaze_away_start": None,
                    "last_gaze_direction": "CENTER",
                    "alert_count": 0
                }

    def add(self, session_id: str, data: dict):
        with self.lock:
            if session_id in self.sessions:
                self.sessions[session_id]["data"].append(data)
                self.sessions[session_id]["last_activity"] = time.time()
                
                gaze = data.get("analysis", {}).get("gaze_direction", "CENTER")
                
                if gaze != "CENTER":
                    if self.sessions[session_id]["gaze_away_start"] is None:
                        self.sessions[session_id]["gaze_away_start"] = time.time()
                else:
                    self.sessions[session_id]["gaze_away_start"] = None
                
                self.sessions[session_id]["last_gaze_direction"] = gaze

    def get_gaze_duration(self, session_id: str):
        with self.lock:
            if session_id not in self.sessions:
                return 0
            
            gaze_start = self.sessions[session_id]["gaze_away_start"]
            if gaze_start is None:
                return 0
            
            return time.time() - gaze_start

    def increment_alert(self, session_id: str):
        with self.lock:
            if session_id in self.sessions:
                self.sessions[session_id]["alert_count"] += 1

    def get_session_summary(self, session_id: str):
        with self.lock:
            if session_id not in self.sessions:
                return None
            
            session = self.sessions[session_id]
            data_list = list(session["data"])
            
            if not data_list:
                return None
            
            last_data = data_list[-1]
            analysis = last_data.get("analysis", {})
            
            return {
                "session_id": session_id,
                "current_state": analysis.get("state", "UNKNOWN"),
                "gaze_direction": analysis.get("gaze_direction", "CENTER"),
                "gaze_duration": self.get_gaze_duration(session_id),
                "total_frames": len(data_list),
                "alert_count": session["alert_count"],
                "duration": time.time() - session["created_at"]
            }

    def get_recent(self, session_id: str, limit: int = 50):
        with self.lock:
            if session_id not in self.sessions:
                return []
            return list(self.sessions[session_id]["data"])[-limit:]

    def get_timeline_data(self, session_id: str):
        if session_id not in self.sessions:
            return []
        
        timeline = []
        for entry in self.sessions[session_id]["data"]:
            if "analysis" in entry:
                timeline.append({
                    "timestamp": entry.get("timestamp", time.time()),
                    "state": entry["analysis"].get("state", "UNKNOWN"),
                    "confusion": entry["analysis"].get("confusion_score", 0)
                })
        return timeline[-60:]

    def cleanup(self, session_id: str):
        with self.lock:
            if session_id in self.sessions:
                del self.sessions[session_id]
    
    def get_inactive_sessions(self, timeout=300):
        current_time = time.time()
        inactive = []
        with self.lock:
            for session_id, session_data in self.sessions.items():
                if current_time - session_data["last_activity"] > timeout:
                    inactive.append(session_id)
        return inactive

sessions = SessionManager()