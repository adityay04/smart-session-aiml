# test_full_system.py
import asyncio
import requests
import websockets
import json
import time

async def test_full_flow():
    print("=== SmartSession Full System Test ===\n")
    
    # 1. Test HTTP API
    print("1. Testing HTTP API...")
    try:
        response = requests.get("http://localhost:8000/")
        print(f"✓ HTTP API working: {response.status_code}")
        print(f"Response: {response.json()}\n")
    except Exception as e:
        print(f"✗ HTTP API failed: {e}")
        return
    
    # 2. Test Student WebSocket
    print("2. Testing Student WebSocket connection...")
    student_session = "test_student_001"
    
    try:
        async with websockets.connect(
            f"ws://localhost:8000/ws/student/{student_session}",
            ping_interval=None
        ) as ws:
            print("✓ Student WebSocket connected")
            
            # Send a dummy image
            dummy_image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="  # 1x1 pixel
            
            await ws.send(json.dumps({
                "frame_id": 1,
                "timestamp": time.time(),
                "image": dummy_image
            }))
            
            # Get response
            response = await asyncio.wait_for(ws.recv(), timeout=5.0)
            data = json.loads(response)
            print(f"✓ Analysis received: {data['state']}")
            print(f"Details: {data.get('details', {})}\n")
            
    except Exception as e:
        print(f"✗ Student WebSocket failed: {e}")
    
    # 3. Test Teacher WebSocket
    print("3. Testing Teacher WebSocket connection...")
    
    try:
        async with websockets.connect(
            f"ws://localhost:8000/ws/teacher/{student_session}",
            ping_interval=None
        ) as ws:
            print("✓ Teacher WebSocket connected")
            
            # Get initial data
            response = await asyncio.wait_for(ws.recv(), timeout=5.0)
            data = json.loads(response)
            print(f"✓ Initial data received: {data['type']}")
            
            # Send ping
            await ws.send("ping")
            pong = await asyncio.wait_for(ws.recv(), timeout=2.0)
            print(f"✓ Ping/pong working: {pong}\n")
            
    except Exception as e:
        print(f"✗ Teacher WebSocket failed: {e}")
    
    # 4. Test Stats API
    print("4. Testing Stats API...")
    try:
        response = requests.get(f"http://localhost:8000/stats/session/{student_session}")
        print(f"✓ Stats API: {response.status_code}")
        if response.status_code == 200:
            print(f"Session stats: {response.json()}\n")
    except Exception as e:
        print(f"✗ Stats API failed: {e}")

if __name__ == "__main__":
    print("Starting full system test...")
    print("Make sure server is running: python run.py")
    input("Press Enter to continue...")
    asyncio.run(test_full_flow())