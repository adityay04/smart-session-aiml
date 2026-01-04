import sqlite3
import json
from datetime import datetime
import threading
from typing import List, Dict, Any

class Database:
    def __init__(self, db_path="sessions.db"):
        self.db_path = db_path
        self._local = threading.local()
        self._init_db()
    
    def _get_connection(self):
        if not hasattr(self._local, 'conn'):
            self._local.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self._local.conn.row_factory = sqlite3.Row
        return self._local.conn
    
    def _init_db(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                student_name TEXT,
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                status TEXT DEFAULT 'active'
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS telemetry (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                timestamp TIMESTAMP,
                state TEXT,
                gaze_direction TEXT,
                confusion_score REAL,
                faces_detected INTEGER,
                FOREIGN KEY (session_id) REFERENCES sessions (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                timestamp TIMESTAMP,
                alert_type TEXT,
                message TEXT,
                resolved BOOLEAN DEFAULT FALSE,
                FOREIGN KEY (session_id) REFERENCES sessions (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS session_stats (
                session_id TEXT PRIMARY KEY,
                total_frames INTEGER DEFAULT 0,
                focus_frames INTEGER DEFAULT 0,
                confusion_frames INTEGER DEFAULT 0,
                alert_frames INTEGER DEFAULT 0,
                avg_confusion REAL DEFAULT 0,
                last_updated TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES sessions (id)
            )
        ''')
        
        conn.commit()
    
    def create_session(self, session_id: str, student_name: str = None):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR IGNORE INTO sessions (id, student_name, start_time, status)
            VALUES (?, ?, ?, ?)
        ''', (session_id, student_name, datetime.now(), 'active'))
        
        cursor.execute('''
            INSERT OR IGNORE INTO session_stats (session_id, last_updated)
            VALUES (?, ?)
        ''', (session_id, datetime.now()))
        
        conn.commit()
    
    def add_telemetry(self, session_id: str, data: Dict[str, Any]):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO telemetry 
            (session_id, timestamp, state, gaze_direction, confusion_score, faces_detected)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            session_id,
            datetime.now(),
            data.get('state', 'UNKNOWN'),
            data.get('gaze_direction', 'UNKNOWN'),
            data.get('confusion_score', 0),
            data.get('faces_detected', 0)
        ))
        
        cursor.execute('''
            UPDATE session_stats 
            SET total_frames = total_frames + 1,
                last_updated = ?
            WHERE session_id = ?
        ''', (datetime.now(), session_id))
        
        state = data.get('state', '')
        if state == 'FOCUSED':
            cursor.execute('''
                UPDATE session_stats 
                SET focus_frames = focus_frames + 1
                WHERE session_id = ?
            ''', (session_id,))
        elif state == 'CONFUSED':
            cursor.execute('''
                UPDATE session_stats 
                SET confusion_frames = confusion_frames + 1
                WHERE session_id = ?
            ''', (session_id,))
        elif state == 'PROCTOR_ALERT':
            cursor.execute('''
                UPDATE session_stats 
                SET alert_frames = alert_frames + 1
                WHERE session_id = ?
            ''', (session_id,))
        
        conn.commit()
    
    def add_alert(self, session_id: str, alert_type: str, message: str):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO alerts (session_id, timestamp, alert_type, message)
            VALUES (?, ?, ?, ?)
        ''', (session_id, datetime.now(), alert_type, message))
        
        conn.commit()
    
    def get_session_stats(self, session_id: str) -> Dict[str, Any]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM session_stats WHERE session_id = ?
        ''', (session_id,))
        
        stats = cursor.fetchone()
        if not stats:
            return {}
        
        cursor.execute('''
            SELECT COUNT(*) as total_alerts FROM alerts 
            WHERE session_id = ? AND resolved = FALSE
        ''', (session_id,))
        
        alerts = cursor.fetchone()
        
        return {
            'session_id': session_id,
            'total_frames': stats['total_frames'],
            'focus_frames': stats['focus_frames'],
            'confusion_frames': stats['confusion_frames'],
            'alert_frames': stats['alert_frames'],
            'focus_percentage': (stats['focus_frames'] / stats['total_frames'] * 100) if stats['total_frames'] > 0 else 0,
            'confusion_percentage': (stats['confusion_frames'] / stats['total_frames'] * 100) if stats['total_frames'] > 0 else 0,
            'active_alerts': alerts['total_alerts'] if alerts else 0,
            'last_updated': stats['last_updated']
        }
    
    def get_session_history(self, session_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM telemetry 
            WHERE session_id = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (session_id, limit))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def get_recent_alerts(self, session_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM alerts 
            WHERE session_id = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        ''', (session_id, limit))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def close_session(self, session_id: str):
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE sessions 
            SET end_time = ?, status = 'completed'
            WHERE id = ?
        ''', (datetime.now(), session_id))
        
        conn.commit()
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT s.*, st.total_frames, st.focus_frames
            FROM sessions s
            LEFT JOIN session_stats st ON s.id = st.session_id
            WHERE s.status = 'active'
            ORDER BY s.start_time DESC
        ''')
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

db = Database()