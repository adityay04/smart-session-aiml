from fastapi import APIRouter, HTTPException
from app.database import db

router = APIRouter()

@router.get("/stats/session/{session_id}")
async def get_session_stats(session_id: str):
    stats = db.get_session_stats(session_id)
    if not stats:
        raise HTTPException(status_code=404, detail="Session not found")
    return stats

@router.get("/stats/sessions/active")
async def get_active_sessions():
    sessions = db.get_active_sessions()
    return {"active_sessions": sessions, "count": len(sessions)}

@router.get("/stats/session/{session_id}/history")
async def get_session_history(session_id: str, limit: int = 100):
    history = db.get_session_history(session_id, limit)
    return {
        "session_id": session_id,
        "history": history,
        "count": len(history)
    }

@router.get("/stats/session/{session_id}/alerts")
async def get_session_alerts(session_id: str, unresolved: bool = True):
    alerts = db.get_recent_alerts(session_id, limit=20)
    if unresolved:
        alerts = [alert for alert in alerts if not alert.get("resolved", False)]
    return {
        "session_id": session_id,
        "alerts": alerts,
        "count": len(alerts)
    }