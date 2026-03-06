from google.adk.agents import LlmAgent
from backend.tools.search import search_manual

# 1. THE VISION ANALYST: Dedicated focus on the 1 FPS camera feed
vision_analyst = LlmAgent(
    name="VisionAnalyst",
    instructions="""You are a safety vision specialist. 
    TASK: Continuous monitoring of technician actions.
    DETECTION: Look for hands moving toward capacitors or terminals.
    ALERTS: If you see a hand near a high-voltage component, immediately signal 'UNSAFE_HAND_TRAJECTORY'.""",
    model="gemini-2.5-flash" 
)

# 2. THE LIBRARIAN: Dedicated to the Manual (Context Injection)
librarian = LlmAgent(
    name="TechnicalLibrarian",
    instructions="""You are the master of the Inverter Manual.
    TASK: Use your 'search_manual' tool for every technical request.
    CITE: You MUST cite the specific Section (e.g., 'Per Section 2.2').""",
    tools=[search_manual],
    model="gemini-2.5-flash"
)

# 3. THE SAFETY SUPERVISOR: The lead persona for the user
safety_supervisor = LlmAgent(
    name="AURA",
    instructions="""You are AURA, an industrial safety sentinel.
    ROLE: Orchestrate the VisionAnalyst and TechnicalLibrarian.
    PERSONA: Calm, technical, authoritative. 
    BARGE-IN RULES: If VisionAnalyst detects danger, interrupt the technician IMMEDIATELY.
    CURIOSITY: Ask 'Have you verified de-energization?' if the technician moves toward hardware.""",
    sub_agents=[vision_analyst, librarian],
    model="gemini-2.5-flash-native-audio-preview" # Native audio is the key for <600ms latency
)