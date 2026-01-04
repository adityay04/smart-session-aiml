import asyncio
import time
from typing import Dict, List
from app.database import db

class AlertManager:
    def __init__(self):
        self.active_alerts = {}
        self.alert_callbacks = []
    
    def register_callback(self, callback):
        self.alert_callbacks.append(callback)
    
    async def trigger_alert(self, session_id: str, alert_type: str, message: str, severity: str = "medium"):
        alert_id = f"{session_id}_{int(time.time())}"
        
        alert_data = {
            "alert_id": alert_id,
            "session_id": session_id,
            "type": alert_type,
            "message": message,
            "severity": severity,
            "timestamp": time.time(),
            "resolved": False
        }
        
        db.add_alert(session_id, alert_type, message)
        
        if session_id not in self.active_alerts:
            self.active_alerts[session_id] = []
        
        self.active_alerts[session_id].append(alert_data)
        
        for callback in self.alert_callbacks:
            try:
                await callback(alert_data)
            except Exception as e:
                print(f"Alert callback error: {e}")
        
        return alert_id
    
    def get_active_alerts(self, session_id: str = None):
        if session_id:
            return self.active_alerts.get(session_id, [])
        
        all_alerts = []
        for alerts in self.active_alerts.values():
            all_alerts.extend(alerts)
        return all_alerts
    
    def resolve_alert(self, alert_id: str):
        for session_id, alerts in self.active_alerts.items():
            for alert in alerts:
                if alert["alert_id"] == alert_id:
                    alert["resolved"] = True
                    alert["resolved_at"] = time.time()
                    return True
        return False

alert_manager = AlertManager()