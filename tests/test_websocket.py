import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_websocket_connection():
    with client.websocket_connect("/ws/student/test") as websocket:
        data = websocket.receive_json()
        assert "session_id" in data