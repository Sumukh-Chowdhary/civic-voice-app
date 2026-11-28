# CivicVoice Backend

Flask + SQLite backend for **CivicVoice**, a voice-first civic complaint prototype for citizens in India. Citizens report **garbage collection, blocked drainage, damaged roads, broken streetlights, and water supply** problems in **Telugu, Hindi, English, or code-mixed speech (Tenglish/Hinglish)**. A deterministic per-session conversation state machine asks **one question at a time**, always confirms before submitting, and stores demo complaints in a local SQLite database (no live government portal integration).

- **Service:** `backend`
- **Port:** `5000`
- **CORS:** enabled on all `/api/*` routes (`origins: *`) — the `frontend` on `http://localhost:5173` can call it directly
- **Voice service:** `voice-service` at `VOICE_SERVICE_URL` (default `http://voice-service:5001`; `http://localhost:5001` when run natively)
- **Database:** SQLite at `SQLITE_DB_PATH` (default `./civic.db`; `/data/civic.db` in Docker); parent directories are created automatically; seeded on first run

---

## Setup & Run

```bash
# from backend/
pip install -r requirements.txt      # flask flask-cors requests pytest
flask --app main run --host=0.0.0.0 --port=5000
# or: python main.py                  # debug mode
```

### `.env`
`backend/.env` is loaded automatically at startup (no external dependency; `backend/.env` relative to `main.py`). **Real environment variables always win** and are never overridden. It is **gitignored** (`.env` in `.gitignore`); no secrets are required. Current contents:

```dotenv
# Required by backend/main.py
VOICE_SERVICE_URL=http://localhost:5001     # docker-compose overrides to http://voice-service:5001

# Required by backend/db.py (read at startup); parent dirs created automatically
SQLITE_DB_PATH=./civic.db                   # local; Docker: /data/civic.db (set by docker-compose)
```
Supports `KEY=value`, `#` comments, blank lines, `export KEY=value`, and quoted values. Run `cd backend` first, since a relative `SQLITE_DB_PATH` resolves against the working directory.

`Dockerfile` (unchanged) runs `flask --app main run --host=0.0.0.0 --port=5000` on `python:3.12-slim`.
Root `docker-compose.yml` wires `VOICE_SERVICE_URL=http://voice-service:5001`, `SQLITE_DB_PATH=/data/civic.db`, volume `sqlite_data:/data`, maps `5000:5000`, and depends on `voice-service`. Run everything with `docker compose up --build`.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `SQLITE_DB_PATH` | `./civic.db` | SQLite file location; `/data/civic.db` in Docker; settable in `backend/.env` |
| `VOICE_SERVICE_URL` | `http://voice-service:5001` | voice-service base URL for audio processing, NLU, TTS; `http://localhost:5001` in `backend/.env`, `http://voice-service:5001` in Docker |
| `GEMINI_API_KEY` | — | read by `voice-service`, **not** required; pure text mode works without it |

---

## Database

**`complaints`**
| Column | Type | Notes |
|---|---|---|
| `id` | INTEGER PRIMARY KEY AUTOINCREMENT | |
| `reference_id` | TEXT UNIQUE | `CIV-2026-XXXX`, XXXX = 4-digit number; generated max+1; case-insensitive lookup |
| `category` | TEXT | see categories |
| `department` | TEXT | auto-mapped from category |
| `location` | TEXT | street / ward / landmark |
| `duration` | TEXT | how long it's been happening |
| `details` | TEXT | extra details or `None provided` |
| `language` | TEXT | `te` / `hi` / `en` |
| `status` | TEXT | `Submitted` \| `Assigned` \| `In Progress` \| `Resolved`; new complaints start `Submitted` |
| `created_at` | TEXT | ISO-8601 UTC timestamp |

**`sessions`** — `session_id` (PK), `stage`, `language`, `draft_json`, `updated_at`; persists conversation across requests/restarts.

**Categories → Department**
| Category | Department |
|---|---|
| `Garbage Collection` | `Sanitation Department` |
| `Blocked Drainage` | `Stormwater & Drainage Wing` |
| `Damaged Road` | `Roads & Buildings Dept` |
| `Broken Streetlight` | `Electrical & Streetlight Wing` |
| `Water Supply` | `Municipal Water Works` |
| `Other` | `General Civic Cell` |

**Seed data** (when `complaints` is empty): 3 demo complaints in Guntur / Vijayawada / Hyderabad wards — `CIV-2026-0001` Blocked Drainage *In Progress*, `CIV-2026-0002` Broken Streetlight *Assigned*, `CIV-2026-0003` Damaged Road *Resolved*. New tickets continue `CIV-2026-0004`, `0005`, …

---

## Conversation states

`START → CONFIRM_ISSUE → ASK_LOCATION → ASK_DURATION → ASK_DETAILS → CONFIRM_SUBMIT → SUBMITTED`

| Stage | Behavior |
|---|---|
| `START` | detect civic issue; capture slots already mentioned; `check_status` short-circuit; `unclear` → repeat, no guessing |
| `CONFIRM_ISSUE` | confirm → first missing field; deny → reset; else re-ask yes/no |
| `ASK_LOCATION` | collect street/ward/landmark; raw reply accepted; re-ask if empty |
| `ASK_DURATION` | collect duration (`4 days`, `since yesterday`, …); re-ask if empty |
| `ASK_DETAILS` | optional extra details; `no/nothing/ledu/kuch nahi` → `None provided` |
| `CONFIRM_SUBMIT` | read-back summary; confirm → create ticket, `SUBMITTED`; deny → clean reset, nothing submitted |
| `SUBMITTED` | response stage after creating a complaint; session reset for next report |

**Confirmation words** (English/Telugu/Hindi + transliteration): `yes/ok/correct`, `avunu/sari/అవును`, `haan/haanji/हाँ`…
**Denial words:** `no/not/wrong`, `kaadu/కాదు`, `nahi/नहीं`… (denial checked first). These apply only at `CONFIRM_ISSUE`/`CONFIRM_SUBMIT`, so negation *inside* a complaint (e.g. "streetlight **nahi** jal rahi", "water **not** working") is still reported. Confirmation is **never skipped**.

---

## Endpoints

### `GET /api/health`
Liveness.
```json
{ "status": "ok", "service": "backend", "voice_service_url": "http://voice-service:5001" }
```

### `POST /api/chat/voice`
Multipart/form-data voice turn.
- **Form fields:** `audio` (audio file, e.g. `audio/webm`, `audio/wav`, `audio/mpeg`), `session_id` (optional → generated UUID), `language` (`auto` \| `te` \| `hi` \| `en`, default `auto`).
- Backend forwards `audio` + current `stage` + `language` to `POST {VOICE_SERVICE_URL}/process-audio`; merges NLU with built-in keyword/regex extractor; runs state machine; calls `POST {VOICE_SERVICE_URL}/speak` `{"text","language"}` for TTS.
- **Graceful fallback (HTTP 200 always):** voice-service unreachable → `key_warning` + stage unchanged; `key_missing` → `key_warning`; no transcript → repeat prompt + `key_warning`; `/speak` fails → `bot_audio_base64: null`.
- **Response:** contract below.

### `POST /api/chat/text`
Pure-text turn; **works with no `GEMINI_API_KEY` and voice-service offline** (built-in deterministic NLU for English + Tenglish/Hinglish + Telugu/Hindi keywords & confirmation words).
- **JSON:** `{ "session_id": "string (optional)", "text": "string", "language": "auto|te|hi|en" }`.
- **Response:** contract below; `key_warning: null`; `bot_audio_base64` from `/speak` or `null`.

### `POST /api/session/reset`
Reset a session to `START` with an empty draft.
- **JSON:** `{ "session_id": "string" }` (required → 400 if missing).
- **Response:** `{ "status": "ok", "session_id": "...", "stage": "START" }`.

### `GET /api/complaints`
All complaints, newest first. `{ "complaints": [ {...} ] }`.

### `GET /api/complaints/<reference_id>`
Single complaint by `CIV-2026-XXXX` (**case-insensitive**). `{ "complaint": {...} }`; **404** `{ "error": "complaint not found", "reference_id": "..." }` if missing.

### `PATCH /api/complaints/<reference_id>/status`
Update status (simulate municipal updates / test voice status queries).
- **JSON:** `{ "status": "Submitted|Assigned|In Progress|Resolved" }`.
- `{ "complaint": {...} }`; **400** invalid status (`allowed_statuses` returned); **404** unknown reference.
- Example: `curl -X PATCH http://localhost:5000/api/complaints/CIV-2026-0004/status -H 'Content-Type: application/json' -d '{"status":"In Progress"}'`

### `check_status` intent (voice or text)
At `START`, saying `status`, `track`, `where is my…`, `my complaint`, `reference`, `CIV-2026-XXXX`, `kahan hai`, `స్థితి`, `स्थिति`… returns the **latest complaint** or the matching reference's status, keeps stage `START`.

---

## Chat response contract

Both `/api/chat/voice` and `/api/chat/text` always return HTTP 200 with exactly:
```json
{
  "session_id": "string",
  "transcript": "string",
  "detected_language": "en | te | hi",
  "bot_text": "string",
  "bot_audio_base64": "string or null",
  "stage": "START | CONFIRM_ISSUE | ASK_LOCATION | ASK_DURATION | ASK_DETAILS | CONFIRM_SUBMIT | SUBMITTED",
  "draft_complaint": {
    "category": null, "department": null, "location": null, "duration": null, "details": null
  },
  "submitted_complaint": null,
  "key_warning": null
}
```
- `submitted_complaint`: `null`, or the full created complaint object (`reference_id`, `category`, `department`, `location`, `duration`, `details`, `language`, `status`, `created_at`, `id`) when `stage == "SUBMITTED"`.
- `key_warning`: `null`, or a message when voice-service is unreachable / returns `key_missing` / can't transcribe / no transcript.

---

## voice-service integration

| Backend call | voice-service endpoint | Fallback |
|---|---|---|
| audio processing | `POST /process-audio` | legacy `POST /process-voice` on 404/405/501; local keyword NLU on `key_missing`/unreachable; HTTP 200 + `key_warning` |
| TTS | `POST /speak` `{text, language}` | `bot_audio_base64: null` on any failure |

Category aliases are normalized (e.g. `garbage_collection`, `drainage_sewage`, `damaged_roads`, `streetlights`, `water_supply`, `other` → canonical labels). NLU fields are read from `data` envelopes and common key aliases (`transcript/text`, `detected_language/language`, `category/category_name/issue_type`, `location`, `duration`, `details`, `intent`, `reference_id`).

### Backwards-compatible proxies (legacy, kept)
- `POST /api/voice/identify` → `/identify-issue` (502 on voice-service error)
- `POST /api/voice/process` → `/process-voice` (JSON or multipart; 502)
- `POST /api/voice/tts` → `/tts` (`audio/mpeg` passthrough; 502)

---

## Tests

```bash
cd backend
python -m pytest test_backend.py -q      # 21 passed
```

`test_backend.py` (pytest, temp DB, network mocked) covers: all state transitions; confirm/deny in English + Telugu + Hindi + code-mixed; complaint creation + `CIV-2026-XXXX` + department mapping + `SUBMITTED`; status lookup + `PATCH`; session reset/persistence; **graceful fallback when voice-service is unreachable or returns `key_missing`**; no-key text mode; mocked voice-service happy path.

---

## Project layout (flat)

```
backend/
├── main.py          # Flask app, routes, conversation state machine, voice-service client
├── db.py            # SQLite init, schema, CRUD, seeds, sessions
├── test_backend.py  # pytest suite
├── Dockerfile
├── requirements.txt
├── .env             # backend environment (auto-loaded; gitignored; no secrets)
└── README.md
```
