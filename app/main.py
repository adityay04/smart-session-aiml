from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api.websocket import router as websocket_router
from app.api.telemetry import router as telemetry_router
from app.api.stats import router as stats_router
from app.api.docs import router as docs_router
from app.api.dashboard import router as dashboard_router
from app.config import settings

app = FastAPI(
    title="SmartSession Backend",
    description="AI-powered proctoring and engagement monitoring system",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(websocket_router)
app.include_router(telemetry_router)
app.include_router(stats_router)
app.include_router(docs_router)
app.include_router(dashboard_router)

@app.get("/")
async def root():
    return {
        "message": "SmartSession Backend API",
        "version": "1.0.0",
        "settings": {
            "gaze_threshold": settings.gaze_threshold,
            "confusion_threshold": settings.confusion_threshold,
            "frame_rate": settings.frame_rate
        },
        "endpoints": {
            "student_ws": "/ws/student/{session_id}",
            "teacher_ws": "/ws/teacher/{session_id}",
            "timeline": "/session/{session_id}/timeline",
            "status": "/session/{session_id}/status",
            "session_stats": "/stats/session/{session_id}",
            "active_sessions": "/stats/sessions/active",
            "dashboard_summary": "/dashboard/session/{session_id}/summary",
            "sessions_overview": "/dashboard/sessions/overview",
            "teacher_dashboard": "/static/teacher.html",
            "student_portal": "/static/student.html"
        }
    }