import asyncio
import base64
import os
import json
import time

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from google.genai import types
from backend.session import client, MODEL, LIVE_CONFIG, get_or_create_session, HAZARD_STATE, search_manual

load_dotenv()

app = FastAPI(title="AURA Safety Agent")
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

@app.get("/")
async def serve_frontend():
    return FileResponse("frontend/index.html")

async def process_vision_frame(video_bytes, session, session_data):
    try:
        response = await client.aio.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                "Analyze this frame. Is the technician reaching toward capacitor banks, terminal blocks, or inverter components? Return JSON strictly with 'state' (SAFE, UNSAFE_TRAJECTORY, POSSIBLE_CONTACT) and 'reason'.",
                types.Part.from_bytes(data=video_bytes, mime_type="image/jpeg"),
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.0
            )
        )
        data = json.loads(response.text)
        new_state = data.get("state", "SAFE")
        reason = data.get("reason", "")
        
        HAZARD_STATE["state"] = new_state
        HAZARD_STATE["reason"] = reason
        HAZARD_STATE["timestamp"] = time.time()
        
        if new_state != "SAFE":
            msg = f"STOP. HAZARD DETECTED: {reason}. Action required: Interrupt the technician immediately!"
            await session.send(input=msg)
    except Exception as e:
        print(f"Vision error: {e}")

@app.websocket("/ws/aura/{session_id}")
async def aura_websocket(ws: WebSocket, session_id: str):
    await ws.accept()
    print(f"Client connected to session {session_id}")
    
    session_data, resumed = get_or_create_session(session_id)

    async with client.aio.live.connect(model=MODEL, config=LIVE_CONFIG) as session:
        await ws.send_json({"type": "status", "data": "AURA online"})
        
        if resumed:
            await session.send(
                input="You are resuming an interrupted session. You were previously guiding the technician. Say exactly: 'You were previously performing capacitor replacement. Confirm de-energization before continuing.'"
            )
            
        async def browser_to_gemini():
            try:
                while True:
                    msg = await ws.receive_json()
                    if msg["type"] == "audio":
                        audio_bytes = base64.b64decode(msg["data"])
                        await session.send(
                            input=types.Blob(data=audio_bytes, mime_type="audio/pcm;rate=16000")
                        )
                    elif msg["type"] == "video":
                        video_bytes = base64.b64decode(msg["data"])
                        asyncio.create_task(process_vision_frame(video_bytes, session, session_data))
            except WebSocketDisconnect:
                print(f"Client disconnected from session {session_id}")
            except Exception as e:
                print(f"Send error: {e}")

        async def gemini_to_browser():
            try:
                while True:
                    async for message in session.receive():
                        if message.server_content and message.server_content.model_turn:
                            for part in message.server_content.model_turn.parts:
                                if hasattr(part, "function_call") and part.function_call:
                                    if part.function_call.name == "search_manual":
                                        query = part.function_call.args.get("query", "") if part.function_call.args else ""
                                        result = search_manual(query)
                                        await session.send(
                                            input={"function_responses": [
                                                types.FunctionResponse(
                                                    id=part.function_call.id,
                                                    name=part.function_call.name,
                                                    response={"result": result}
                                                )
                                            ]}
                                        )
                                if hasattr(part, "inline_data") and part.inline_data:
                                    await ws.send_json({
                                        "type": "audio",
                                        "data": base64.b64encode(part.inline_data.data).decode()
                                    })
                                if hasattr(part, "text") and part.text:
                                    await ws.send_json({
                                        "type": "text",
                                        "data": part.text
                                    })
                                    session_data["history"].append(part.text)
                                    state = "SAFETY" if any(w in part.text for w in ["Stop", "STOP", "danger", "hazard", "WARNING"]) else "NEUTRAL"
                                    await ws.send_json({"type": "safety_state", "state": state})
            except Exception as e:
                print(f"Receive error: {e}")

        await asyncio.gather(
            browser_to_gemini(),
            gemini_to_browser()
        )
