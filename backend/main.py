"""CivicVoice Flask backend.

Voice-first civic complaint prototype for citizens in India (Telugu, Hindi,
English, and code-mixed speech). Deterministic per-session conversation state
machine that asks one question at a time and never skips confirmation.

Services:
  * backend       : this app (port 5000)
  * voice-service : VOICE_SERVICE_URL (default http://voice-service:5001)
  * SQLite        : SQLITE_DB_PATH (default ./civic.db, /data/civic.db in Docker)
"""

import asyncio
import base64
import json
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
import nlu  # noqa: E402

try:
    import edge_tts  # type: ignore
    EDGE_TTS_AVAILABLE = True
except ImportError:
    edge_tts = None
    EDGE_TTS_AVAILABLE = False

TTS_VOICES = {
    "te": "te-IN-ShrutiNeural",
    "en": "en-IN-NeerjaNeural",
    "default": "en-IN-NeerjaNeural",
}

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

VOICE_SERVICE_URL = os.getenv("VOICE_SERVICE_URL", "").rstrip("/")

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
    "nijam", "nijanga", "అవును", "అవునండి", "అవునా", "సరి", "సరే", "సరేనండి",
    "నిజం", "ఒప్పుకుంటున్నాను", "సరిగ్గా", "హా", "ఓకే", "యెస్",
    # Hindi (script + transliteration)
    "haan", "haanji", "han", "hanji", "ji", "theek hai", "thik hai", "thik",
    "sahi", "sahi hai", "bilkul", "ji haan", "acha", "accha",
    "हाँ", "हां", "जी", "ठीक है", "सही", "सही है", "बिल्कुल", "जी हाँ", "अच्छा", "ओके", "यस",
]

DENY_WORDS = [
    # English
    "no", "nope", "nah", "not", "wrong", "incorrect", "deny", "cancel",
    "stop", "reset", "restart", "redo", "not correct", "not right",
    "not submit", "dont submit", "do not submit", "negative",
    # Telugu
    "kaadu", "kadu", "kaadhu", "kadhu", "kad", "venda", "vendam", "ledu",
    "ledhu", "illa", "illai", "sari kaadu", "sariga ledu", "vaddu",
    "కాదు", "వద్దు", "లేదు", "ఇల్లా కాదు", "సరికాదు", "తప్పు", "రద్దు", "నో",
    # Hindi
    "nahi", "nahin", "naa", "nai", "galat", "galat hai", "nahi sahi",
    "radd", "नहीं", "नही", "ना", "गलत", "गलत है", "रद्द", "नहीं सही", "नो",
]

NOTHING_WORDS = [
    "no", "nope", "none", "nothing", "nothing else", "nil", "nill", "na",
    "n/a", "no details", "nothing more", "no extra", "no extra details",
    "skip", "ledu", "ledhu", "emi ledu", "em ledu", "inkem ledu", "kanidi", "kaina", "kaine",
    "లేదు", "లేదే", "ఏమీ లేదు", "ఏం లేదు", "ఇంకేం లేదు", "ఏమి లేదు", "వద్దు",
    "nahi", "nahin", "kuch nahi", "kuchh nahi", "kuch bhi nahi", "koi nahi", "aur kuch nahi",
    "कुछ नहीं", "कुछ नही", "नहीं", "कोई नहीं", "कुछ भी नहीं", "और कुछ नहीं",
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
    t = (text or "").lower()
    p = (phrase or "").lower()
    if not p:
        return False
    # Telugu/Hindi combining vowel signs break \w boundaries; match substring directly.
    if TE_SCRIPT.search(p) or HI_SCRIPT.search(p):
        return p in t
    return re.search(_word_pattern(p), t) is not None


def _matches_any(text, words):
    t = (text or "").lower()
    return any(_contains_phrase(t, w) for w in words)


def _normalized(text):
    t = re.sub(r"[^\w\s\u0C00-\u0C7F\u0900-\u097F]", " ", (text or "").lower())
    return re.sub(r"\s+", " ", t).strip()


_NOTHING_NORMALIZED = {_normalized(w) for w in NOTHING_WORDS}


def _is_nothing(text):
    norm = _normalized(text)
    if norm in _NOTHING_NORMALIZED:
        return True
    for w in NOTHING_WORDS:
        if (TE_SCRIPT.search(w) or HI_SCRIPT.search(w)) and w in (text or ""):
            return True
    return False


def detect_language(text, requested="auto", fallback="en"):
    requested = (requested or "auto").strip().lower()
    if requested in ("te", "en"):
        return requested
    text = text or ""
    if TE_SCRIPT.search(text):
        return "te"
    return fallback if fallback in ("te", "en") else "en"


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
    r"(?:\d+|ఒక|రెండు|మూడు|నాలుగు|ఐదు|ఆరు|ఏడు|ఎనిమిది|తొమ్మిది|పది)\s*(?:days|day|din|roju|rojulu|రోజు|రోజులు|రోజులుగా|రోజుల\s*నుండి|దినాలు|దిన)",
    r"(?:\d+|एक|दो|तीन|चार|पांच|पाँच|छह|सात|आठ|नौ|दस)\s*(?:दिन|दिनों|दिन\s*से|दिनों\s*से|रोज़|रोज)",
    r"\d+\s*(?:weeks|week|vaara|varalu|వారం|వారాలు|हफ्ता|हफ्ते|हफ़्ते|सप्ताह)",
    r"\d+\s*(?:months|month|maasam|maasamulu|నెల|నెలలు|మాసం|महीना|महीने|महीनों)",
    r"\d+\s*(?:hours|hour|gantalu|gantha|గంట|గంటలు|घंटा|घंटे|घंटों)",
    r"\d+\s*(?:years|year|sanvatsaram|సంవత్సరం|సంవత్సరాలు|साल|वर्ष)",
    r"since\s+(?:yesterday|today|morning|last\s+week|last\s+month|last\s+night)",
    r"since\s+\w+",
    r"for\s+\d+\s*\w+",
    r"(?:yesterday|today|last\s+week|last\s+month|this\s+week|this\s+morning)",
    r"(?:ninna|నిన్నటి\s*నుండి|నిన్న|ఈరోజు\s*నుండి|ఈరోజు|ఇవాళ|kal\s+se|aaj\s+se|आज\s*से|कल\s*से|परसों\s*से)",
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


_TE_LOC_RE = re.compile(
    r"([\u0C00-\u0C7F0-9 ]{2,35}(?:కాలనీ|వీధి|రోడ్డు|నగర్|సెంటర్|దగ్గర|వద్ద|లో|పై))"
)
_HI_LOC_RE = re.compile(
    r"([\u0900-\u097F0-9 ]{2,35}(?:कॉलोनी|गली|रोड|सड़क|मोहल्ले|नगर|चौक|के\s*पास|के\s*सामने|में))"
)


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
        m_te = _TE_LOC_RE.search(t)
        if m_te:
            return m_te.group(1).strip()
        m_hi = _HI_LOC_RE.search(t)
        if m_hi:
            return m_hi.group(1).strip()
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


def _gemini_key():
    return (os.getenv("GEMINI_API_KEY", "").strip()
            or os.getenv("LLM_API_KEY", "").strip())


def _voice_service_url():
    return (os.getenv("VOICE_SERVICE_URL") or VOICE_SERVICE_URL or "").rstrip("/")


def call_voice_service_process_audio(audio_file, stage, language):
    """Transcribe & extract NLU in-process via Gemini, or fallback to VOICE_SERVICE_URL."""
    audio_bytes = audio_file.read()
    filename = audio_file.filename or "audio.webm"
    mimetype = audio_file.mimetype or "audio/webm"

    # 1. In-process Gemini multimodal audio transcription + NLU
    if _gemini_key() and audio_bytes:
        result = nlu.transcribe_and_analyze_audio_gemini(
            audio_bytes, mime_type=mimetype, language_hint=language
        )
        if result and (result.get("transcript") or result.get("text")):
            return result, None

    # 2. Optional external voice-service (or mocked in unit tests)
    vs_url = _voice_service_url()
    if not vs_url:
        return None, (
            "GEMINI_API_KEY is not set; using browser speech recognition / text input."
        )

    data = {"stage": stage, "current_stage": stage, "language": language}

    def attempt(url, field_name):
        return requests.post(
            url, data=data, files={field_name: (filename, audio_bytes, mimetype)},
            timeout=30,
        )

    resp = None
    warning = None
    try:
        resp = attempt(vs_url + "/process-audio", "audio")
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
            resp = None
        elif resp.status_code >= 400:
            return None, f"voice-service error {resp.status_code}; using local fallback"

    if resp is None and warning is None:
        try:
            resp = attempt(vs_url + "/process-voice", "file")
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


def _synthesize_edge_tts_base64(text, language):
    """Generate MP3 base64 in-process via edge-tts; returns None on failure."""
    if not EDGE_TTS_AVAILABLE or not text or not text.strip():
        return None
    voice = TTS_VOICES.get((language or "en")[:2].lower(), TTS_VOICES["default"])

    async def _gen():
        communicate = edge_tts.Communicate(text, voice)
        audio_data = b""
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_data += chunk["data"]
        return audio_data

    try:
        loop = asyncio.new_event_loop()
        try:
            audio_bytes = loop.run_until_complete(_gen())
        finally:
            loop.close()
        if audio_bytes:
            return base64.b64encode(audio_bytes).decode("ascii")
    except Exception:
        return None
    return None


def _pcm_to_wav(pcm, rate=24000, channels=1, sampwidth=2):
    import io as _io
    import wave
    buf = _io.BytesIO()
    w = wave.open(buf, "wb")
    w.setnchannels(channels); w.setsampwidth(sampwidth); w.setframerate(rate)
    w.writeframes(pcm); w.close()
    return buf.getvalue()


def _synthesize_gemini_tts_base64(text, language):
    """Natural human-like voice via Gemini TTS through the shared key manager.

    Returns base64 WAV, or None on any failure (caller falls back to edge-tts).
    """
    if os.getenv("GEMINI_TTS_ENABLED", "true").strip().lower() in ("0", "false", "no", "off"):
        return None
    try:
        from services.gemini_key_manager import get_gemini_manager  # type: ignore
    except Exception:
        try:
            from backend.services.gemini_key_manager import get_gemini_manager  # type: ignore
        except Exception:
            return None
    try:
        mgr = get_gemini_manager()
    except Exception:
        return None
    if mgr is None or mgr.configured_keys == 0:
        return None
    try:
        from google.genai import types
        lang = (language or "en")[:2].lower()
        # natural voice name; per-language override
        default_voice = {"te": "Kore", "hi": "Kore", "en": "Kore"}.get(lang, "Kore")
        voice_name = os.getenv("GEMINI_TTS_VOICE", default_voice).strip() or default_voice
        model_name = os.getenv("GEMINI_TTS_MODEL", "gemini-2.5-flash-preview-tts").strip()
        speech_config = types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_name)
            )
        )
        resp = mgr.generate_raw(
            model=model_name,
            contents=[text],
            temperature=0.0,
            response_modalities=["AUDIO"],
            speech_config=speech_config,
            api_version="v1beta",
            retry_max=1,
        )
        # extract inline audio
        data = None; rate = 24000
        for cand in getattr(resp, "candidates", []) or []:
            content = getattr(cand, "content", None)
            for part in getattr(content, "parts", []) or []:
                inline = getattr(part, "inline_data", None) or getattr(part, "inlineData", None)
                if inline is not None and getattr(inline, "data", None):
                    data = inline.data
                    mime = getattr(inline, "mime_type", "") or getattr(inline, "mimeType", "") or ""
                    if "rate=" in mime:
                        try: rate = int(mime.split("rate=")[1].split(";")[0])
                        except (ValueError, IndexError): pass
                    break
        if not data:
            return None
        if isinstance(data, str):
            import base64 as _b64
            data = _b64.b64decode(data)
        # If already-encoded wav/mp3, pass through; else wrap raw PCM in WAV.
        if data[:4] == b"RIFF" or data[:3] == b"ID3":
            audio = data
        else:
            audio = _pcm_to_wav(data, rate=rate)
        return base64.b64encode(audio).decode("ascii")
    except Exception:
        return None


def call_voice_service_speak(text, language):
    """Generate spoken audio base64: Gemini TTS (natural) -> edge-tts -> external voice-service."""
    if not text or not text.strip():
        return None

    vs_url = _voice_service_url()
    # Skip network in-process TTS in unit tests where VOICE_SERVICE_URL is mocked to .test
    if not vs_url.endswith(".test"):
        # 1) LLM voice: Gemini TTS via shared key manager (natural human speech)
        gtts = _synthesize_gemini_tts_base64(text, language)
        if gtts:
            return gtts
        # 2) in-process edge-tts neural voice
        in_proc = _synthesize_edge_tts_base64(text, language)
        if in_proc:
            return in_proc

    if not vs_url:
        return None

    payload = {"text": text, "language": language}
    for endpoint in ("/speak",):
        try:
            resp = requests.post(vs_url + endpoint, json=payload, timeout=20)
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


def _msg(lang, key, **kw):
    """Return localized bot response in Telugu (te) or English (en)."""
    l = "te" if lang == "te" else "en"
    templates = {
        "unclear": {
            "en": "Sorry, I didn't understand. Please repeat clearly in Telugu or English.",
            "te": "క్షమించండి, నాకు అర్థం కాలేదు. దయచేసి తెలుగు లేదా ఇంగ్లీషులో స్పష్టంగా చెప్పండి.",
        },
        "ask_location": {
            "en": "I understand. Where is this happening? Please tell me the street, ward, or landmark.",
            "te": "అర్థమైంది. ఈ సమస్య ఎక్కడ ఉంది? దయచేసి వీధి పేరు, వార్డు లేదా దగ్గరి ల్యాండ్‌మార్క్ చెప్పండి.",
        },
        "ask_duration": {
            "en": "How long has this problem been going on? For example, '4 days' or 'since yesterday'.",
            "te": "ఈ సమస్య ఎప్పటి నుండి ఉంది? ఉదాహరణకు '4 రోజులు' లేదా 'నిన్నటి నుండి' అని చెప్పండి.",
        },
        "ask_details": {
            "en": "Would you like to add any additional details? If not, say 'no'.",
            "te": "మీరు ఇంకేమైనా అదనపు వివరాలు చెప్పాలనుకుంటున్నారా? లేకపోతే 'లేదు' అని చెప్పండి.",
        },
        "confirm_issue": {
            "en": "I understand. You are reporting a {category} problem. Is that correct?",
            "te": "అర్థమైంది. మీరు {category} సమస్యను నివేదిస్తున్నారు. ఇది సరైనదేనా?",
        },
        "confirm_issue_retry": {
            "en": "Sorry, just to confirm: you are reporting a {category} problem. Is that correct? Please say yes or no.",
            "te": "దయచేసి నిర్ధారించండి: మీరు {category} సమస్యను నివేదిస్తున్నారా? అవును లేదా కాదు అని చెప్పండి.",
        },
        "deny_issue": {
            "en": "No problem. Please tell me what issue you are facing, for example garbage, blocked drainage, damaged road, broken streetlight, or water supply.",
            "te": "పర్వాలేదు. దయచేసి మీ సమస్య ఏమిటో చెప్పండి — ఉదాహరణకు చెత్త, డ్రైనేజీ, రోడ్డు, వీధి దీపం లేదా నీటి సరఫరా.",
        },
        "need_location": {
            "en": "I still need the location. Please tell me the street name, ward number, or a nearby landmark.",
            "te": "దయచేసి లొకేషన్ చెప్పండి — వీధి పేరు, వార్డు నంబర్ లేదా దగ్గరి ల్యాండ్‌మార్క్.",
        },
        "need_duration": {
            "en": "I still need to know how long this has been happening. For example, '4 days', 'since yesterday', or '2 weeks'.",
            "te": "ఈ సమస్య ఎప్పటి నుండి ఉందో చెప్పండి. ఉదాహరణకు '4 రోజులు' లేదా 'నిన్నటి నుండి'.",
        },
        "confirm_submit_retry": {
            "en": "Sorry, just to confirm: would you like to submit this complaint? Please say yes or no.",
            "te": "దయచేసి నిర్ధారించండి: ఈ ఫిర్యాదును సమర్పించాలా? అవును లేదా కాదు అని చెప్పండి.",
        },
        "deny_submit": {
            "en": "No problem, nothing was submitted. Please tell me what issue you would like to report.",
            "te": "పర్వాలేదు, ఫిర్యాదు సమర్పించబడలేదు. మీరు ఏ సమస్యను నివేదించాలనుకుంటున్నారో చెప్పండి.",
        },
        "status_not_found": {
            "en": "I couldn't find any complaint matching that reference. You can check your reference number, or tell me about a new issue.",
            "te": "ఆ రిఫరెన్స్ నంబర్‌తో ఫిర్యాదు ఏదీ దొరకలేదు. దయచేసి నంబర్‌ను తనిఖీ చేయండి లేదా కొత్త సమస్యను చెప్పండి.",
        },
        "status_found": {
            "en": "Complaint {reference_id} ({category} at {location}) status is '{status}', handled by {department}. You can ask for updates anytime, or report a new issue.",
            "te": "ఫిర్యాదు {reference_id} ({category} - {location}) ప్రస్తుత స్థితి '{status}', విభాగం: {department}. మీరు ఎప్పుడైనా స్థితిని అడగవచ్చు.",
        },
        "summary": {
            "en": "Here is your complaint summary:\n- Category: {category}\n- Department: {department}\n- Location: {location}\n- Duration: {duration}\n- Details: {details}\nWould you like to submit this complaint?",
            "te": "మీ ఫిర్యాదు వివరాలు:\n- వర్గం: {category}\n- విభాగం: {department}\n- ప్రదేశం: {location}\n- వ్యవధి: {duration}\n- వివరాలు: {details}\nఈ ఫిర్యాదును సమర్పించాలా?",
        },
        "submitted": {
            "en": "Complaint submitted! Your reference number is {reference_id}. It has been routed to {department}. You can check status anytime by saying 'status' or by quoting {reference_id}. To report another issue, just start speaking.",
            "te": "ఫిర్యాదు సమర్పించబడింది! మీ రిఫరెన్స్ నంబర్ {reference_id}. ఇది {department} కు పంపబడింది. మీరు ఎప్పుడైనా స్థితిని తనిఖీ చేయవచ్చు.",
        },
    }
    return templates[key][l].format(**kw)


def _advance_after_confirm(session, language="en"):
    """First missing required field: location -> duration -> details."""
    draft = session["draft"]
    if not (draft.get("location") or "").strip():
        return "ASK_LOCATION", _msg(language, "ask_location")
    if not (draft.get("duration") or "").strip():
        return "ASK_DURATION", _msg(language, "ask_duration")
    return "ASK_DETAILS", _msg(language, "ask_details")


def _status_reply(reference_id=None, language="en"):
    complaint = db.get_complaint(reference_id) if reference_id else db.latest_complaint()
    if complaint is None:
        return _msg(language, "status_not_found")
    return _msg(
        language,
        "status_found",
        reference_id=complaint["reference_id"],
        category=complaint["category"],
        location=complaint["location"],
        status=complaint["status"],
        department=complaint["department"],
    )


def _submission_summary(draft, language="en"):
    return _msg(
        language,
        "summary",
        category=draft.get("category"),
        department=draft.get("department"),
        location=draft.get("location"),
        duration=draft.get("duration"),
        details=draft.get("details") or "None provided",
    )


def _submitted_message(complaint, language="en"):
    return _msg(
        language,
        "submitted",
        reference_id=complaint["reference_id"],
        department=complaint["department"],
    )


def run_state_machine(session, intent, extracted, transcript, language, user_id=None):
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
        return _status_reply(ref, language), None

    # ---- START ----
    if stage in ("START", "SUBMITTED"):
        session["stage"] = "START"
        session["draft"] = dict(db.EMPTY_DRAFT)
        draft = session["draft"]
        if intent == "unclear" or not transcript:
            return _msg(language, "unclear"), None
        category = (
            normalize_category(extracted.get("category"))
            or normalize_category(extracted.get("category_name"))
            or normalize_category(extracted.get("issue_type"))
            or classify_category(transcript)
        )
        if not category:
            return _msg(language, "unclear"), None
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
        return _msg(language, "confirm_issue", category=category), None

    # ---- CONFIRM_ISSUE ----
    if stage == "CONFIRM_ISSUE":
        if intent == "confirm":
            next_stage, msg = _advance_after_confirm(session, language)
            session["stage"] = next_stage
            return msg, None
        if intent == "deny":
            session["stage"] = "START"
            session["draft"] = dict(db.EMPTY_DRAFT)
            return _msg(language, "deny_issue"), None
        return _msg(language, "confirm_issue_retry", category=draft.get("category")), None

    # ---- ASK_LOCATION ----
    if stage == "ASK_LOCATION":
        location = (
            (extracted.get("location") and str(extracted["location"]).strip())
            or clean_location_reply(transcript)
            or extract_location(transcript)
        )
        if not location:
            return _msg(language, "need_location"), None
        draft["location"] = location
        if not (draft.get("duration") or "").strip():
            session["stage"] = "ASK_DURATION"
            return _msg(language, "ask_duration"), None
        session["stage"] = "ASK_DETAILS"
        return _msg(language, "ask_details"), None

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
            return _msg(language, "need_duration"), None
        draft["duration"] = duration
        session["stage"] = "ASK_DETAILS"
        return _msg(language, "ask_details"), None

    # ---- ASK_DETAILS ----
    if stage == "ASK_DETAILS":
        draft["details"] = clean_details_reply(transcript)
        session["stage"] = "CONFIRM_SUBMIT"
        return _submission_summary(draft, language), None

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
                user_id=user_id,
            )
            submitted = complaint
            session["stage"] = "START"  # reset for the next report
            session["draft"] = dict(db.EMPTY_DRAFT)
            return _submitted_message(complaint, language), submitted
        if intent == "deny":
            session["stage"] = "START"
            session["draft"] = dict(db.EMPTY_DRAFT)
            return _msg(language, "deny_submit"), None
        return _msg(language, "confirm_submit_retry"), None

    session["stage"] = "START"
    session["draft"] = dict(db.EMPTY_DRAFT)
    return _msg(language, "unclear"), None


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
# Auth helpers & routes (normal citizen users: mobile number or email)
# --------------------------------------------------------------------------

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MOBILE_STRIP_RE = re.compile(r"[\s\-()]+")


def _parse_identifier(raw):
    """Parse an email or strict 10-digit mobile number -> (kind, normalized_value)."""
    val = (raw or "").strip()
    if not val:
        raise ValueError("A 10-digit mobile number or email address is required.")
    if "@" in val:
        email = val.lower()
        if not _EMAIL_RE.match(email):
            raise ValueError("Please enter a valid email address.")
        return "email", email
    digits = _MOBILE_STRIP_RE.sub("", val)
    if digits.startswith("+"):
        digits = digits[1:]
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if not re.fullmatch(r"\d{10}", digits):
        raise ValueError("Please enter a valid 10-digit mobile number or email address.")
    return "mobile", digits


def _extract_bearer_token():
    header = request.headers.get("Authorization") or ""
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return None


def _require_auth():
    token = _extract_bearer_token()
    user = db.get_user_by_token(token)
    if user is None:
        return None, (jsonify({"error": "Authentication required. Please log in."}), 401)
    return user, None


@app.route("/api/auth/register", methods=["POST"])
def auth_register():
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name") or "").strip()
    raw_identifier = (
        payload.get("identifier")
        or payload.get("email")
        or payload.get("mobile")
        or ""
    )
    password = str(payload.get("password") or "")
    confirm_password = payload.get("confirm_password")

    if len(name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    try:
        kind, normalized = _parse_identifier(str(raw_identifier))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    # Flexible password rules for prototype (no length/complexity restriction)
    if confirm_password is not None and str(confirm_password) != password:
        return jsonify({"error": "Passwords do not match."}), 400

    try:
        user = db.create_user(
            name=name,
            password_hash=password,
            email=normalized if kind == "email" else None,
            mobile=normalized if kind == "mobile" else None,
        )
    except FileExistsError as exc:
        return jsonify({"error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    token = db.create_auth_token(user["id"])
    return jsonify({"token": token, "user": user}), 201


@app.route("/api/auth/login", methods=["POST"])
def auth_login():
    payload = request.get_json(silent=True) or {}
    raw_identifier = (
        payload.get("identifier")
        or payload.get("email")
        or payload.get("mobile")
        or ""
    )
    password = str(payload.get("password") or "")
    if not str(raw_identifier).strip():
        return jsonify({"error": "10-digit mobile number or email is required."}), 400

    try:
        kind, normalized = _parse_identifier(str(raw_identifier))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    user_row = db.find_user_by_identifier(kind, normalized)
    if not user_row or user_row["password_hash"] != password:
        return jsonify({"error": "Invalid mobile/email or password."}), 401

    user = {
        "id": user_row["id"],
        "name": user_row["name"],
        "email": user_row["email"],
        "mobile": user_row["mobile"],
        "role": user_row["role"],
        "created_at": user_row["created_at"],
    }
    token = db.create_auth_token(user["id"])
    return jsonify({"token": token, "user": user})


@app.route("/api/auth/me", methods=["GET"])
def auth_me():
    user, err = _require_auth()
    if err:
        return err
    return jsonify({"user": user})


@app.route("/api/auth/logout", methods=["POST"])
def auth_logout():
    token = _extract_bearer_token()
    if token:
        db.revoke_auth_token(token)
    return jsonify({"status": "ok"})


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "backend",
        "voice_mode": "integrated",
        "gemini_key_set": bool(_gemini_key()),
        "edge_tts_available": EDGE_TTS_AVAILABLE,
        "voice_service_url": VOICE_SERVICE_URL,
    })


@app.route("/api/tts", methods=["POST"])
def tts_speak():
    _, err = _require_auth()
    if err:
        return err
    payload = request.get_json(silent=True) or {}
    text = str(payload.get("text") or "").strip()
    language = str(payload.get("language") or "en").strip() or "en"
    if not text:
        return jsonify({"error": "text is required"}), 400
    audio_b64 = call_voice_service_speak(text, language)
    return jsonify({"audio_base64": audio_b64, "language": language})


@app.route("/api/chat/voice", methods=["POST"])
def chat_voice():
    user, err = _require_auth()
    if err:
        return err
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
            and detected.lower() in ("te", "en")):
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
        session, intent, extracted, transcript, detected_language,
        user_id=user["id"],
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
    user, err = _require_auth()
    if err:
        return err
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
        session, intent, extracted, text, detected_language,
        user_id=user["id"],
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
    _, err = _require_auth()
    if err:
        return err
    payload = request.get_json(silent=True) or {}
    session_id = str(payload.get("session_id") or "").strip()
    if not session_id:
        return jsonify({"error": "session_id is required"}), 400
    db.reset_session(session_id)
    return jsonify({"status": "ok", "session_id": session_id, "stage": "START"})


_VAGUE_LOCATIONS = {
    "home", "my home", "our home", "house", "my house", "our house",
    "street", "my street", "our street", "the street",
    "road", "my road", "the road", "lane", "my lane",
    "area", "my area", "our area", "place", "location", "address",
    "here", "there", "nearby", "outside", "inside", "front", "back",
    "colony", "my colony", "our colony", "ward", "city", "town", "village",
    "yes", "no", "ok", "okay", "hello", "hi", "test", "testing",
    "ఇల్లు", "మా ఇల్లు", "నా ఇల్లు", "ఇంటి దగ్గర", "మా ఇంటి దగ్గర",
    "వీధి", "మా వీధి", "వీధిలో", "రోడ్డు", "రోడ్డుపై", "రోడ్డులో", "దారిలో",
    "ఇక్కడ", "అక్కడ", "కాలనీ", "మా కాలనీ", "బయట",
}


def validate_location_input(raw_text, extracted_loc, lang="en"):
    """Ensure location has a concrete name/landmark, not vague words like 'home' or 'street'."""
    candidate = (extracted_loc or clean_location_reply(raw_text) or "").strip()
    norm = _normalized(candidate)
    raw_norm = _normalized(raw_text)
    if (
        not candidate
        or len(norm) < 3
        or norm in _VAGUE_LOCATIONS
        or raw_norm in _VAGUE_LOCATIONS
        or _is_nothing(candidate)
    ):
        err = (
            "దయచేసి ఖచ్చితమైన వీధి పేరు, కాలనీ పేరు, వార్డు నంబర్ లేదా దగ్గరి ల్యాండ్‌మార్క్ చెప్పండి (కేవలం 'ఇల్లు' లేదా 'వీధి' కాదు)."
            if lang == "te"
            else "Please give a specific street name, colony, ward number, or landmark — not just 'home' or 'street'."
        )
        return None, False, err
    return candidate, True, None


_DURATION_HINT_RE = re.compile(
    r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|"
    r"ఒక|రెండు|మూడు|నాలుగు|ఐదు|ఆరు|ఏడు|ఎనిమిది|తొమ్మిది|పది|"
    r"yesterday|today|morning|evening|night|week|month|year|hour|day|days|since|last|"
    r"ninna|roju|rojulu|vaaram|నిన్న|ఈరోజు|ఇవాళ|రోజు|రోజులు|వారం|నెల|గంట)",
    re.IGNORECASE,
)


def validate_duration_input(raw_text, extracted_dur, lang="en"):
    """Ensure duration actually describes a time span or starting point."""
    candidate = (extracted_dur or "").strip()
    if not candidate and raw_text and not _is_nothing(raw_text) and not _matches_any(raw_text, DENY_WORDS):
        if _DURATION_HINT_RE.search(raw_text):
            candidate = raw_text.strip()
    if not candidate or _is_nothing(candidate):
        err = (
            "దయచేసి ఈ సమస్య ఎప్పటి నుండి ఉందో చెప్పండి — ఉదాహరణకు '4 రోజులు' లేదా 'నిన్నటి నుండి'."
            if lang == "te"
            else "Please say how long this has been happening, such as '4 days' or 'since yesterday'."
        )
        return None, False, err
    return candidate, True, None


@app.route("/api/voice/extract-fields", methods=["POST"])
def voice_extract_fields():
    """Extract & strictly validate form fields from spoken/typed text (no LLM call)."""
    _, err = _require_auth()
    if err:
        return err
    payload = request.get_json(silent=True) or {}
    text = str(payload.get("text") or "").strip()
    language_hint = str(payload.get("language") or "auto").strip() or "auto"
    detected_language = detect_language(text, requested=language_hint, fallback="en")
    lang_for_err = "te" if (language_hint == "te" or detected_language == "te") else "en"

    category = classify_category(text)
    department = db.CATEGORIES.get(category) if category else None
    issue_valid = bool(category)
    issue_error = None if issue_valid else (
        "దయచేసి చెత్త, డ్రైనేజీ, రోడ్డు, వీధి దీపం లేదా నీటి సరఫరా వంటి పౌర సమస్యను చెప్పండి."
        if lang_for_err == "te"
        else "Please describe a civic issue such as garbage, drainage, damaged road, broken streetlight, or water supply."
    )

    raw_loc = extract_location(text)
    loc_val, loc_valid, loc_error = validate_location_input(text, raw_loc, lang_for_err)

    raw_dur = extract_duration(text)
    dur_val, dur_valid, dur_error = validate_duration_input(text, raw_dur, lang_for_err)

    return jsonify({
        "transcript": text,
        "detected_language": detected_language,
        "category": category,
        "department": department,
        "issue_valid": issue_valid,
        "issue_error": issue_error,
        "location": loc_val,
        "location_valid": loc_valid,
        "location_error": loc_error,
        "duration": dur_val,
        "duration_valid": dur_valid,
        "duration_error": dur_error,
        "is_nothing": _is_nothing(text),
    })


@app.route("/api/complaints/direct", methods=["POST"])
def complaints_create_direct():
    """Create a complaint directly from the Voice-Guided or Manual Smart Form."""
    user, err = _require_auth()
    if err:
        return err
    payload = request.get_json(silent=True) or {}
    raw_category = str(payload.get("category") or "").strip()
    issue_text = str(payload.get("issue_text") or "").strip()
    location = str(payload.get("location") or "").strip()
    duration = str(payload.get("duration") or "").strip()
    details = str(payload.get("details") or "").strip() or "None provided"
    language = detect_language(
        issue_text or details,
        requested=str(payload.get("language") or "en"),
        fallback="en",
    )

    category = (
        normalize_category(raw_category)
        or classify_category(issue_text)
        or (issue_text and "Other")
    )
    if not category:
        return jsonify({"error": "Please describe or select the civic issue."}), 400

    loc_val, loc_valid, loc_error = validate_location_input(location, location, language)
    if not loc_valid:
        return jsonify({"error": loc_error}), 400

    dur_val, dur_valid, dur_error = validate_duration_input(duration, extract_duration(duration), language)
    if not dur_valid:
        return jsonify({"error": dur_error}), 400

    department = db.CATEGORIES.get(category, db.CATEGORIES["Other"])
    complaint = db.create_complaint(
        category=category,
        department=department,
        location=loc_val,
        duration=dur_val,
        details=details,
        language=language,
        status="Submitted",
        user_id=user["id"],
    )
    spoken = _submitted_message(complaint, language)
    audio_b64 = call_voice_service_speak(spoken, language)
    return jsonify({
        "complaint": complaint,
        "spoken_text": spoken,
        "audio_base64": audio_b64,
    }), 201


@app.route("/api/complaints", methods=["GET"])
def complaints_list():
    user, err = _require_auth()
    if err:
        return err
    scope = (request.args.get("scope") or "all").strip().lower()
    if scope == "mine":
        return jsonify({"complaints": db.list_complaints(user_id=user["id"])})
    if scope == "active":
        return jsonify({"complaints": db.list_complaints(active_only=True)})
    return jsonify({"complaints": db.list_complaints()})


@app.route("/api/complaints/<reference_id>", methods=["GET"])
def complaint_get(reference_id):
    _, err = _require_auth()
    if err:
        return err
    complaint = db.get_complaint(reference_id)
    if complaint is None:
        return jsonify({"error": "complaint not found",
                        "reference_id": reference_id}), 404
    return jsonify({"complaint": complaint})


@app.route("/api/complaints/<reference_id>/status", methods=["PATCH"])
def complaint_status(reference_id):
    _, err = _require_auth()
    if err:
        return err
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


# --------------------------------------------------------------------------
# AI Website Assistant (Phase 4+): grounded QA, navigation, form help
# --------------------------------------------------------------------------

def _assistant_modules():
    try:
        from services import assistant as assistant_service  # type: ignore
        from services import navigation_registry as nav_registry  # type: ignore
        from services import website_knowledge as website_knowledge  # type: ignore
        from services.gemini_key_manager import get_gemini_manager  # type: ignore
    except Exception:
        from backend.services import assistant as assistant_service  # type: ignore
        from backend.services import navigation_registry as nav_registry  # type: ignore
        from backend.services import website_knowledge as website_knowledge  # type: ignore
        from backend.services.gemini_key_manager import get_gemini_manager  # type: ignore
    return assistant_service, nav_registry, website_knowledge, get_gemini_manager


@app.route("/api/assistant/message", methods=["POST"])
def assistant_message():
    """Natural-language website assistant. Validated, grounded, no arbitrary actions."""
    assistant_service, _, _, _ = _assistant_modules()
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message") or payload.get("text") or "").strip()
    language = str(payload.get("language") or "auto").strip() or "auto"
    context = payload.get("context") or {}
    if not isinstance(context, dict):
        context = {}
    try:
        result = assistant_service.handle_message(message, language=language, context=context)
    except Exception as exc:  # noqa: BLE001 - never crash; degrade gracefully
        return jsonify({
            "success": False,
            "intent": "UNCLEAR",
            "response": "Sorry, I had trouble processing that. Please try again.",
            "action": {"type": "NONE", "target": None},
            "requires_confirmation": False,
            "key_warning": f"assistant error: {exc.__class__.__name__}",
        }), 200
    return jsonify(result), 200


@app.route("/api/assistant/voice", methods=["POST"])
def assistant_voice():
    """Voice assistant turn. Accepts multipart `audio` OR JSON `text`/`transcript`.

    Transcription reuses the existing voice pipeline + Gemini (shared key
    manager). Degrades gracefully (key_warning) when no key / voice-service.
    """
    assistant_service, _, _, _ = _assistant_modules()
    language = (request.form.get("language") or request.args.get("language") or "auto").strip() or "auto"
    session_id = (request.form.get("session_id") or "").strip()
    context_raw = request.form.get("context") or ""
    try:
        context = json.loads(context_raw) if context_raw else {}
    except (ValueError, TypeError):
        context = {}
    if not isinstance(context, dict):
        context = {}

    transcript = ""
    key_warning = None

    if request.is_json:
        data = request.get_json(silent=True) or {}
        transcript = str(data.get("text") or data.get("transcript") or "").strip()
        language = str(data.get("language") or language)
        ctx = data.get("context")
        if isinstance(ctx, dict):
            context = ctx
    else:
        transcript = (request.form.get("transcript") or request.form.get("text") or "").strip()
        audio = request.files.get("audio")
        if not transcript and audio is not None and audio.filename:
            audio_bytes = audio.read()
            mime = audio.mimetype or "audio/webm"
            # 1) shared-key Gemini multimodal transcription
            try:
                gem = nlu.transcribe_and_analyze_audio_gemini(audio_bytes, mime, language)
            except Exception:
                gem = None
            if gem and gem.get("transcript"):
                transcript = str(gem["transcript"]).strip()
            else:
                # 2) optional external voice-service
                try:
                    audio.seek(0)
                    nlu_voice, key_warning = call_voice_service_process_audio(audio, "START", language)
                except Exception:
                    nlu_voice, key_warning = None, "voice-service unreachable"
                if nlu_voice:
                    transcript = str(nlu_voice.get("transcript") or nlu_voice.get("text") or "").strip()
            if not transcript:
                key_warning = key_warning or "Could not transcribe audio; type your message or set a Gemini key."

    if not transcript:
        return jsonify({
            "success": True, "intent": "UNCLEAR",
            "response": "Sorry, I couldn't hear that clearly. Please repeat or type your message.",
            "action": {"type": "NONE", "target": None}, "requires_confirmation": False,
            "transcript": "", "key_warning": key_warning or "no transcript",
            "session_id": session_id,
        }), 200

    try:
        result = assistant_service.handle_message(transcript, language=language, context=context)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"success": False, "intent": "UNCLEAR",
                        "response": "Sorry, I had trouble processing that.",
                        "action": {"type": "NONE", "target": None},
                        "key_warning": exc.__class__.__name__}), 200

    result["transcript"] = transcript
    result["session_id"] = session_id
    if key_warning and not result.get("key_warning"):
        result["key_warning"] = key_warning
    return jsonify(result), 200


@app.route("/api/assistant/knowledge", methods=["GET"])
def assistant_knowledge():
    """Grounded website knowledge + registered navigation targets."""
    _, nav_registry, website_knowledge, _ = _assistant_modules()
    return jsonify({
        "knowledge": website_knowledge.knowledge_overview(),
        "navigation": nav_registry.list_targets(),
    }), 200


@app.route("/api/assistant/health", methods=["GET"])
def assistant_health():
    """Assistant + safe Gemini key-manager status. NEVER exposes key values."""
    _, _, _, get_gemini_manager = _assistant_modules()
    try:
        status = get_gemini_manager().status()
    except Exception:
        status = {"configured_keys": 0, "available_keys": 0, "error": "manager unavailable"}
    try:
        _, _, website_knowledge, _ = _assistant_modules()
        kb_ok = bool(website_knowledge.knowledge_overview())
    except Exception:
        kb_ok = False
    return jsonify({
        "status": "ok",
        "service": "assistant",
        "knowledge_loaded": kb_ok,
        "gemini": status,
    }), 200


@app.route("/api/assistant/speak", methods=["POST"])
def assistant_speak():
    """Natural human-like spoken output for the assistant (public; no user data).

    Routes through the shared Gemini key manager (Gemini TTS) with edge-tts
    fallback. Gemini keys stay server-side. `audio_base64` is nullable.
    """
    payload = request.get_json(silent=True) or {}
    text = str(payload.get("text") or "").strip()
    language = str(payload.get("language") or "en").strip() or "en"
    if not text:
        return jsonify({"error": "text is required"}), 400
    try:
        audio_b64 = call_voice_service_speak(text, language)
    except Exception:
        audio_b64 = None
    return jsonify({"audio_base64": audio_b64, "language": language}), 200
