"""pytest suite for CivicVoice backend.

Covers conversation state transitions, complaint creation, status lookup,
and graceful fallback when voice-service is unreachable or returns key_missing.

Run:  pytest test_backend.py   (from backend/, or `pytest backend/`)
"""

import io
import os
import tempfile

import pytest
import requests

# Use a throwaway DB before importing the app.
os.environ.setdefault(
    "SQLITE_DB_PATH", os.path.join(tempfile.mkdtemp(), "boot.db")
)

import db  # noqa: E402
import main  # noqa: E402

CONTRACT_KEYS = {
    "session_id", "transcript", "detected_language", "bot_text",
    "bot_audio_base64", "stage", "draft_complaint", "submitted_complaint",
    "key_warning",
}
DRAFT_KEYS = {"category", "department", "location", "duration", "details"}


class FakeResp:
    def __init__(self, status_code=200, payload=None, text="", headers=None,
                 content=b""):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}
        self.text = text or (payload and str(payload)) or ""
        self.headers = headers or {}
        self.content = content

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


def offline_post(*args, **kwargs):
    raise requests.ConnectionError("voice-service offline (test)")


class AuthedTestClient:
    """Thin wrapper around Flask test_client that injects a Bearer token."""
    def __init__(self, raw_client, token):
        self._raw = raw_client
        self._headers = {"Authorization": f"Bearer {token}"}

    def _merge(self, kwargs):
        headers = dict(self._headers)
        headers.update(kwargs.pop("headers", {}) or {})
        kwargs["headers"] = headers
        return kwargs

    def get(self, *args, **kwargs):
        return self._raw.get(*args, **self._merge(kwargs))

    def post(self, *args, **kwargs):
        return self._raw.post(*args, **self._merge(kwargs))

    def patch(self, *args, **kwargs):
        return self._raw.patch(*args, **self._merge(kwargs))


@pytest.fixture
def anon_client(tmp_path, monkeypatch):
    monkeypatch.setenv("SQLITE_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("VOICE_SERVICE_URL", "http://voice-service.test:5001")
    db.init_db()
    # No real network in tests; voice-service unreachable by default.
    monkeypatch.setattr(main.requests, "post", offline_post)
    # Disable real in-process TTS network in unit tests.
    monkeypatch.setattr(main, "_synthesize_edge_tts_base64", lambda *a, **k: None)
    monkeypatch.setattr(main, "_synthesize_gemini_tts_base64", lambda *a, **k: None)
    app = main.app
    app.config.update(TESTING=True)
    return app.test_client()


@pytest.fixture
def client(anon_client):
    resp = anon_client.post(
        "/api/auth/register",
        json={
            "name": "Test Citizen",
            "identifier": "citizen@example.com",
            "password": "password123",
        },
    )
    assert resp.status_code == 201
    token = resp.get_json()["token"]
    return AuthedTestClient(anon_client, token)


def say_text(client, session_id, text, language="en"):
    return client.post(
        "/api/chat/text",
        json={"session_id": session_id, "text": text, "language": language},
    )


def assert_contract(payload):
    assert CONTRACT_KEYS.issubset(payload.keys())
    assert DRAFT_KEYS.issubset(payload["draft_complaint"].keys())


# --------------------------------------------------------------------------
# Health
# --------------------------------------------------------------------------

def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "backend"
    assert "voice_service_url" in data


# --------------------------------------------------------------------------
# Seeds
# --------------------------------------------------------------------------

def test_seed_complaints_present(client):
    resp = client.get("/api/complaints")
    assert resp.status_code == 200
    complaints = resp.get_json()["complaints"]
    assert len(complaints) >= 3
    statuses = {c["status"] for c in complaints}
    assert statuses & {"In Progress", "Assigned", "Resolved"}
    assert all(c["reference_id"].startswith("CIV-2026-") for c in complaints)
    assert any("Guntur" in (c["location"] or "") for c in complaints)
    assert any("Vijayawada" in (c["location"] or "") for c in complaints)
    assert any("Hyderabad" in (c["location"] or "") for c in complaints)


# --------------------------------------------------------------------------
# Full conversation flow (state transitions + complaint creation)
# --------------------------------------------------------------------------

def test_full_text_flow_creates_complaint(client):
    sid = "flow-1"

    # START -> CONFIRM_ISSUE
    r = say_text(client, sid, "There is garbage near MG Road, Guntur")
    data = r.get_json()
    assert r.status_code == 200
    assert_contract(data)
    assert data["stage"] == "CONFIRM_ISSUE"
    assert data["draft_complaint"]["category"] == "Garbage Collection"
    assert data["draft_complaint"]["department"] == "Sanitation Department"
    assert "MG Road" in (data["draft_complaint"]["location"] or "")
    assert data["submitted_complaint"] is None
    assert data["session_id"] == sid

    # CONFIRM_ISSUE -> (location known) -> ASK_DURATION
    r = say_text(client, sid, "yes")
    data = r.get_json()
    assert data["stage"] == "ASK_DURATION"

    # ASK_DURATION -> ASK_DETAILS
    r = say_text(client, sid, "since 4 days")
    data = r.get_json()
    assert data["stage"] == "ASK_DETAILS"
    assert "4 days" in data["draft_complaint"]["duration"]

    # ASK_DETAILS -> CONFIRM_SUBMIT
    r = say_text(client, sid, "no")
    data = r.get_json()
    assert data["stage"] == "CONFIRM_SUBMIT"
    assert data["draft_complaint"]["details"] == "None provided"
    assert "submit" in data["bot_text"].lower()

    # CONFIRM_SUBMIT -> SUBMITTED + complaint created
    before = len(client.get("/api/complaints").get_json()["complaints"])
    r = say_text(client, sid, "yes")
    data = r.get_json()
    assert data["stage"] == "SUBMITTED"
    complaint = data["submitted_complaint"]
    assert complaint is not None
    assert complaint["reference_id"].startswith("CIV-2026-")
    assert len(complaint["reference_id"].split("CIV-2026-")[1]) == 4
    assert complaint["category"] == "Garbage Collection"
    assert complaint["department"] == "Sanitation Department"
    assert complaint["status"] == "Submitted"
    assert complaint["language"] == "en"

    after = client.get("/api/complaints").get_json()["complaints"]
    assert len(after) == before + 1
    assert any(c["reference_id"] == complaint["reference_id"] for c in after)

    # Session reset for the next report
    assert client.post("/api/session/reset",
                       json={"session_id": sid}).status_code == 200
    r = say_text(client, sid, "status")
    assert r.get_json()["stage"] == "START"


def test_ask_location_stage_when_missing(client):
    sid = "loc-1"
    say_text(client, sid, "There is a pothole on the road")
    r = say_text(client, sid, "yes")
    data = r.get_json()
    assert data["stage"] == "ASK_LOCATION"
    # raw reply accepted as location
    r = say_text(client, sid, "SG Road junction")
    data = r.get_json()
    assert data["stage"] == "ASK_DURATION"
    assert "SG Road" in data["draft_complaint"]["location"]


def test_category_mapping(client):
    cases = [
        ("kachra dump ho gaya", "Garbage Collection", "Sanitation Department"),
        ("drainage is blocked and overflowing", "Blocked Drainage",
         "Stormwater & Drainage Wing"),
        ("big pothole on the road", "Damaged Road", "Roads & Buildings Dept"),
        ("streetlight not working", "Broken Streetlight",
         "Electrical & Streetlight Wing"),
        ("no water supply today", "Water Supply", "Municipal Water Works"),
        ("చెత్త పోలిపెట్టారు", "Garbage Collection", "Sanitation Department"),
        ("నాలా మంకుగా ఉంది", "Blocked Drainage", "Stormwater & Drainage Wing"),
        ("सड़क पर गड्ढा है", "Damaged Road", "Roads & Buildings Dept"),
        ("बिजली की बत्ती नहीं जल रही", "Broken Streetlight",
         "Electrical & Streetlight Wing"),
        ("पानी नहीं आ रहा", "Water Supply", "Municipal Water Works"),
    ]
    for i, (text, category, department) in enumerate(cases):
        r = say_text(client, f"cat-{i}", text)
        data = r.get_json()
        assert data["stage"] == "CONFIRM_ISSUE", (text, data["bot_text"])
        assert data["draft_complaint"]["category"] == category, text
        assert data["draft_complaint"]["department"] == department, text


def test_unclear_input_no_guessing(client):
    r = say_text(client, "unclear-1", "hello there random words")
    data = r.get_json()
    assert data["stage"] == "START"
    assert data["draft_complaint"]["category"] is None
    assert data["submitted_complaint"] is None
    assert "repeat" in data["bot_text"].lower() or "didn't understand" in data["bot_text"].lower()


# --------------------------------------------------------------------------
# Confirmation handling (English + Telugu + Hindi + code-mixed)
# --------------------------------------------------------------------------

def test_confirm_issue_yes_variants(client):
    for i, word in enumerate(["yes", "ok", "avunu", "haan", "haanji", "sari",
                              "అవును", "हाँ", "correct"]):
        sid = f"confirm-{i}"
        say_text(client, sid, "there is a broken streetlight")
        r = say_text(client, sid, word, language="te" if word == "అవును" else
                     ("hi" if word == "हाँ" else "en"))
        assert r.get_json()["stage"] == "ASK_LOCATION", word


def test_confirm_issue_deny_resets(client):
    for i, word in enumerate(["no", "kaadu", "nahi", "కాదు", "नहीं", "wrong"]):
        sid = f"deny-{i}"
        say_text(client, sid, "there is a broken streetlight")
        r = say_text(client, sid, word)
        data = r.get_json()
        assert data["stage"] == "START", word
        assert data["draft_complaint"]["category"] is None, word


def test_confirm_submit_deny_does_not_submit(client):
    sid = "nosubmit"
    say_text(client, sid, "garbage is everywhere")
    say_text(client, sid, "yes")
    say_text(client, sid, "MG Road")
    say_text(client, sid, "2 days")
    say_text(client, sid, "nothing")
    before = len(client.get("/api/complaints").get_json()["complaints"])
    r = say_text(client, sid, "no")
    data = r.get_json()
    assert data["submitted_complaint"] is None
    after = len(client.get("/api/complaints").get_json()["complaints"])
    assert after == before


def test_confirmation_never_skipped(client):
    sid = "noskip"
    # Even with all slots in first sentence, still stops at CONFIRM_ISSUE
    r = say_text(client, sid, "garbage near MG Road since 4 days, it stinks")
    assert r.get_json()["stage"] == "CONFIRM_ISSUE"
    # and CONFIRM_SUBMIT before creating a ticket
    say_text(client, sid, "yes")
    say_text(client, sid, "no")  # no extra details
    r = say_text(client, sid, "yes")  # explicit final confirmation
    assert r.get_json()["stage"] == "SUBMITTED"


# --------------------------------------------------------------------------
# Status lookup
# --------------------------------------------------------------------------

def test_check_status_intent(client):
    r = say_text(client, "status-1", "what is my complaint status?")
    data = r.get_json()
    assert data["stage"] == "START"
    assert "CIV-2026-" in data["bot_text"]
    assert "status" in data["bot_text"].lower()


def test_check_status_by_reference_id(client):
    r = say_text(client, "status-2", "status of CIV-2026-0001")
    data = r.get_json()
    assert "CIV-2026-0001" in data["bot_text"]
    assert data["stage"] == "START"


def test_api_complaint_by_reference(client):
    ref = client.get("/api/complaints").get_json()["complaints"][0]["reference_id"]
    assert client.get(f"/api/complaints/{ref}").status_code == 200
    # case-insensitive
    assert client.get(f"/api/complaints/{ref.lower()}").status_code == 200
    assert client.get("/api/complaints/CIV-2026-9999").status_code == 404


def test_patch_status(client):
    ref = "CIV-2026-0001"
    r = client.patch(f"/api/complaints/{ref}/status", json={"status": "Resolved"})
    assert r.status_code == 200
    assert r.get_json()["complaint"]["status"] == "Resolved"
    assert client.get(f"/api/complaints/{ref}").get_json()["complaint"]["status"] == "Resolved"
    # invalid status rejected
    r = client.patch(f"/api/complaints/{ref}/status", json={"status": "Bogus"})
    assert r.status_code == 400
    # unknown reference
    r = client.patch("/api/complaints/CIV-2026-9999/status",
                     json={"status": "Resolved"})
    assert r.status_code == 404


# --------------------------------------------------------------------------
# Session reset + persistence
# --------------------------------------------------------------------------

def test_session_reset(client):
    sid = "reset-1"
    say_text(client, sid, "garbage problem")
    assert client.post("/api/session/reset", json={"session_id": sid}).status_code == 200
    r = say_text(client, sid, "status")
    # reset session + 'status' intent -> still works from START
    assert r.get_json()["stage"] == "START"
    r = say_text(client, sid, "hello")
    assert r.get_json()["stage"] == "START"


def test_session_persists_across_requests(client):
    sid = "persist-1"
    say_text(client, sid, "water supply problem")
    r = say_text(client, sid, "yes")
    assert r.get_json()["draft_complaint"]["category"] == "Water Supply"


# --------------------------------------------------------------------------
# Graceful fallback when voice-service is unreachable / key_missing
# --------------------------------------------------------------------------

def _voice_post(client, sid="v1", **form):
    data = {"session_id": sid, "language": "auto"}
    data.update(form)
    data.setdefault("audio", (io.BytesIO(b"fake-audio-bytes"), "audio.webm"))
    return client.post("/api/chat/voice", data=data,
                       content_type="multipart/form-data")


def test_voice_unreachable_graceful(client, monkeypatch):
    monkeypatch.setattr(main.requests, "post", offline_post)
    r = _voice_post(client, sid="voice-unreachable")
    assert r.status_code == 200
    data = r.get_json()
    assert_contract(data)
    assert data["key_warning"]  # non-null warning
    assert data["stage"] == "START"  # unchanged
    assert data["submitted_complaint"] is None
    # voice-service is unreachable; TTS audio is optional (nullable)


def test_voice_key_missing_graceful(client, monkeypatch):
    def key_missing_post(url, *args, **kwargs):
        return FakeResp(status_code=503, payload={"status": "key_missing"},
                        text='{"status": "key_missing"}')
    monkeypatch.setattr(main.requests, "post", key_missing_post)
    r = _voice_post(client, sid="voice-key-missing")
    assert r.status_code == 200
    data = r.get_json()
    assert_contract(data)
    assert data["key_warning"]
    assert "key_missing" in data["key_warning"] or "key" in data["key_warning"].lower()
    assert data["stage"] == "START"


def test_voice_key_missing_status_200_no_crash_on_speak(client, monkeypatch):
    def key_missing_post(url, *args, **kwargs):
        return FakeResp(status_code=200, payload={"status": "key_missing"},
                        text="key_missing")
    monkeypatch.setattr(main.requests, "post", key_missing_post)
    r = _voice_post(client, sid="voice-km2")
    assert r.status_code == 200
    assert r.get_json()["key_warning"]


def test_text_mode_works_without_gemini_key(client, monkeypatch):
    # voice-service fully offline; pure-text flow must still complete.
    monkeypatch.setattr(main.requests, "post", offline_post)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    sid = "nokey"
    assert say_text(client, sid, "streetlight not working").get_json()["stage"] == "CONFIRM_ISSUE"
    assert say_text(client, sid, "yes").get_json()["stage"] == "ASK_LOCATION"
    assert say_text(client, sid, "MG Road").get_json()["stage"] == "ASK_DURATION"
    assert say_text(client, sid, "2 days").get_json()["stage"] == "ASK_DETAILS"
    assert say_text(client, sid, "nothing").get_json()["stage"] == "CONFIRM_SUBMIT"
    data = say_text(client, sid, "yes").get_json()
    assert data["stage"] == "SUBMITTED"
    assert data["submitted_complaint"]["reference_id"].startswith("CIV-2026-")


# --------------------------------------------------------------------------
# voice-service happy path (mocked)
# --------------------------------------------------------------------------

def test_voice_with_mocked_voice_service(client, monkeypatch):
    def ok_post(url, *args, **kwargs):
        if url.endswith("/speak") or url.endswith("/tts"):
            return FakeResp(status_code=200, payload={}, headers={})
        return FakeResp(
            status_code=200,
            payload={
                "status": "success",
                "transcript": "there is no water supply in my area",
                "detected_language": "en",
                "data": {"category": "water_supply"},
            },
            headers={},
        )
    monkeypatch.setattr(main.requests, "post", ok_post)
    r = _voice_post(client, sid="voice-ok")
    data = r.get_json()
    assert r.status_code == 200
    assert data["transcript"] == "there is no water supply in my area"
    assert data["stage"] == "CONFIRM_ISSUE"
    assert data["draft_complaint"]["category"] == "Water Supply"
    assert data["key_warning"] in (None, "") or data["key_warning"]


# --------------------------------------------------------------------------
# Authentication & Route Protection
# --------------------------------------------------------------------------

def test_protected_routes_require_login(anon_client):
    assert anon_client.get("/api/complaints").status_code == 401
    assert anon_client.post("/api/chat/text", json={"text": "hello"}).status_code == 401
    assert anon_client.post("/api/chat/voice").status_code == 401
    assert anon_client.post("/api/session/reset", json={"session_id": "s1"}).status_code == 401
    assert anon_client.get("/api/auth/me").status_code == 401


def test_register_and_login_with_mobile_and_email(anon_client):
    # Register with +91 formatted mobile number
    r = anon_client.post(
        "/api/auth/register",
        json={
            "name": "Ramesh Kumar",
            "identifier": "+91 98765-43210",
            "password": "secret123",
            "confirm_password": "secret123",
        },
    )
    assert r.status_code == 201
    body = r.get_json()
    assert body["user"]["mobile"] == "9876543210"
    assert body["user"]["role"] == "citizen"
    assert body["token"]

    # Duplicate mobile -> 409
    dup = anon_client.post(
        "/api/auth/register",
        json={
            "name": "Another User",
            "identifier": "9876543210",
            "password": "secret123",
        },
    )
    assert dup.status_code == 409

    # Login with normalized mobile
    login_r = anon_client.post(
        "/api/auth/login",
        json={"identifier": "9876543210", "password": "secret123"},
    )
    assert login_r.status_code == 200
    token = login_r.get_json()["token"]

    me_r = anon_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_r.status_code == 200
    assert me_r.get_json()["user"]["name"] == "Ramesh Kumar"

    # Logout revokes token
    anon_client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert anon_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_register_and_login_edge_cases(anon_client):
    # Invalid 9-digit and 11-digit mobile numbers -> 400
    r1 = anon_client.post(
        "/api/auth/register",
        json={"name": "Sita", "identifier": "123456789", "password": ""},
    )
    assert r1.status_code == 400

    r1b = anon_client.post(
        "/api/auth/register",
        json={"name": "Sita", "identifier": "12345678901", "password": ""},
    )
    assert r1b.status_code == 400

    # Leading 0 on 11-digit mobile is normalized to 10 digits
    r_zero = anon_client.post(
        "/api/auth/register",
        json={"name": "Zero Lead", "identifier": "09123456789", "password": ""},
    )
    assert r_zero.status_code == 201
    assert r_zero.get_json()["user"]["mobile"] == "9123456789"

    # Password mismatch
    r3 = anon_client.post(
        "/api/auth/register",
        json={
            "name": "Sita",
            "identifier": "sita@example.com",
            "password": "password1",
            "confirm_password": "password2",
        },
    )
    assert r3.status_code == 400

    # Wrong login password
    anon_client.post(
        "/api/auth/register",
        json={"name": "Sita", "identifier": "sita@example.com", "password": "password1"},
    )
    bad = anon_client.post(
        "/api/auth/login",
        json={"identifier": "sita@example.com", "password": "wrongpassword"},
    )
    assert bad.status_code == 401

    # Seeded Sumukh account login works (10-digit mobile)
    sumukh = anon_client.post(
        "/api/auth/login",
        json={"identifier": "7382452220", "password": "vmts2006"},
    )
    assert sumukh.status_code == 200
    assert sumukh.get_json()["user"]["name"] == "Sumukh"


def test_complaints_scope_mine_and_active(anon_client):
    r1 = anon_client.post(
        "/api/auth/register",
        json={"name": "User One", "identifier": "u1@example.com", "password": "password1"},
    )
    t1 = r1.get_json()["token"]
    c1 = AuthedTestClient(anon_client, t1)

    r2 = anon_client.post(
        "/api/auth/register",
        json={"name": "User Two", "identifier": "u2@example.com", "password": "password1"},
    )
    t2 = r2.get_json()["token"]
    c2 = AuthedTestClient(anon_client, t2)

    # User 1 submits a complaint
    say_text(c1, "s-u1", "garbage near Park Street")
    say_text(c1, "s-u1", "yes")
    say_text(c1, "s-u1", "2 days")
    say_text(c1, "s-u1", "no")
    submitted = say_text(c1, "s-u1", "yes").get_json()["submitted_complaint"]
    ref = submitted["reference_id"]

    # User 1 sees it in scope=mine; User 2 does not
    u1_mine = c1.get("/api/complaints?scope=mine").get_json()["complaints"]
    u2_mine = c2.get("/api/complaints?scope=mine").get_json()["complaints"]
    assert any(x["reference_id"] == ref for x in u1_mine)
    assert not any(x["reference_id"] == ref for x in u2_mine)

    # scope=active excludes Resolved complaints
    active = c2.get("/api/complaints?scope=active").get_json()["complaints"]
    assert all(x["status"] != "Resolved" for x in active)
    assert any(x["reference_id"] == ref for x in active)


def test_telugu_flow_and_direct_form_apis(client):
    # Telugu end-to-end flow
    r1 = say_text(client, "te-1", "మా కాలనీలో చెత్త నాలుగు రోజులుగా ఎవరూ తీయలేదు", language="te")
    d1 = r1.get_json()
    assert d1["stage"] == "CONFIRM_ISSUE"
    assert d1["detected_language"] == "te"
    assert d1["draft_complaint"]["category"] == "Garbage Collection"
    assert "సరైనదేనా" in d1["bot_text"]

    # Confirm in Telugu -> should advance past location/duration if extracted, or ask next missing
    r2 = say_text(client, "te-1", "అవును", language="te")
    d2 = r2.get_json()
    assert d2["stage"] in ("ASK_LOCATION", "ASK_DURATION", "ASK_DETAILS")
    if d2["stage"] == "ASK_LOCATION":
        d2 = say_text(client, "te-1", "విద్యానగర్", language="te").get_json()
    if d2["stage"] == "ASK_DURATION":
        d2 = say_text(client, "te-1", "నాలుగు రోజులు", language="te").get_json()
    assert d2["stage"] == "ASK_DETAILS"
    d3 = say_text(client, "te-1", "ఏమీ లేదు", language="te").get_json()
    assert d3["stage"] == "CONFIRM_SUBMIT"
    assert d3["draft_complaint"]["details"] == "None provided"
    d4 = say_text(client, "te-1", "అవునండి", language="te").get_json()
    assert d4["stage"] == "SUBMITTED"
    assert d4["submitted_complaint"]["language"] == "te"

    # Field extraction + direct form submission API
    ex = client.post(
        "/api/voice/extract-fields",
        json={"text": "Garbage near MG Road for 4 days", "language": "en"},
    )
    assert ex.status_code == 200
    ex_data = ex.get_json()
    assert ex_data["category"] == "Garbage Collection"
    assert ex_data["issue_valid"] is True
    assert "MG Road" in (ex_data["location"] or "")
    assert ex_data["location_valid"] is True
    assert "4 days" in (ex_data["duration"] or "")
    assert ex_data["duration_valid"] is True

    # Vague / random inputs must be rejected
    bad_issue = client.post(
        "/api/voice/extract-fields",
        json={"text": "hello testing something random", "language": "en"},
    ).get_json()
    assert bad_issue["issue_valid"] is False

    bad_loc = client.post(
        "/api/voice/extract-fields",
        json={"text": "my home", "language": "en"},
    ).get_json()
    assert bad_loc["location_valid"] is False

    bad_loc_te = client.post(
        "/api/voice/extract-fields",
        json={"text": "మా ఇల్లు", "language": "te"},
    ).get_json()
    assert bad_loc_te["location_valid"] is False

    bad_dur = client.post(
        "/api/voice/extract-fields",
        json={"text": "random words", "language": "en"},
    ).get_json()
    assert bad_dur["duration_valid"] is False

    direct = client.post(
        "/api/complaints/direct",
        json={
            "category": "Water Supply",
            "location": "Ring Road Ward 12",
            "duration": "3 days",
            "details": "Low pressure in morning",
            "language": "en",
        },
    )
    assert direct.status_code == 201
    created = direct.get_json()["complaint"]
    assert created["reference_id"].startswith("CIV-2026-")
    assert created["department"] == "Municipal Water Works"

    # Direct form rejects vague location / invalid duration
    bad_direct_loc = client.post(
        "/api/complaints/direct",
        json={"category": "Water Supply", "location": "my home", "duration": "3 days"},
    )
    assert bad_direct_loc.status_code == 400

    bad_direct_dur = client.post(
        "/api/complaints/direct",
        json={"category": "Water Supply", "location": "MG Road", "duration": "random"},
    )
    assert bad_direct_dur.status_code == 400
