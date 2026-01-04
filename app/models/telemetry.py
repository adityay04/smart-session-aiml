from pydantic import BaseModel
import time

class TelemetryResponse(BaseModel):
    session_id: str
    state: str
    reason: str
    server_time: float = time.time()
