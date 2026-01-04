from fastapi import APIRouter
from app.core.session_manager import sessions

router = APIRouter()

@router.get("/session/{session_id}/timeline")
async def get_session_timeline(session_id: str):
    return {
        "session_id": session_id,
        "timeline": sessions.get_timeline_data(session_id)
    }

@router.get("/session/{session_id}/status")
async def get_session_status(session_id: str):
    if session_id in sessions.sessions and sessions.sessions[session_id]:
        latest = list(sessions.sessions[session_id])[-1]
        return {
            "session_id": session_id,
            "current_state": latest.get("analysis", {}).get("state", "UNKNOWN"),
            "last_update": latest.get("timestamp"),
            "total_frames": len(sessions.sessions[session_id])
        }
    return {
        "session_id": session_id,
        "current_state": "INACTIVE",
        "last_update": None,
        "total_frames": 0
    }