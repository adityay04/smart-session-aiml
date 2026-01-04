from fastapi import APIRouter
from app.database import db
from app.core.session_manager import sessions
from app.core.alert_manager import alert_manager
from app.api.websocket import teacher_connections

router = APIRouter()

@router.get("/dashboard/session/{session_id}/summary")
async def get_session_summary(session_id: str):
    session_summary = sessions.get_session_summary(session_id)
    db_stats = db.get_session_stats(session_id)
    alerts = alert_manager.get_active_alerts(session_id)
    
    return {
        "session_id": session_id,
        "realtime": session_summary,
        "database": db_stats,
        "active_alerts": alerts,
        "teacher_connected": len(teacher_connections.get(session_id, []))
    }

@router.get("/dashboard/sessions/overview")
async def get_all_sessions_overview():
    active_sessions = []
    
    for session_id in sessions.sessions:
        summary = sessions.get_session_summary(session_id)
        if summary:
            active_sessions.append(summary)
    
    return {
        "total_active": len(active_sessions),
        "sessions": active_sessions
    }

@router.post("/dashboard/alert/{alert_id}/resolve")
async def resolve_alert(alert_id: str):
    success = alert_manager.resolve_alert(alert_id)
    return {"success": success, "alert_id": alert_id}