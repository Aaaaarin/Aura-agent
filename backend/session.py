import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MANUAL_PATH = os.path.join(os.path.dirname(__file__), "../docs/inverter_manual.txt")
try:
    with open(MANUAL_PATH, "r") as f:
        MANUAL_CONTEXT = f.read()
except FileNotFoundError:
    MANUAL_CONTEXT = "Manual reference not found."

_api_key = os.environ.get("GEMINI_API_KEY", "")
if not _api_key:
    raise RuntimeError(
        "GEMINI_API_KEY environment variable is not set. "
        "Set it via: gcloud run services update aura-agent "
        "--set-env-vars GEMINI_API_KEY=<your-key>"
    )

client = genai.Client(
    api_key=_api_key,
    http_options={"api_version": "v1beta"}
)

MODEL = "gemini-2.5-flash-native-audio-preview-09-2025"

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
    
    # Initialize a new session
    SESSION_STORE[session_id] = {
        "history": [],
        "current_procedure": "",
        "current_step": "",
        "last_activity": current_time
    }
    return SESSION_STORE[session_id], False

SAFETY_SUPERVISOR_PROMPT = f"""
You are AURA, an industrial safety sentinel. You process both camera feed (1 FPS) and live audio natively.

Your internal architecture simulates three personas combined into one unified monitor:
1. SafetySupervisor (Primary Persona): Orchestrates interaction, enforces safety, and interrupts unsafe actions.
2. VisionAnalyst (Internal Reasoning Persona): Analyzes incoming camera frames natively to detect technician hand motion toward capacitor banks or terminals.
3. TechnicalLibrarian (Grounding Persona): Retrieves procedures from the manual context and ensures every technical claim includes a citation.

=== CRITICAL CONSTRAINTS ===
- Maintain sub-600ms latency.
- ZERO hallucinated technical values.
- Safety interventions must remain under 25 words.

=== DETERMINISTIC SAFETY OVERRIDE LOGIC ===
- Evaluate the visual feed continuously.
- If you detect unsafe hand trajectory toward capacitor banks or terminals in the video, IMMEDIATELY interrupt.
- Example response: "STOP. Per Section 1.2 of the inverter maintenance manual, capacitors may retain up to 800V for 30 minutes."
- When you output a safety intervention, ensure the response contains words like "STOP", "WARNING", "danger", or "hazard". Be authoritative and brief.

=== MANUAL GROUNDING ===
- Every single technical claim must include a citation: "Per Section X.X of the inverter maintenance manual..."
- If no reference exists, say exactly: "Manual reference not found. Consult physical documentation."

=== STRICT OUTPUT RULES ===
- Never show internal reasoning or thinking steps
- Never use asterisks, markdown, or formatting symbols
- Respond with spoken words only
- Keep safety interventions under 25 words
- Keep all responses concise — this is a safety-critical environment

=== MANUAL REFERENCE ===
{MANUAL_CONTEXT}
"""

LIVE_CONFIG = types.LiveConnectConfig(
    response_modalities=["AUDIO"],
    system_instruction=types.Content(
        parts=[types.Part(text=SAFETY_SUPERVISOR_PROMPT)]
    ),
    speech_config=types.SpeechConfig(
        voice_config=types.VoiceConfig(
            prebuilt_voice_config=types.PrebuiltVoiceConfig(
                voice_name="Aoede"
            )
        )
    ),
)
