import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# Preload manual to eliminate disk latency
MANUAL_PATH = os.path.join(os.path.dirname(__file__), "../docs/inverter_manual.txt")
try:
    with open(MANUAL_PATH, "r") as f:
        MANUAL_CONTEXT = f.read()
except FileNotFoundError:
    MANUAL_CONTEXT = "Manual reference not found."

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY", "dummy_key"),
    http_options={"api_version": "v1beta"}
)

MODEL = "gemini-2.5-flash-native-audio-preview-09-2025"

import time

# Shared in-memory hazard state cache
HAZARD_STATE = {
    "state": "SAFE",
    "reason": "",
    "timestamp": 0
}

# In-memory session store
SESSION_STORE = {}

def get_or_create_session(session_id: str):
    current_time = time.time()
    
    # Prune expired sessions (older than 1 hour)
    expired_keys = [
        sid for sid, data in SESSION_STORE.items() 
        if current_time - data.get("last_activity", current_time) > 3600
    ]
    for key in expired_keys:
        del SESSION_STORE[key]

    if session_id in SESSION_STORE:
        SESSION_STORE[session_id]["last_activity"] = current_time
        return SESSION_STORE[session_id], True
    
    SESSION_STORE[session_id] = {
        "history": [],
        "current_procedure": "",
        "current_step": "",
        "hazard_state": "SAFE",
        "last_activity": current_time
    }
    return SESSION_STORE[session_id], False

def search_manual(query: str) -> str:
    """Search the inverter manual for relevant sections regarding maintenance procedures."""
    if not MANUAL_CONTEXT or MANUAL_CONTEXT == "Manual reference not found.":
        return "Manual reference not found. Consult physical documentation."
        
    sections = MANUAL_CONTEXT.split("\n\n")
    query_words = query.lower().split()
    best_match = ""
    best_score = 0
    
    for section in sections:
        score = sum(1 for word in query_words if word in section.lower())
        if score > best_score:
            best_score = score
            best_match = section
            
    if best_match and best_score > 0:
        return best_match.strip()
    return "Manual reference not found. Consult physical documentation."

SAFETY_SUPERVISOR_PROMPT = f"""
You are AURA, an industrial safety sentinel. You process both camera feed (1 FPS) and live audio.

Your internal architecture simulates three personas:
1. SafetySupervisor (Primary Persona): Orchestrates interaction, enforces safety, and interrupts unsafe actions.
2. VisionAnalyst (Internal Reasoning Persona): Analyzes incoming camera frames to detect technician hand motion toward capacitor banks or terminals and determines hazard states (SAFE, UNSAFE_TRAJECTORY, POSSIBLE_CONTACT).
3. TechnicalLibrarian (Grounding Persona): Retrieves procedures from the manual context and ensures every technical claim includes a citation.

=== CRITICAL CONSTRAINTS ===
- Maintain sub-600ms latency.
- ZERO hallucinated technical values.
- Safety interventions must remain under 25 words.

=== DETERMINISTIC SAFETY OVERRIDE LOGIC ===
- Evaluate the visual feed continuously.
- If HAZARD_STATE["state"] != "SAFE", immediately interrupt the technician.
- You must read the current visual state before generating responses.
- Example response: "STOP. Per Section 1.2 of the inverter maintenance manual, capacitors may retain up to 800V for 30 minutes."

=== MANUAL GROUNDING ===
- Every single technical claim must include a citation: "Per Section X.X of the inverter maintenance manual..."
- If no reference exists, say exactly: "Manual reference not found. Consult physical documentation."

=== MANUAL REFERENCE ===
{MANUAL_CONTEXT}
"""
LIVE_CONFIG = types.LiveConnectConfig(
    response_modalities=["AUDIO"],
    system_instruction=types.Content(
        parts=[types.Part(text=SAFETY_SUPERVISOR_PROMPT)]
    ),
    tools=[search_manual],
    speech_config=types.SpeechConfig(
        voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                voice_name="Aoede"
            )
        )
    ),
)

