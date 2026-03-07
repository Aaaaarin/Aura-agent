<p align="center">
  <h1 align="center">A &nbsp;U &nbsp;R &nbsp;A</h1>
  <p align="center"><strong>Autonomous Real-time Unsafe-action Response Agent</strong></p>
  <p align="center">An AI safety sentinel that watches, listens, and intervenes — before the accident happens.</p>
  <p align="center">
    <img src="https://img.shields.io/badge/Built_with-Gemini_Live_API-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Gemini Live API">
    <img src="https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11">
    <img src="https://img.shields.io/badge/Google_Cloud-Run-4285F4?style=for-the-badge&logo=google-cloud&logoColor=white" alt="Google Cloud Run">
  </p>
</p>

---

## The Problem: $170 Billion in Preventable Accidents

Every year, industrial electrical accidents cause over **$170 billion** in damages globally, with high-voltage maintenance being one of the most dangerous occupations on earth. Technicians working on inverter systems, capacitor banks, and switchgear face lethal hazards that traditional safety checklists and periodic training cannot prevent in real time. **AURA changes the paradigm**: instead of relying on human memory under stress, it deploys an always-watching, always-listening AI sentinel that can intervene in under 600 milliseconds — faster than a human can complete a dangerous reach.

---

## Demo

<p align="center">
  <strong>📹 Watch AURA in action:</strong>
  <br><br>
  <a href="#">[DEMO VIDEO LINK]</a>
  <br><br>
  <strong>🌐 Try the live deployment:</strong>
  <br><br>
  <a href="#">[LIVE DEMO URL]</a>
</p>

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│  BROWSER CLIENT                                                         │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────────────┐    │
│  │ Microphone   │  │ Camera Feed  │  │ AURA Dashboard (index.html) │    │
│  │ 16kHz PCM    │  │ 768×768 JPEG │  │ 3-Panel Industrial HUD      │    │
│  └──────┬───────┘  └──────┬───────┘  └─────────────────────────────┘    │
│         │ audio/base64    │ video/base64                                 │
│         └────────┬────────┘                                              │
│                  ▼                                                       │
│         ┌────────────────┐                                               │
│         │   WebSocket    │                                               │
│         └────────┬───────┘                                               │
└──────────────────┼───────────────────────────────────────────────────────┘
                   │ ws://.../ws/aura/{session_id}
                   ▼
┌──────────────────────────────────────────────────────────────────────────┐
│  FASTAPI SERVER (Cloud Run)                                             │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │ WebSocket Handler                                                  │  │
│  │ ┌─────────────────────┐     ┌──────────────────────────────────┐  │  │
│  │ │ browser_to_gemini() │     │ gemini_to_browser()              │  │  │
│  │ │ Audio + Video relay  │     │ Audio + Text + Safety State      │  │  │
│  │ └─────────┬───────────┘     └──────────────┬───────────────────┘  │  │
│  │           │                                 ▲                      │  │
│  └───────────┼─────────────────────────────────┼──────────────────────┘  │
│              ▼                                 │                         │
│  ┌───────────────────────────────────────────────────────────────────┐  │
│  │            GEMINI LIVE SESSION (Native Audio)                      │  │
│  │                                                                    │  │
│  │  System Prompt = Three-Persona Architecture:                       │  │
│  │  ┌──────────────────┐ ┌───────────────┐ ┌─────────────────────┐  │  │
│  │  │ SafetySupervisor │ │ VisionAnalyst │ │ TechnicalLibrarian  │  │  │
│  │  │ Orchestrates     │ │ Camera frame  │ │ Manual RAG with     │  │  │
│  │  │ safety overrides │ │ analysis for  │ │ section-level       │  │  │
│  │  │ and barge-in     │ │ hand tracking │ │ citations           │  │  │
│  │  └──────────────────┘ └───────────────┘ └──────────┬──────────┘  │  │
│  │                                                     │             │  │
│  │                                          ┌──────────▼──────────┐  │  │
│  │                                          │ inverter_manual.txt │  │  │
│  │                                          │ (Grounding Source)  │  │  │
│  │                                          └─────────────────────┘  │  │
│  └───────────────────────────────────────────────────────────────────┘  │
│                                                                         │
│  Response: audio/pcm (24kHz) + safety_state + cited text               │
└──────────────────────────────────────────────────────────────────────────┘
```

---

## Key Innovation: This Is NOT a Chatbot

AURA is fundamentally different from conversational AI assistants. It is a **proactive safety intervention system** built on capabilities unique to the Gemini Live API:

| Capability | What It Means | Why It Matters |
|---|---|---|
| **Proactive Barge-in** | AURA interrupts the technician mid-sentence when it detects danger — it does not wait for a question | Traditional voice assistants require a wake word or user turn; AURA overrides turn-taking for safety |
| **Native Audio-to-Audio** | Direct speech input → speech output via Gemini's native audio modality. No STT→LLM→TTS pipeline | Eliminates 3 network hops and 2 model inferences, achieving **sub-600ms** intervention latency |
| **Simultaneous Multimodal Processing** | Processes camera frames (1 FPS) and microphone audio concurrently in a single Gemini session | Can detect a hand reaching toward a capacitor while simultaneously hearing the technician describe their next step |
| **Deterministic Safety Overrides** | Hard-coded keyword detection (`STOP`, `WARNING`, `danger`, `hazard`, `capacitor`) triggers immediate UI state changes | Safety-critical responses bypass natural language ambiguity — the UI turns red before the sentence finishes |
| **Session Persistence** | Session state survives WebSocket disconnections via server-side session store with 1-hour TTL | Technicians can move between coverage zones without losing context or repeating procedures |

---

## Technical Stack

| Layer | Technology | Purpose |
|---|---|---|
| **AI Engine** | Gemini 2.5 Flash (Native Audio Preview) | Real-time bidirectional audio + vision processing |
| **API** | Gemini Live API (`v1beta`) | Persistent streaming session with barge-in support |
| **Backend** | FastAPI + WebSockets | Async relay between browser and Gemini session |
| **Frontend** | Vanilla HTML/CSS/JS | Zero-dependency industrial dashboard (Palantir-style) |
| **Audio Pipeline** | Web Audio API, ScriptProcessor (512 samples) | 16kHz PCM capture → base64 → WebSocket → Gemini |
| **Video Pipeline** | Canvas API, JPEG @ 768×768 | 1 FPS frame capture for real-time vision analysis |
| **Deployment** | Google Cloud Run | Serverless container with auto-scaling |
| **Grounding** | `inverter_manual.txt` (RAG) | Section-level citation for every technical claim |

---

## Run Locally

### Prerequisites
- Python 3.11+
- A [Gemini API key](https://aistudio.google.com/apikey) with Live API access

### Setup

```bash
# Clone the repository
git clone https://github.com/Aaaaarin/Aura-agent.git
cd Aura-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt

# Set your API key
echo "GEMINI_API_KEY=your_key_here" > .env

# Run the server
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Open **http://localhost:8000** in Chrome. Grant camera and microphone access. Click **START AURA**.

### Deploy to Cloud Run

```bash
gcloud run deploy aura-agent \
  --source . \
  --region us-central1 \
  --memory 1Gi \
  --port 8080 \
  --allow-unauthenticated \
  --set-env-vars GEMINI_API_KEY=$GEMINI_API_KEY
```

---

## Competition Context

| | |
|---|---|
| **Event** | Google Cloud Next 2026 |
| **Challenge** | Gemini Live Agent Challenge |
| **Track** | Live Agents |
| **Submission** | Project AURA |

### Scoring Criteria Alignment

| Criteria (Weight) | How AURA Addresses It |
|---|---|
| **Innovation & Multimodal UX (40%)** | First-of-its-kind proactive safety barge-in using native audio + live camera in a single Gemini session. Industrial HUD dashboard with real-time safety state visualization. |
| **Technical Implementation (30%)** | Full bidirectional audio pipeline (16kHz in / 24kHz out), simultaneous video analysis, session persistence, deterministic safety state machine, manual RAG with section-level citations. |
| **Demo Impact (30%)** | 4-minute live demo showing AURA detecting a dangerous reach toward a capacitor bank and interrupting the technician with a cited safety procedure — all in real time. |

---

## 4-Minute Demo Script

| Time | Action | What the Audience Sees |
|---|---|---|
| **0:00 – 0:30** | Open AURA dashboard. Click START. Show the 3-panel industrial UI. | Camera feed activates, REC indicator pulses, "AURA VISION ACTIVE" HUD, NEUTRAL mode badge glows green |
| **0:30 – 1:30** | Speak naturally: *"AURA, I'm about to start maintenance on the inverter. What's the first step?"* | AURA responds with audio — citing Section 1.1 of the manual. Thought stream shows the cited text. Last Citation cell updates to "SEC 1.1" |
| **1:30 – 2:30** | Slowly move hand toward the inverter panel (simulating reaching for a capacitor). | AURA detects unsafe hand trajectory via camera. **SAFETY mode triggers** — red vignette, flashing border, alert banner slides in, AURA interrupts: *"STOP. Per Section 1.2, capacitors may retain up to 800V for 30 minutes."* |
| **2:30 – 3:15** | Pull hand back. Ask: *"What PPE do I need?"* | Mode returns to NEUTRAL. AURA cites Section 1.3 — lists required PPE. Dashboard returns to green state. |
| **3:15 – 4:00** | Briefly disconnect WiFi, reconnect. Show session resumption. | Session resumes — AURA says *"Welcome back. We were in the middle of your maintenance procedure."* Thought stream shows continuity. |

---

## Project Structure

```
aura-agent/
├── backend/
│   ├── main.py              # FastAPI server + WebSocket handler
│   ├── session.py           # Gemini Live config + session store
│   ├── agents.py            # ADK multi-agent definitions
│   ├── audio.py             # Audio utilities
│   ├── vision.py            # Vision processing
│   ├── config/              # Configuration
│   ├── docs/                # Documentation
│   └── tools/               # ADK tool definitions
├── frontend/
│   ├── index.html           # AURA industrial dashboard (single file)
│   └── static/              # Static assets
├── docs/
│   └── inverter_manual.txt  # Grounding source for RAG citations
├── Dockerfile               # Cloud Run container
├── deploy.sh                # One-command Cloud Run deployment
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

---

## Safety Disclaimer

> **⚠️ IMPORTANT:** Project AURA is a technology demonstration and research prototype. It is **NOT** certified safety equipment and must **NOT** be used as a substitute for proper safety training, certified protective equipment, qualified supervision, or established lockout/tagout procedures. Industrial electrical work should only be performed by qualified personnel following OSHA, NFPA 70E, and applicable local safety regulations. The AI system may produce errors. Never rely solely on AI for safety-critical decisions.

---

<p align="center">
  <sub>Built for <strong>Google Cloud Next 2026 — Gemini Live Agent Challenge</strong></sub>
  <br>
  <sub>Powered by Gemini Live API &nbsp;·&nbsp; FastAPI &nbsp;·&nbsp; Google Cloud Run</sub>
</p>
