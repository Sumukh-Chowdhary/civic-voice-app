civic-voice-app/
├── docker-compose.yml
├── .env.example
├── README.md
│
├── frontend/                   # Member 1: Vue 3 + Vite
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── components/
│       │   ├── MicButton.vue
│       │   ├── LanguageSelector.vue
│       │   ├── ConversationFeed.vue
│       │   ├── ComplaintCard.vue
│       │   └── ComplaintHistory.vue
│       ├── composables/
│       │   └── useAudioRecorder.js
│       └── App.vue
│
├── backend/                    # Member 2: Flask + SQLite + State Machine
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py         # Flask app factory (makes pytest easy)
│   │   ├── db.py               # SQLite init + seed demo complaints
│   │   ├── state_machine.py    # Flow: issue -> confirm -> location -> duration -> submit
│   │   └── routes.py           # /api/chat/voice, /api/chat/text, /api/complaints
│   └── tests/
│       ├── conftest.py         # Pytest fixtures (in-memory SQLite + Flask test client)
│       └── test_flow.py        # Tests state transitions & complaint creation
│
└── voice-service/              # Member 3: Flask + STT / LLM / TTS
    ├── Dockerfile
    ├── requirements.txt
    ├── app/
    │   ├── __init__.py
    │   ├── routes.py           # /transcribe, /extract, /speak, /health
    │   ├── stt.py              # Speech-to-Text wrapper
    │   ├── nlu.py              # Multilingual/code-mixed extraction
    │   └── tts.py              # Text-to-Speech wrapper
    └── tests/
        └── test_voice_api.py   # Tests graceful fallback when API keys are missing