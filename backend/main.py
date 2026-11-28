"""CivicVoice Flask backend.

Voice-first civic complaint prototype for citizens in India (Telugu, Hindi,
English, and code-mixed speech). Deterministic per-session conversation state
machine that asks one question at a time and never skips confirmation.

Services:
  * backend       : this app (port 5000)
  * voice-service : VOICE_SERVICE_URL (default http://voice-service:5001)
  * SQLite        : SQLITE_DB_PATH (default ./civic.db, /data/civic.db in Docker)
"""

import base64
import os
import re
import uuid

import requests
from flask import Flask, Response, jsonify, request
from flask_cors import CORS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _load_dotenv():
    """Load backend/.env into os.environ (no external dependency).

    Real environment variables always win; existing keys are not overridden.
    """
    path = os.path.join(BASE_DIR, ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].lstrip()
            if "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            if key:
                os.environ.setdefault(key, value)


_load_dotenv()

import db  # noqa: E402  (must run after .env is loaded)

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

VOICE_SERVICE_URL = os.getenv("VOICE_SERVICE_URL", "http://voice-service:5001").rstrip("/")

UNCLEAR_MESSAGE = (
    "Sorry, I didn't understand. Please repeat clearly in Telugu, Hindi, "
    "or English."
)

# --------------------------------------------------------------------------
# Language + intent vocabularies (English + Telugu + Hindi + Tenglish/Hinglish)
# --------------------------------------------------------------------------

TE_SCRIPT = re.compile("[ఀ-౿]")
HI_SCRIPT = re.compile("[ऀ-ॿ]")

CONFIRM_WORDS = [
    # English
    "yes", "yeah", "yep", "yup", "correct", "right", "ok", "okay", "sure",
    "confirm", "confirmed", "submit", "submitted", "proceed", "continue",
    "go ahead", "done", "agreed", "agree", "fine", "alright", "perfect",
    "exactly", "that is correct", "thats correct", "yes please",
    # Telugu (script + transliteration)
    "avunu", "avunandi", "avunu andi", "aunu", "ayya", "sari", "seri", "sare",
    "saree", "barabari", "theek", "thik", "theek ga", "sachchu", "satyam",
    "nijam", "nijanga", "అవును", "అవునండి", "సరి", "సరే", "నిజం",
    "ఒప్పుకుంటున్నాను", "సరిగ్గా", "హా", "ఓకే",
    # Hindi (script + transliteration)
    "haan", "haanji", "han", "hanji", "ji", "theek hai", "thik hai", "thik",
    "sahi", "sahi hai", "bilkul", "ji haan", "acha", "accha",
    "हाँ", "हां", "जी", "ठीक है", "सही", "बिल्कुल", "जी हाँ", "अच्छा", "ओके",
]

DENY_WORDS = [
    # English
    "no", "nope", "nah", "not", "wrong", "incorrect", "deny", "cancel",
    "stop", "reset", "restart", "redo", "not correct", "not right",
    "not submit", "dont submit", "do not submit", "negative",
    # Telugu
    "kaadu", "kadu", "kaadhu", "kadhu", "kad", "venda", "vendam", "ledu",
    "ledhu", "illa", "illai", "sari kaadu", "sariga ledu", "vaddu",
    "కాదు", "వద్దు", "లేదు", "ఇల్లా కాదు", "సరికాదు", "తప్పు", "రద్దు",
    # Hindi
    "nahi", "nahin", "naa", "nai", "galat", "galat hai", "nahi sahi",
    "radd", "नहीं", "नही", "ना", "गलत", "गलत है", "रद्द", "नहीं सही",
]

NOTHING_WORDS = [
    "no", "nope", "none", "nothing", "nothing else", "nil", "nill", "na",
    "n/a", "no details", "nothing more", "no extra", "no extra details",
    "skip", "ledu", "ledhu", "kanidi", "kaina", "kaine", "లేదు", "లేదే",
    "nahi", "nahin", "kuch nahi", "kuchh nahi", "kuch bhi nahi", "koi nahi",
    "कुछ नहीं", "कुछ नही", "नहीं", "कोई नहीं", "कुछ भी नहीं",
]

CHECK_STATUS_WORDS = [
    "status", "track", "tracking", "where is my", "my complaint status",
    "complaint status", "my ticket", "my ticket status", "reference",
    "reference id", "reference number", "ticket id", "ticket number",
    "complaint id", "check my complaint", "check status", "update on my",
    "follow up", "follow-up",
    # Telugu / Hindi
    "vadali", "vaadali", "vaadu", "dharyapetta", "sthiti", "tanikeepetta",
    "స్థితి", "తనిఖీ", "నా ఫిర్యాదు", "ఫిర్యాదు స్థితి",
    "steetas", "स्थिति", "स्टेटस", "जांच", "मेरी शिकायत",
    "kahan hai", "kidhar hai", "कहाँ है", "कहां है", "किधर है",
]

REFERENCE_RE = re.compile(r"CIV-2026-\d{4}", re.IGNORECASE)

CATEGORY_KEYWORDS = {
    "Garbage Collection": [
        "garbage", "trash", "waste", "rubbish", "litter", "littering", "dump",
        "dumping", "dustbin", "bin", "kachra", "kachre", "kachada", "kooda",
        "kuda", "safai", "gandagi", "unclean", "not collected", "not collecting",
        "chettha", "chetta", "chetha", "duste", "aparishubhrata", "చెత్త",
        "కచరా", "అపరిశుభ్రత", "చెత్తకుండీ", "వ్యర్థాలు", "త్యాగం",
        "kaccha", "कचरा", "कूड़ा", "कच्चा", "गंदगी", "सफाई", "रद्दी",
    ],
    "Blocked Drainage": [
        "drain", "drains", "drainage", "sewer", "sewage", "gutter", "gutters",
        "blocked", "clogged", "choked", "overflow", "overflowing", "waterlogged",
        "waterlogging", "nala", "naala", "naali", "naalla", "nali", "nalla",
        "ditch", "manhole", "gully", "stormwater",
        "నాలా", "నాలలు", "కాలువ", "కాలువలు", "మురికి నీళ్ళు", "డ్రైనేజీ",
        "మంకు", "ముడత", "sever", "नाली", "नाला", "सीवर", "सीवेज", "ड्रेनेज",
        "ढक्कन", "दलदल",
    ],
    "Damaged Road": [
        "road", "roads", "pothole", "potholes", "pavement", "footpath",
        "crack", "cracked", "cracks", "broken road", "damaged road",
        "speed breaker", "speedbreaker", "khadda", "kadda", "khada", "gadda",
        "gaddha", "gadha", "kali", "trench",
        "gunta", "guntalu", "రోడ్డు", "రోడ్డులు", "గుంత", "గుంతలు", "దారి",
        "కాలిదారి", "ఫుట్‌పాత్", "sadak", "sadk", "rasta", "raasta", "gaddha",
        "सड़क", "रास्ता", "गड्ढा", "गड्ढे", "खड्डा", "फुटपाथ",
    ],
    "Broken Streetlight": [
        "streetlight", "street light", "street-light", "streetlights",
        "street lights", "lamp", "lamppost", "light pole", "pole light",
        "flickering", "dark", "no light", "lights not working",
        "bulb", "broken light", "light", "lights",
        "veedhi deepam", "veedi dipam", "dipam", "dipalu", "vijju", "vijj",
        "వీధి దీపం", "వీధి దీధి", "దీపం", "వెలుగు", "లేని చీకటి", "బత్తీ",
        "లైట్", "స్ట్రీట్ లైట్", "వెలగడం లేదు", "వెలగలేదు", "చీకటి",
        "batti", "battiyan", "prakash", "bijli ki batti",
        "बत्ती", "बिजली", "लाइट", "स्ट्रीट लाइट", "अंधेरा",
    ],
    "Water Supply": [
        "water", "tap", "taps", "water supply", "no water", "water shortage",
        "pipeline", "pipe", "piped water", "drinking water", "supply",
        "water tank", "borewell", "bore well", "tanker", "leakage", "leak",
        "water cut",
        "neellu", "neeru", "niru", "nillu", "నీళ్ళు", "నీరు", "నీటి",
        "నీటి సరఫరా", "కుళాయి", "పైప్‌లైన్", "తాగునీరు", "ధరాగరి",
        "paani", "pani", "jal", "पानी", "जल", "पाइप", "टैंक",
        "पानी की सप्लाई", "पेयजल", "नल",
    ],
}

CATEGORY_ALIASES = {
    "garbage_collection": "Garbage Collection",
    "garbage": "Garbage Collection",
    "waste": "Garbage Collection",
    "sanitation": "Garbage Collection",
    "drainage_sewage": "Blocked Drainage",
    "drainage": "Blocked Drainage",
    "blocked_drainage": "Blocked Drainage",
    "sewer": "Blocked Drainage",
    "sewage": "Blocked Drainage",
    "damaged_roads": "Damaged Road",
    "damaged_road": "Damaged Road",
    "road_damage": "Damaged Road",
    "pothole": "Damaged Road",
    "streetlights": "Broken Streetlight",
    "streetlight": "Broken Streetlight",
    "broken_streetlight": "Broken Streetlight",
    "street_light": "Broken Streetlight",
    "water_supply": "Water Supply",
    "water": "Water Supply",
    "other": "Other",
}

# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def _word_pattern(word):
    return r"(?<!\w)" + re.escape(word.lower()) + r"(?!\w)"


def _contains_phrase(text, phrase):
    return re.search(_word_pattern(phrase), text.lower()) is not None


def _matches_any(text, words):
    t = (text or "").lower()
    return any(_contains_phrase(t, w) for w in words)


def _normalized(text):
    t = re.sub(r"[^\w\s]", " ", (text or "").lower(), flags=re.UNICODE)
    return re.sub(r"\s+", " ", t).strip()


_NOTHING_NORMALIZED = {_normalized(w) for w in NOTHING_WORDS}


def _is_nothing(text):
    return _normalized(text) in _NOTHING_NORMALIZED


def detect_language(text, requested="auto", fallback="en"):
    requested = (requested or "auto").strip().lower()
    if requested in ("te", "hi", "en"):
        return requested
    text = text or ""
    if TE_SCRIPT.search(text):
        return "te"
    if HI_SCRIPT.search(text):
        return "hi"
    return fallback if fallback in ("te", "hi", "en") else "en"


def normalize_category(value):
    if not value:
        return None
    v = str(value).strip()
    if v in db.CATEGORIES:
        return v
    key = re.sub(r"[\s\-]+", "_", v.lower())
    if key in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[key]
    for label in db.CATEGORIES:
        if label.lower() == v.lower():
            return label
    return None


def classify_category(text):
    """Keyword-scoring classifier (English + Telugu/Hindi + code-mixed)."""
    t = (text or "").lower()
    if not t.strip():
        return None
    scores = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if _contains_phrase(t, kw):
                score += 1 + len(kw) // 6
        if score:
            scores[category] = score
    if not scores:
        return None
    order = list(db.CATEGORIES.keys())
    best = sorted(scores.items(), key=lambda kv: (-kv[1], order.index(kv[0])))
    return best[0][0]


def classify_intent(text, stage):
    """Built-in intent detection when voice-service NLU is absent."""
    t = (text or "").strip().lower()
    if not t:
        return "unclear"

    # Confirmation/denial only mean something when we asked a yes/no question.
    if stage in ("CONFIRM_ISSUE", "CONFIRM_SUBMIT"):
        # denial checked first ("not correct" contains "correct")
        if (_matches_any(t, DENY_WORDS) or _matches_any(t, NOTHING_WORDS)
                or _is_nothing(t)):
            return "deny"
        if _matches_any(t, CONFIRM_WORDS):
            return "confirm"
        return "unclear"

    if stage in ("START", "SUBMITTED"):
        if REFERENCE_RE.search(text or "") or _matches_any(t, CHECK_STATUS_WORDS):
            return "check_status"
        if classify_category(t):
            return "report"
        return "unclear"

    # Slot-filling stages (ASK_LOCATION / ASK_DURATION / ASK_DETAILS):
    # intent is ignored downstream; report provided content.
    return "provide_info"


def _norm_intent(value, stage, transcript):
    if not value:
        return classify_intent(transcript, stage)
    v = str(value).strip().lower().replace("-", "_").replace(" ", "_")
    if v in ("confirm", "yes", "affirm", "affirmative", "submit", "accept",
             "proceed", "ok", "okay"):
        return "confirm"
    if v in ("deny", "no", "negative", "cancel", "reset", "reject", "redo",
             "restart"):
        return "deny"
    if v in ("check_status", "status", "track", "tracking", "status_check"):
        return "check_status"
    if v in ("unclear", "unknown", "none", "noise", "silence", "repeat"):
        return "unclear"
    if v in ("report", "new_complaint", "complaint", "civic_issue",
             "report_issue", "new_issue"):
        return "report"
    return classify_intent(transcript, stage)


DURATION_PATTERNS = [
    r"\d+\s*(?:days|day|din|roju|rojulu|రోజు|రోజులు|దినాలు|దిన|दिन|दिनों|रोज़|रोज)",
    r"\d+\s*(?:weeks|week|vaara|varalu|వారం|వారాలు|हफ्ता|हफ्ते|सप्ताह)",
    r"\d+\s*(?:months|month|maasam|maasamulu|నెల|నెలలు|మాసం|महीना|महीने|महीनों)",
    r"\d+\s*(?:hours|hour|gantalu|gantha|గంట|గంటలు|घंटा|घंटे|घंटों)",
    r"\d+\s*(?:years|year|sanvatsaram|సంవత్సరం|సంవత్సరాలు|साल|वर्ष)",
    r"since\s+(?:yesterday|today|morning|last\s+week|last\s+month|last\s+night)",
    r"since\s+\w+",
    r"for\s+\d+\s*\w+",
    r"(?:yesterday|today|last\s+week|last\s+month|this\s+week|this\s+morning)",
    r"(?:ninna|నిన్న|ఈరోజు|ఇవాళ|kal\s+se|aaj\s+se|आज\s+से|कल\s+से)",
]

_LOCATION_STOPWORDS = {
    "the", "a", "an", "my", "our", "this", "that", "there", "here", "it",
    "since", "for", "and", "but", "because", "where", "nearby", "area",
    "not", "is", "are", "was", "no", "at", "in", "on", "near",
}

_LOCATION_RE = re.compile(
    r"\b(?:at|near|in|on|@)\s+(?:the\s+|a\s+|an\s+|my\s+|our\s+)?"
    r"([A-Za-z][A-Za-z0-9 \-.'/]{1,48})",
    re.IGNORECASE,
)
_WARD_RE = re.compile(r"\b(ward|sector|block|lane|cross|colony)\s*[\w\-]+", re.IGNORECASE)

_TRAILING_SPLIT_RE = re.compile(
    r"\b(?:since|for|and|but|because|there|where|in|at|on)\b", re.IGNORECASE
)

# Generic words that are not concrete locations on their own.
_GENERIC_LOCATION_WORDS = {
    "road", "street", "lane", "area", "place", "location", "here", "there",
    "roadside", "path", "drain", "drainage", "garbage", "water", "light",
}


def extract_duration(text):
    if not text:
        return None
    for pat in DURATION_PATTERNS:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            return m.group(0).strip()
    return None


def extract_location(text):
    """Best-effort location extraction; None when nothing reliable found."""
    if not text:
        return None
    t = text.strip()
    loc = None
    m = _LOCATION_RE.search(t)
    if m:
        loc = m.group(1)
    if not loc:
        m_ward = _WARD_RE.search(t)
        if m_ward:
            loc = m_ward.group(0)
    if not loc:
        return None
    loc = re.split(r"[.,;!?\n]", loc)[0]
    loc = _TRAILING_SPLIT_RE.split(loc)[0]
    parts = loc.strip().split()
    while parts and parts[0].lower() in _LOCATION_STOPWORDS:
        parts.pop(0)
    while parts and parts[-1].lower() in _LOCATION_STOPWORDS:
        parts.pop()
    loc = " ".join(parts).strip(" -'/.")
    if len(loc) < 2 or loc.lower() in _LOCATION_STOPWORDS:
        return None
    if loc.lower() in _GENERIC_LOCATION_WORDS:
        return None
    return loc


def clean_location_reply(text):
    """At ASK_LOCATION: accept raw reply; strip markers/punctuation."""
    if not text:
        return None
    t = text.strip()
    t = re.sub(r"^(?:no|not)[,.\-:\s]+", "", t, flags=re.IGNORECASE)
    t = re.sub(r"^(?:at|near|in|on|it is|it's|its|the location is|location|@)\s+",
               "", t, flags=re.IGNORECASE)
    t = re.split(r"[,.;!?\n]", t)[0].strip().strip(" -'/.")
    if len(t) < 2 or t.lower() in _LOCATION_STOPWORDS:
        return None
    if _is_nothing(t):
        return None
    return t


def clean_details_reply(text):
    """At ASK_DETAILS: negation -> 'None provided'."""
    if not text or not text.strip():
        return "None provided"
    if _is_nothing(text):
        return "None provided"
    t = text.strip()
    t = re.sub(r"^(?:no|nothing|none|nope)[,.\-:\s]+(?=\S)", "", t,
               flags=re.IGNORECASE)
    return t.strip() or "None provided"


# --------------------------------------------------------------------------
# voice-service integration (all failures are graceful)
# --------------------------------------------------------------------------

def _key_missing(body_text):
    if not body_text:
        return False
    t = body_text.lower()
    return ("key_missing" in t or "key missing" in t or "api key" in t
            or "apikey" in t or "gemini_api_key" in t)


def _safe_json(resp):
    try:
        return resp.json()
    except (ValueError, AttributeError):
        return None


def _unwrap_voice_payload(payload):
    if not isinstance(payload, dict):
        return {}
    inner = dict(payload)
    if isinstance(payload.get("data"), dict):
        inner.update(payload["data"])
    return inner


def call_voice_service_process_audio(audio_file, stage, language):
    """POST multipart audio to voice-service; returns (nlu_dict|None, warning)."""
    data = {"stage": stage, "current_stage": stage, "language": language}
    audio_bytes = audio_file.read()
    filename = audio_file.filename or "audio.webm"
    mimetype = audio_file.mimetype or "audio/webm"

    def attempt(url, field_name):
        return requests.post(
            url, data=data, files={field_name: (filename, audio_bytes, mimetype)},
            timeout=30,
        )

    resp = None
    warning = None
    # Primary: /process-audio (spec). Legacy fallback: /process-voice.
    try:
        resp = attempt(VOICE_SERVICE_URL + "/process-audio", "audio")
    except requests.RequestException as exc:
        warning = (f"voice-service unreachable; using local fallback "
                   f"({exc.__class__.__name__})")

    if resp is not None:
        body = resp.text or ""
        parsed = _safe_json(resp)
        if _key_missing(body) or (
            isinstance(parsed, dict)
            and str(parsed.get("status", "")).lower() == "key_missing"
        ):
            return None, "voice-service returned key_missing; using local fallback"
        if resp.status_code in (404, 405, 501):
            resp = None  # endpoint not available; try legacy name
        elif resp.status_code >= 400:
            return None, f"voice-service error {resp.status_code}; using local fallback"

    if resp is None and warning is None:
        try:
            resp = attempt(VOICE_SERVICE_URL + "/process-voice", "file")
        except requests.RequestException as exc:
            warning = (f"voice-service unreachable; using local fallback "
                       f"({exc.__class__.__name__})")

    if resp is None:
        return None, warning or "voice-service unreachable; using local fallback"
    if resp.status_code >= 400:
        return None, warning or f"voice-service error {resp.status_code}; using local fallback"

    payload = _safe_json(resp)
    if payload is None:
        return None, "voice-service returned invalid response; using local fallback"
    if (str(payload.get("status", "")).lower() == "key_missing"
            or "key_missing" in (resp.text or "").lower()):
        return None, "voice-service returned key_missing; using local fallback"
    if str(payload.get("status", "")).lower() == "notice":
        warning = payload.get("message") or "voice-service could not transcribe audio"
    return _unwrap_voice_payload(payload), warning


def call_voice_service_speak(text, language):
    """POST /speak; return base64 audio, or None on any failure."""
    if not text or not text.strip():
        return None
    payload = {"text": text, "language": language}
    for endpoint in ("/speak",):
        try:
            resp = requests.post(VOICE_SERVICE_URL + endpoint, json=payload, timeout=20)
        except requests.RequestException:
            continue
        if resp.status_code >= 400:
            continue
        content_type = (resp.headers.get("content-type") or "").lower()
        parsed = _safe_json(resp)
        if isinstance(parsed, dict):
            inner = _unwrap_voice_payload(parsed)
            for key in ("audio_base64", "bot_audio_base64", "audio"):
                if inner.get(key):
                    return inner[key]
        if "audio" in content_type and resp.content:
            return base64.b64encode(resp.content).decode("ascii")
    return None


# --------------------------------------------------------------------------
# Conversation state machine
# --------------------------------------------------------------------------

def _draft_view(draft):
    return {
        "category": draft.get("category"),
        "department": draft.get("department"),
        "location": draft.get("location"),
        "duration": draft.get("duration"),
        "details": draft.get("details"),
    }


def _set_category(draft, category):
    draft["category"] = category
    draft["department"] = db.CATEGORIES.get(category, db.CATEGORIES["Other"])


def _advance_after_confirm(session):
    """First missing required field: location -> duration -> details."""
    draft = session["draft"]
    if not (draft.get("location") or "").strip():
        return "ASK_LOCATION", (
            "I understand. Where is this happening? Please tell me the "
            "street, ward, or landmark."
        )
    if not (draft.get("duration") or "").strip():
        return "ASK_DURATION", (
            "How long has this problem been going on? For example, "
            "'4 days' or 'since yesterday'."
        )
    return "ASK_DETAILS", (
        "Would you like to add any additional details? If not, say 'no'."
    )


def _status_reply(reference_id=None):
    complaint = db.get_complaint(reference_id) if reference_id else db.latest_complaint()
    if complaint is None:
        return (
            "I couldn't find any complaint matching that reference. "
            "You can check your reference number, or tell me about a new issue."
        )
    return (
        f"Complaint {complaint['reference_id']} ({complaint['category']} at "
        f"{complaint['location']}) status is '{complaint['status']}', handled "
        f"by {complaint['department']}. You can ask for updates anytime, or "
        f"report a new issue."
    )


def _submission_summary(draft):
    return (
        "Here is your complaint summary:\n"
        f"- Category: {draft.get('category')}\n"
        f"- Department: {draft.get('department')}\n"
        f"- Location: {draft.get('location')}\n"
        f"- Duration: {draft.get('duration')}\n"
        f"- Details: {draft.get('details') or 'None provided'}\n"
        "Would you like to submit this complaint?"
    )


def _submitted_message(complaint):
    return (
        f"Complaint submitted! Your reference number is "
        f"{complaint['reference_id']}. It has been routed to "
        f"{complaint['department']}. You can check status anytime by saying "
        f"'status' or by quoting {complaint['reference_id']}. "
        f"To report another issue, just start speaking."
    )


def run_state_machine(session, intent, extracted, transcript, language):
    """Apply one user turn; returns (bot_text, submitted_complaint|None)."""
    stage = session.get("stage", "START")
    draft = session["draft"]
    transcript = (transcript or "").strip()
    submitted = None

    # ---- status check short-circuit ----
    if intent == "check_status" and stage in ("START", "SUBMITTED"):
        session["stage"] = "START"
        session["draft"] = dict(db.EMPTY_DRAFT)
        ref = None
        m = REFERENCE_RE.search(transcript)
        if m:
            ref = m.group(0).upper()
        elif extracted.get("reference_id"):
            ref = str(extracted["reference_id"]).upper()
        return _status_reply(ref), None

    # ---- START ----
    if stage in ("START", "SUBMITTED"):
        session["stage"] = "START"
        session["draft"] = dict(db.EMPTY_DRAFT)
        draft = session["draft"]
        if intent == "unclear" or not transcript:
            return UNCLEAR_MESSAGE, None
        category = (
            normalize_category(extracted.get("category"))
            or normalize_category(extracted.get("category_name"))
            or normalize_category(extracted.get("issue_type"))
            or classify_category(transcript)
        )
        if not category:
            return UNCLEAR_MESSAGE, None
        _set_category(draft, category)
        loc = extracted.get("location") or extract_location(transcript)
        if loc and str(loc).strip():
            draft["location"] = str(loc).strip()
        dur = extracted.get("duration") or extract_duration(transcript)
        if dur and str(dur).strip():
            draft["duration"] = str(dur).strip()
        det = extracted.get("details")
        if det and str(det).strip():
            draft["details"] = str(det).strip()
        session["stage"] = "CONFIRM_ISSUE"
        return (
            f"I understand. You are reporting a {category} problem. "
            f"Is that correct?"
        ), None

    # ---- CONFIRM_ISSUE ----
    if stage == "CONFIRM_ISSUE":
        if intent == "confirm":
            next_stage, msg = _advance_after_confirm(session)
            session["stage"] = next_stage
            return msg, None
        if intent == "deny":
            session["stage"] = "START"
            session["draft"] = dict(db.EMPTY_DRAFT)
            return (
                "No problem. Please tell me what issue you are facing, "
                "for example garbage, blocked drainage, damaged road, "
                "broken streetlight, or water supply."
            ), None
        return (
            f"Sorry, just to confirm: you are reporting a "
            f"{draft.get('category')} problem. Is that correct? "
            f"Please say yes or no."
        ), None

    # ---- ASK_LOCATION ----
    if stage == "ASK_LOCATION":
        location = (
            (extracted.get("location") and str(extracted["location"]).strip())
            or clean_location_reply(transcript)
            or extract_location(transcript)
        )
        if not location:
            return (
                "I still need the location. Please tell me the street name, "
                "ward number, or a nearby landmark."
            ), None
        draft["location"] = location
        if not (draft.get("duration") or "").strip():
            session["stage"] = "ASK_DURATION"
            return (
                "How long has this problem been going on? For example, "
                "'4 days' or 'since yesterday'."
            ), None
        session["stage"] = "ASK_DETAILS"
        return "Would you like to add any additional details? If not, say 'no'.", None

    # ---- ASK_DURATION ----
    if stage == "ASK_DURATION":
        duration = None
        if extracted.get("duration") and not _is_nothing(str(extracted["duration"])):
            duration = str(extracted["duration"]).strip()
        if not duration and transcript:
            if _is_nothing(transcript) or _matches_any(transcript, DENY_WORDS):
                duration = None
            else:
                duration = extract_duration(transcript) or transcript.strip()
        if not duration:
            return (
                "I still need to know how long this has been happening. "
                "For example, '4 days', 'since yesterday', or '2 weeks'."
            ), None
        draft["duration"] = duration
        session["stage"] = "ASK_DETAILS"
        return "Would you like to add any additional details? If not, say 'no'.", None

    # ---- ASK_DETAILS ----
    if stage == "ASK_DETAILS":
        draft["details"] = clean_details_reply(transcript)
        session["stage"] = "CONFIRM_SUBMIT"
        return _submission_summary(draft), None

    # ---- CONFIRM_SUBMIT ----
    if stage == "CONFIRM_SUBMIT":
        if intent == "confirm":
            complaint = db.create_complaint(
                category=draft.get("category") or "Other",
                department=draft.get("department") or db.CATEGORIES["Other"],
                location=draft.get("location") or "",
                duration=draft.get("duration") or "",
                details=draft.get("details") or "None provided",
                language=language,
                status="Submitted",
            )
            submitted = complaint
            session["stage"] = "START"  # reset for the next report
            session["draft"] = dict(db.EMPTY_DRAFT)
            return _submitted_message(complaint), submitted
        if intent == "deny":
            session["stage"] = "START"
            session["draft"] = dict(db.EMPTY_DRAFT)
            return (
                "No problem, nothing was submitted. Please tell me what "
                "issue you would like to report."
            ), None
        return (
            "Sorry, just to confirm: would you like to submit this complaint? "
            "Please say yes or no."
        ), None

    session["stage"] = "START"
    session["draft"] = dict(db.EMPTY_DRAFT)
    return UNCLEAR_MESSAGE, None


# --------------------------------------------------------------------------
# NLU merging
# --------------------------------------------------------------------------

def _merge_nlu(builtin, voice, transcript, stage):
    """Voice-service NLU wins; built-in fills gaps; built-in always available."""
    v = voice or {}
    extracted = {}

    def pick(*keys):
        for k in keys:
            if v.get(k) not in (None, "", [], {}):
                return v[k]
        return None

    extracted["category"] = (
        normalize_category(pick("category", "category_name", "issue_type", "label"))
        or builtin.get("category")
    )
    extracted["department"] = pick("department")
    extracted["location"] = pick("location", "place", "area") or builtin.get("location")
    extracted["duration"] = pick("duration", "since") or builtin.get("duration")
    extracted["details"] = pick("details", "description", "additional_details")
    extracted["reference_id"] = pick("reference_id", "reference", "ticket_id")

    raw_intent = pick("intent", "intent_label", "dialogue_act")
    if raw_intent:
        intent = _norm_intent(raw_intent, stage, transcript)
    else:
        intent = builtin.get("intent") or classify_intent(transcript, stage)
    return intent, extracted


def _builtin_nlu(transcript, stage):
    return {
        "intent": classify_intent(transcript, stage),
        "category": classify_category(transcript),
        "location": extract_location(transcript),
        "duration": extract_duration(transcript),
    }


# --------------------------------------------------------------------------
# Response shaping
# --------------------------------------------------------------------------

def _respond(session, transcript, detected_language, bot_text,
             submitted_complaint, key_warning, stage=None):
    db.save_session(session)
    language = detected_language or session.get("language") or "en"
    bot_audio_base64 = call_voice_service_speak(bot_text, language)
    return jsonify({
        "session_id": session["session_id"],
        "transcript": transcript or "",
        "detected_language": language,
        "bot_text": bot_text,
        "bot_audio_base64": bot_audio_base64,
        "stage": stage or session["stage"],
        "draft_complaint": _draft_view(session["draft"]),
        "submitted_complaint": submitted_complaint,
        "key_warning": key_warning,
    })


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "backend",
        "voice_service_url": VOICE_SERVICE_URL,
    })


@app.route("/api/chat/voice", methods=["POST"])
def chat_voice():
    session_id = (request.form.get("session_id") or "").strip() or uuid.uuid4().hex
    language_hint = (request.form.get("language") or "auto").strip() or "auto"
    audio = request.files.get("audio")

    session = db.get_session(session_id)
    stage = session["stage"]
    key_warning = None
    nlu_voice = None
    transcript = ""

    if audio is None or not audio.filename:
        key_warning = "no audio file provided"
    else:
        nlu_voice, key_warning = call_voice_service_process_audio(
            audio, stage, language_hint
        )

    detected = None
    if nlu_voice:
        transcript = str(
            nlu_voice.get("transcript") or nlu_voice.get("text")
            or nlu_voice.get("user_text") or ""
        ).strip()
        detected = nlu_voice.get("detected_language") or nlu_voice.get("language")

    detected_language = detect_language(
        transcript,
        requested=language_hint,
        fallback=(detected or session.get("language") or "en"),
    )
    if (language_hint == "auto" and isinstance(detected, str)
            and detected.lower() in ("te", "hi", "en")):
        detected_language = detected.lower()
    session["language"] = detected_language

    # No transcript at all (voice-service unreachable / key_missing / no speech):
    # stay in place, never guess, keep contract shape, HTTP 200.
    if not transcript:
        return _respond(
            session,
            transcript="",
            detected_language=detected_language,
            bot_text=(
                "Sorry, I couldn't hear that clearly. Please repeat clearly "
                "in Telugu, Hindi, or English, or type your message instead."
            ),
            submitted_complaint=None,
            key_warning=key_warning or "no transcript available; try again or use text input",
        )

    builtin = _builtin_nlu(transcript, stage)
    intent, extracted = _merge_nlu(builtin, nlu_voice, transcript, stage)
    bot_text, submitted = run_state_machine(
        session, intent, extracted, transcript, detected_language
    )
    return _respond(
        session,
        transcript=transcript,
        detected_language=detected_language,
        bot_text=bot_text,
        submitted_complaint=submitted,
        key_warning=key_warning,
        stage="SUBMITTED" if submitted else None,
    )


@app.route("/api/chat/text", methods=["POST"])
def chat_text():
    payload = request.get_json(silent=True) or {}
    session_id = str(payload.get("session_id") or "").strip() or uuid.uuid4().hex
    text = str(payload.get("text") or "").strip()
    language_hint = str(payload.get("language") or "auto").strip() or "auto"

    session = db.get_session(session_id)
    stage = session["stage"]

    detected_language = detect_language(
        text, requested=language_hint, fallback=session.get("language") or "en"
    )
    session["language"] = detected_language

    if not text:
        return _respond(
            session, transcript="", detected_language=detected_language,
            bot_text=UNCLEAR_MESSAGE, submitted_complaint=None, key_warning=None,
        )

    # Pure text mode: built-in deterministic NLU; no GEMINI_API_KEY needed.
    intent, extracted = _merge_nlu(_builtin_nlu(text, stage), None, text, stage)
    bot_text, submitted = run_state_machine(
        session, intent, extracted, text, detected_language
    )
    return _respond(
        session,
        transcript=text,
        detected_language=detected_language,
        bot_text=bot_text,
        submitted_complaint=submitted,
        key_warning=None,
        stage="SUBMITTED" if submitted else None,
    )


@app.route("/api/session/reset", methods=["POST"])
def session_reset():
    payload = request.get_json(silent=True) or {}
    session_id = str(payload.get("session_id") or "").strip()
    if not session_id:
        return jsonify({"error": "session_id is required"}), 400
    db.reset_session(session_id)
    return jsonify({"status": "ok", "session_id": session_id, "stage": "START"})


@app.route("/api/complaints", methods=["GET"])
def complaints_list():
    return jsonify({"complaints": db.list_complaints()})


@app.route("/api/complaints/<reference_id>", methods=["GET"])
def complaint_get(reference_id):
    complaint = db.get_complaint(reference_id)
    if complaint is None:
        return jsonify({"error": "complaint not found",
                        "reference_id": reference_id}), 404
    return jsonify({"complaint": complaint})


@app.route("/api/complaints/<reference_id>/status", methods=["PATCH"])
def complaint_status(reference_id):
    payload = request.get_json(silent=True) or {}
    try:
        complaint = db.update_complaint_status(reference_id, payload.get("status"))
    except ValueError as exc:
        return jsonify({"error": str(exc),
                        "allowed_statuses": db.COMPLAINT_STATUSES}), 400
    if complaint is None:
        return jsonify({"error": "complaint not found",
                        "reference_id": reference_id}), 404
    return jsonify({"complaint": complaint})


# Backwards-compatible voice-service proxies (from the original skeleton).
@app.route("/api/voice/identify", methods=["POST"])
def voice_identify():
    try:
        resp = requests.post(VOICE_SERVICE_URL + "/identify-issue",
                             json=request.get_json(silent=True), timeout=10)
        return jsonify(resp.json()), resp.status_code
    except Exception as exc:  # noqa: BLE001 - graceful proxy
        return jsonify({"status": "error",
                        "message": f"Could not connect to voice service: {exc}"}), 502


@app.route("/api/voice/process", methods=["POST"])
def voice_process():
    try:
        if request.is_json:
            resp = requests.post(VOICE_SERVICE_URL + "/process-voice",
                                 json=request.get_json(silent=True), timeout=15)
        else:
            files = {k: (v.filename, v.stream, v.mimetype)
                     for k, v in request.files.items()}
            resp = requests.post(VOICE_SERVICE_URL + "/process-voice",
                                 data=request.form, files=files, timeout=20)
        return jsonify(resp.json()), resp.status_code
    except Exception as exc:  # noqa: BLE001 - graceful proxy
        return jsonify({"status": "error",
                        "message": f"Could not connect to voice service: {exc}"}), 502


@app.route("/api/voice/tts", methods=["POST"])
def voice_tts():
    try:
        resp = requests.post(VOICE_SERVICE_URL + "/tts",
                             json=request.get_json(silent=True), timeout=15)
        if resp.headers.get("content-type") == "audio/mpeg":
            return Response(resp.content, mimetype="audio/mpeg")
        return jsonify(resp.json()), resp.status_code
    except Exception as exc:  # noqa: BLE001 - graceful proxy
        return jsonify({"status": "error",
                        "message": f"TTS service unavailable: {exc}"}), 502


# Initialize database at import time (flask --app main run / gunicorn / tests).
db.init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
