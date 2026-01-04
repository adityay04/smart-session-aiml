from fastapi import APIRouter

router = APIRouter()

@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "SmartSession",
        "timestamp": "2024-01-01T00:00:00Z"
    }

@router.get("/info")
async def service_info():
    return {
        "name": "SmartSession",
        "description": "AI-powered education monitoring system",
        "version": "1.0.0",
        "features": [
            "Real-time face detection",
            "Gaze tracking",
            "Confusion detection",
            "Proctoring alerts",
            "Teacher dashboard"
        ]
    }