from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    app_name: str = "SmartSession"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000
    websocket_ping_interval: int = 20
    websocket_ping_timeout: int = 40
    max_session_duration: int = 3600
    database_url: str = "sessions.db"
    
    gaze_threshold: float = 4.0
    confusion_threshold: float = 0.7
    frame_rate: int = 10
    
    class Config:
        env_file = ".env"

settings = Settings()