# CivicVoice — Voice-First Civic Complaint Prototype

A voice-first web application for citizens in India to report everyday civic issues (garbage accumulation, blocked drainage, damaged roads, broken streetlights, and water supply problems) by simply speaking in **Telugu, Hindi, English, or code-mixed speech (Tenglish/Hinglish)**.

Built for the **Wispr Flow × Scaler Hackathon (Round 2)** under the *Public Infrastructure & Civic Services* theme.

---

## Key Features

* **Voice-First Reporting:** Guided conversational flow that identifies the issue, confirms understanding, and asks follow-up questions one at a time (location, duration, extra details).
* **Multilingual & Code-Mixed Support:** Handles Telugu, Hindi, English, and natural mixed speech without forcing users to switch languages.
* **Spoken & Visual Feedback:** Reads back the structured complaint for confirmation before creating a demonstration ticket with a unique reference number.
* **Status Tracking & Text Fallback:** View complaint history, ask for status updates by voice, or type as an alternative.
* **Simulated Backend:** Uses a local SQLite database with pre-seeded demo complaints (no claims of live government portal integration).

---

## Tech Stack

| Service | Stack | Port | Responsibility |
| :--- | :--- | :--- | :--- |
| **Frontend** | Vue 3 + Vite | `5173` | Mobile-friendly web UI, audio recording, audio playback, complaint views |
| **Backend** | Python (Flask) + SQLite | `5000` | REST API, conversation state machine, demo complaint storage |
| **Voice Service** | Python (Flask) + Gemini API + `edge-tts` | `5001` | Audio transcription, multilingual NLU/slot extraction, Text-to-Speech |
| **Testing** | `pytest` | — | Automated unit & API tests for backend and voice-service |

---

## Folder Structure

```text
civic-voice-app/
├── .gitignore
├── .env.example              # Environment variable template (no real keys)
├── docker-compose.yml        # Runs frontend, backend, and voice-service together
├── README.md
│
├── frontend/                 # Member 1: Vue 3 UI & audio capture
│   ├── Dockerfile
│   ├── package.json
│   └── src/
│
├── backend/                  # Member 2: Flask API, state machine & SQLite DB
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py
│   ├── db.py
│   └── test_backend.py
│
└── voice-service/            # Member 3: Gemini audio processing & TTS
    ├── Dockerfile
    ├── requirements.txt
    ├── main.py
    └── test_voice.py