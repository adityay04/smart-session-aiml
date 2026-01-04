from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, WebSocketException, status
from app.core.session_manager import SessionManager
from app.core.face_analyzer import FaceAnalyzer
from app.core.alert_manager import alert_manager
from app.database import db
from app.utils.image import decode_base64_image
from app.config import settings
import time
import json
import secrets
import asyncio

router = APIRouter()
sessions = SessionManager()
face_analyzer = FaceAnalyzer()

teacher_connections = {}

@router.websocket("/ws/student/{session_id}")
async def student_websocket(
    websocket: WebSocket, 
    session_id: str,
    student_name: str = Query(None)
):
    await websocket.accept()
    
    try:
        db.create_session(session_id, student_name)
        sessions.start(session_id)
        
        session_start_time = time.time()
        frame_counter = 0
        
        while True:
            current_time = time.time()
            if current_time - session_start_time > settings.max_session_duration:
                await websocket.send_json({
                    "session_id": session_id,
                    "state": "SESSION_ENDED",
                    "reason": "Session duration exceeded",
                    "server_time": time.time()
                })
                break
            
            try:
                data = await asyncio.wait_for(
                    websocket.receive_json(),
                    timeout=30.0
                )
            except asyncio.TimeoutError:
                await websocket.send_json({
                    "session_id": session_id,
                    "state": "KEEP_ALIVE",
                    "server_time": time.time()
                })
                continue
            except json.JSONDecodeError:
                continue

            if "image" not in data:
                continue

            try:
                image = decode_base64_image(data["image"])
                frame_counter += 1
            except ValueError:
                continue

            analysis = face_analyzer.analyze_frame(image, session_id)
            
            sessions.add(session_id, {
                "frame_id": frame_counter,
                "analysis": analysis,
                "timestamp": time.time()
            })
            
            db.add_telemetry(session_id, analysis)
            
            if analysis["state"] == "PROCTOR_ALERT":
                sessions.increment_alert(session_id)
                alert_message = analysis.get("reason", "Proctor alert")
                await alert_manager.trigger_alert(
                    session_id,
                    "proctoring",
                    alert_message,
                    "high"
                )
            elif analysis["state"] == "CONFUSED":
                await alert_manager.trigger_alert(
                    session_id,
                    "engagement",
                    "Student appears confused",
                    "medium"
                )
            
            await websocket.send_json({
                "session_id": session_id,
                "state": analysis["state"],
                "details": {
                    "gaze": analysis["gaze_direction"],
                    "confusion_score": analysis["confusion_score"],
                    "faces": analysis["faces_detected"]
                },
                "frame_count": frame_counter,
                "server_time": time.time()
            })
            
            if session_id in teacher_connections:
                for teacher_ws in teacher_connections[session_id]:
                    try:
                        await teacher_ws.send_json({
                            **analysis,
                            "type": "telemetry",
                            "frame_count": frame_counter,
                            "timestamp": time.time()
                        })
                    except:
                        pass

    except WebSocketDisconnect:
        print(f"Student session disconnected: {session_id}")
    except Exception as e:
        print(f"Error in student WebSocket: {e}")
    finally:
        if session_id in sessions.sessions:
            sessions.cleanup(session_id)
        db.close_session(session_id)
        
        if session_id in teacher_connections:
            for ws in teacher_connections[session_id]:
                try:
                    await ws.close()
                except:
                    pass
            del teacher_connections[session_id]

@router.websocket("/ws/teacher/{session_id}")
async def teacher_websocket(websocket: WebSocket, session_id: str):
    await websocket.accept()
    
    if session_id not in teacher_connections:
        teacher_connections[session_id] = []
    teacher_connections[session_id].append(websocket)
    
    try:
        stats = db.get_session_stats(session_id)
        history = db.get_session_history(session_id, limit=20)
        alerts = db.get_recent_alerts(session_id, limit=5)
        
        await websocket.send_json({
            "type": "init",
            "stats": stats,
            "history": history,
            "alerts": alerts
        })
        
        while True:
            try:
                data = await websocket.receive_text()
                if data == "ping":
                    await websocket.send_text("pong")
            except:
                break
            
    except WebSocketDisconnect:
        print(f"Teacher disconnected from session: {session_id}")
    except Exception as e:
        print(f"Error in teacher WebSocket: {e}")
    finally:
        if session_id in teacher_connections:
            if websocket in teacher_connections[session_id]:
                teacher_connections[session_id].remove(websocket)
            if not teacher_connections[session_id]:
                del teacher_connections[session_id]