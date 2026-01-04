from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import secrets
import time

security = HTTPBearer()
active_tokens = {}

def generate_token():
    return secrets.token_urlsafe(32)

def validate_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    if token not in active_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")
    return active_tokens[token]

def create_session_token(student_id: str, session_id: str):
    token = generate_token()
    active_tokens[token] = {
        "student_id": student_id,
        "session_id": session_id,
        "created_at": time.time()
    }
    return token

def revoke_token(token: str):
    if token in active_tokens:
        del active_tokens[token]