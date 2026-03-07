import asyncio
import base64
import os
import time

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from google.genai import types
from backend.session import client, MODEL, LIVE_CONFIG, get_or_create_session

load_dotenv()

app = FastAPI(title="AURA Safety Agent")
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

@app.get("/")
async def serve_frontend():
    return FileResponse("frontend/index.html")

@app.websocket("/ws/aura/{session_id}")
async def aura_websocket(ws: WebSocket, session_id: str):
    await ws.accept()
    print(f"[AURA] Client connected: {session_id}")
    
    session_data, resumed = get_or_create_session(session_id)

    async with client.aio.live.connect(model=MODEL, config=LIVE_CONFIG) as session:
        await ws.send_json({"type": "status", "data": "AURA online"})
        
        if resumed and session_data.get("history"):
            print(f"[AURA] Resuming session {session_id}")
            await session.send_realtime_input(
                text="You are resuming an interrupted session. Say exactly: Welcome back. We were in the middle of your maintenance procedure. Please confirm your current position before continuing."
            )
            
        async def browser_to_gemini():
            """Forward browser audio/video to Gemini Live session."""
            try:
                while True:
                    msg = await ws.receive_json()
                    if msg["type"] == "audio":
                        audio_bytes = base64.b64decode(msg["data"])
                        await session.send_realtime_input(
                            audio=types.Blob(
                                data=audio_bytes,
                                mime_type="audio/pcm;rate=16000"
                            )
                        )
                    elif msg["type"] == "video":
                        video_bytes = base64.b64decode(msg["data"])
                        await session.send_realtime_input(
                            video=types.Blob(
                                data=video_bytes,
                                mime_type="image/jpeg"
                            )
                        )
            except WebSocketDisconnect:
                print(f"[AURA] Client disconnected: {session_id}")
            except Exception as e:
                print(f"[AURA] Send error: {e}")

        async def gemini_to_browser():
            """Forward Gemini Live responses back to browser."""
            try:
                async for message in session.receive():
                    # Handle model responses (audio + text)
                    if message.server_content and message.server_content.model_turn:
                        for part in message.server_content.model_turn.parts:
                            if hasattr(part, "inline_data") and part.inline_data:
                                await ws.send_json({
                                    "type": "audio",
                                    "data": base64.b64encode(
                                        part.inline_data.data
                                    ).decode()
                                })
                            if hasattr(part, "text") and part.text:
                                await ws.send_json({
                                    "type": "text",
                                    "data": part.text
                                })
                                session_data["history"].append(part.text)
                                session_data["last_activity"] = time.time()
                                
                                keywords = ["Stop", "STOP", "danger", "hazard",
                                            "WARNING", "capacitor"]
                                state = "SAFETY" if any(
                                    w in part.text for w in keywords
                                ) else "NEUTRAL"
                                await ws.send_json({
                                    "type": "safety_state",
                                    "state": state
                                })

                    # Log turn completion for debugging
                    if message.server_content and message.server_content.turn_complete:
                        print(f"[AURA] Turn complete for session {session_id}")

            except Exception as e:
                print(f"[AURA] Receive error: {e}")

        await asyncio.gather(
            browser_to_gemini(),
            gemini_to_browser()
        )
