"""Assistant orchestration service.

Combines: Gemini (via shared key manager) + grounded website knowledge +
navigation registry + existing civic NLU. Produces a strict, validated
action contract. NEVER executes arbitrary JS / navigates arbitrary URLs;
all navigation targets are validated against the registry. Never invents
features/pages/policies; grounds answers in retrieved knowledge + says when
it doesn't know.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from . import navigation_registry as nav
from . import website_knowledge as wk

try:
    from .gemini_key_manager import GeminiError, get_gemini_manager
except Exception:  # pragma: no cover
    GeminiError = Exception  # type: ignore
    get_gemini_manager = None  # type: ignore

# ---------------- intents ----------------

INTENTS = [
    "WEBSITE_QUESTION", "NAVIGATION", "EXPLAIN_PAGE", "NEXT_STEP",
    "REGISTER_COMPLAINT", "FILL_FIELD", "CHECK_STATUS",
    "PROBLEM_IDENTIFICATION", "LANGUAGE_SWITCH", "HELP", "SMALLTALK", "UNCLEAR",
]

ACTION_TYPES = ["NONE", "NAVIGATE", "OPEN_FORM", "FILL_FIELD", "HIGHLIGHT", "CONFIRM"]

# ---------------- complaint form schema (real fields; stable ids) ----------------

COMPLAINT_FORM_ID = "raise-complaint"
COMPLAINT_FORM_FIELDS = [
    {"field": "category", "label": "Civic issue category", "type": "dropdown",
     "element_id": "field-category", "required": True,
     "options": ["Garbage Collection", "Blocked Drainage", "Damaged Road",
                 "Broken Streetlight", "Water Supply", "Other"]},
    {"field": "issue", "label": "Describe the problem", "type": "textarea",
     "element_id": "field-issue", "required": True},
    {"field": "location", "label": "Location (street / colony / ward / landmark)",
     "type": "text", "element_id": "m-location", "required": True},
    {"field": "duration", "label": "How long it has been happening",
     "type": "text", "element_id": "m-duration", "required": True},
    {"field": "details", "label": "Additional details", "type": "textarea",
     "element_id": "m-details", "required": False},
]

# map voice-service snake ids -> app display category
_SNAKE_TO_LABEL = {
    "garbage_collection": "Garbage Collection",
    "drainage_sewage": "Blocked Drainage",
    "blocked_drainage": "Blocked Drainage",
    "damaged_roads": "Damaged Road",
    "damaged_road": "Damaged Road",
    "streetlights": "Broken Streetlight",
    "streetlight": "Broken Streetlight",
    "water_supply": "Water Supply",
    "other": "Other",
}

# language switch phrases
_LANG_SWITCH = {
    "te": ["telugu", "తెలుగు", "set telugu", "switch to telugu", "తెలుగులో", "te"],
    "hi": ["hindi", "हिंदी", "hindi", "set hindi", "switch to hindi", "हिन्दी में", "hi"],
    "en": ["english", "set english", "switch to english", "अंग्रेज़ी", "ఇంగ్లీష్", "en"],
}

# ---------------- civic NLU (reuse existing backend NLU) ----------------

def _civic_nlu(text: str, language_hint: str) -> Dict[str, Any]:
    try:
        from nlu import rule_based_classify  # backend/nlu.py
    except Exception:
        try:
            from backend.nlu import rule_based_classify  # type: ignore
        except Exception:
            return {"category": None}
    try:
        return rule_based_classify(text, language_hint)
    except Exception:
        return {"category": None}


def suggested_category(text: str, language_hint: str = "auto") -> Optional[str]:
    nlu_res = _civic_nlu(text, language_hint)
    cat = nlu_res.get("category")
    if not cat or cat == "other":
        return None
    return _SNAKE_TO_LABEL.get(cat, cat if cat in _SNAKE_TO_LABEL.values() else None)


def detect_language(text: str, requested: str = "auto") -> str:
    if requested in ("te", "hi", "en"):
        return requested
    t = text or ""
    if re.search(r"[ఀ-౿]", t):
        return "te"
    if re.search(r"[ऀ-ॿ]", t):
        return "hi"
    return "en"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


# ---------------- built-in intent fallback ----------------

_NAV_PATTERNS = re.compile(
    r"\b(open|go to|take me to|navigate to|show|show me|go back|back to|"
    r"switch to|move to|launch|view)\b", re.IGNORECASE)

_STATUS_WORDS = ["status", "track", "where is my", "my complaint", "check my complaint",
                 "reference", "civ-2026", "స్థితి", "स्थिति", "स्टेटस", "తనిఖీ"]
_REGISTER_WORDS = ["raise complaint", "report a complaint", "complaint registration", "open complaint registration",
                   "register complaint", "report issue", "report problem",
                   "register complaint", "new complaint", "file complaint", "submit a complaint",
                   "help me submit", "i want to register", "i want to report", "add complaint",
                   "ఫిర్యాదు", "शिकायत"]
_HELP_WORDS = ["help", "what can you do", "how does this work", "how do i", "faq", "what is this"]
_EXPLAIN_WORDS = ["explain this page", "explain this", "what is on this page", "what should i do",
                  "what should i do next", "why am i getting this error", "next step"]
_NEXT_WORDS = ["next step", "what should i do next", "go to the next step", "continue"]


def _match_nav_target(text: str) -> Optional[str]:
    t = _norm(text)
    # explicit registered name/alias match
    for tgt in nav.NAVIGATION_REGISTRY:
        cands = [tgt["name"], tgt["title"].lower(), tgt["route"].lower()] + \
                [a.lower() for a in tgt.get("aliases", [])]
        for c in cands:
            if c and c in t:
                return tgt["name"]
    return None


def _has_phrase(text: str, phrase: str) -> bool:
    phrase = _norm(phrase)
    if not phrase:
        return False
    return re.search(r"(?<![\w])" + re.escape(phrase) + r"(?![\w])", text) is not None


def _match_nav_target(text: str) -> Optional[str]:
    t = _norm(text)
    for tgt in nav.NAVIGATION_REGISTRY:
        cands = [tgt["name"], tgt["title"].lower(), tgt["route"].lower()] + \
                [a.lower() for a in tgt.get("aliases", [])]
        for c in cands:
            if c and _has_phrase(t, c):
                return tgt["name"]
    return None


def builtin_intent(message: str, context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    t = _norm(message)
    if not t:
        return {"intent": "UNCLEAR", "target": None}

    # 1. language switch
    for lang, words in _LANG_SWITCH.items():
        if any(_has_phrase(t, w) for w in words) and any(
                k in t for k in ("language", "set", "switch", "telugu", "hindi", "english",
                                 "తెలుగు", "हिंदी", "हिन्दी", "ఇంగ్లీష్")):
            if any(k in t for k in ("telugu", "తెలుగు", "hindi", "हिंदी", "हिन्दी", "english", "ఇంగ్లీష్")):
                return {"intent": "LANGUAGE_SWITCH", "target_language": lang}

    # 2. explicit complaint registration
    if any(_has_phrase(t, w) for w in _REGISTER_WORDS):
        return {"intent": "REGISTER_COMPLAINT", "target": "complaint-registration"}

    # 3. navigation to a known registered target
    target = _match_nav_target(t)
    if target:
        return {"intent": "NAVIGATION", "target": target}

    # 4. status check
    if any(_has_phrase(t, w) for w in _STATUS_WORDS):
        return {"intent": "CHECK_STATUS", "target": "status"}

    # 5. navigation verb but no known target -> invalid; do not navigate anywhere
    if _NAV_PATTERNS.search(t):
        if any(w in t for w in _NEXT_WORDS):
            return {"intent": "NEXT_STEP", "target": None}
        return {"intent": "NAVIGATION", "target": None, "invalid_target": True}

    # 6. explain current page / next step
    if any(_has_phrase(t, w) for w in _NEXT_WORDS):
        return {"intent": "NEXT_STEP", "target": None}
    if any(w in t for w in _EXPLAIN_WORDS):
        return {"intent": "EXPLAIN_PAGE" if ("explain" in t or "this page" in t) else "NEXT_STEP", "target": None}

    # 7. civic problem identification
    cat = suggested_category(t)
    if cat:
        return {"intent": "PROBLEM_IDENTIFICATION", "category": cat, "target": "complaint-registration"}

    # 8. help
    if any(w in t for w in _HELP_WORDS):
        return {"intent": "HELP", "target": "help"}

    return {"intent": "WEBSITE_QUESTION"}


# ---------------- Gemini-assisted intent + answer ----------------

def _gemini():
    if get_gemini_manager is None:
        return None
    try:
        mgr = get_gemini_manager()
    except Exception:
        return None
    return mgr if mgr.configured_keys > 0 else None


_ASSISTANT_SYSTEM = """You are CivicVoice's website assistant for a civic-complaint app in India.
Answer ONLY from the provided WEBSITE KNOWLEDGE; never invent features, pages, or policies.
Support English, Telugu, Hindi, Tenglish, Hinglish; reply in the user's language.
You cannot execute code or navigate arbitrary URLs. Navigation `target` MUST be one of REGISTERED_TARGETS or null.
Never claim a form was submitted; never say a complaint was created. Require explicit confirmation before submission.
Return ONLY JSON:
{
  "intent": one of INTENTS,
  "response": short user-facing reply grounded in knowledge,
  "action": {"type": one of ACTION_TYPES, "target": registered target or null, "field": string|null, "value": string|null},
  "requires_confirmation": boolean,
  "target_language": "te"|"hi"|"en"|null,
  "suggested_category": string|null,
  "confidence": 0.0
}"""


def _gemini_answer(message: str, language: str, context: Dict[str, Any],
                   knowledge_snippets: List[Dict[str, str]]) -> Optional[Dict[str, Any]]:
    mgr = _gemini()
    if mgr is None:
        return None
    knowledge_block = "\n".join(f"- {s['title']}: {s['text']}" for s in knowledge_snippets)
    payload = (
        "WEBSITE KNOWLEDGE:\n" + wk_overview_safe() + "\n\nRETRIEVED:\n" + knowledge_block +
        "\n\nREGISTERED_TARGETS: " + json.dumps(nav.target_names()) +
        "\nINTENTS: " + json.dumps(INTENTS) +
        "\nACTION_TYPES: " + json.dumps(ACTION_TYPES) +
        "\nCURRENT CONTEXT: " + json.dumps(context, ensure_ascii=False)[:2000] +
        "\nUSER LANGUAGE: " + language +
        "\nUSER MESSAGE: " + message
    )
    try:
        text = mgr.generate_content(
            contents=[payload],
            system_instruction=_ASSISTANT_SYSTEM,
            response_mime_type="application/json",
            temperature=0.2,
            model="gemini-2.5-flash",
        )
        return json.loads(text.strip())
    except (GeminiError, ValueError, json.JSONDecodeError, Exception):  # noqa: BLE001
        return None


def wk_overview_safe() -> str:
    try:
        k = wk.load_knowledge()
        return json.dumps({
            "app_name": k.get("app_name"),
            "summary": k.get("summary"),
            "services": k.get("services"),
            "complaint_process": k.get("complaint_process"),
            "documents_required": k.get("documents_required"),
            "status_values": k.get("status_values"),
            "languages": k.get("languages"),
        }, ensure_ascii=False)[:4000]
    except Exception:
        return ""


# ---------------- main entry ----------------

def _default_action(intent: str, target: Optional[str]) -> Dict[str, Any]:
    valid = nav.validate_target(target)
    name = valid["name"] if valid else None
    if intent in ("REGISTER_COMPLAINT",) or name == "complaint-registration":
        return {"type": "OPEN_FORM", "target": "complaint-registration",
                "form": COMPLAINT_FORM_ID, "field": None, "value": None}
    if intent == "NAVIGATION" or name in ("help", "home", "landing", "login", "register",
                                          "my-complaints", "all-complaints", "status", "settings"):
        return {"type": "NAVIGATE", "target": name, "field": None, "value": None}
    if intent == "HELP":
        return {"type": "NAVIGATE", "target": "help", "field": None, "value": None}
    return {"type": "NONE", "target": name, "field": None, "value": None}


def handle_message(message: str, language: str = "auto",
                   context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    context = context or {}
    message = (message or "").strip()
    lang = detect_language(message, language if language in ("te", "hi", "en") else "auto")

    if not message:
        return _result(True, "UNCLEAR", _grounded_unclear(lang), {"type": "NONE", "target": None},
                       False, lang, sources=[], key_warning=None)

    snippets = wk.retrieve(message, k=5)

    # baseline (no LLM needed)
    base = builtin_intent(message, context)
    _nlu_full = _civic_nlu(message, lang)
    field_values = {
        "category": suggested_category(message, lang),
        "issue": message,
        "location": _nlu_full.get("location"),
        "duration": _nlu_full.get("duration"),
    }

    # optional Gemini refinement, grounded
    gem = _gemini_answer(message, lang, context, snippets)
    key_warning = None

    intent = base.get("intent", "WEBSITE_QUESTION")
    response = None
    action = _default_action(intent, base.get("target"))
    requires_confirmation = False
    target_language = base.get("target_language")
    suggested = base.get("category") or suggested_category(message, lang)

    if gem:
        gi = str(gem.get("intent", intent)).upper()
        if gi in INTENTS:
            intent = gi
        if gem.get("response"):
            response = str(gem["response"])
        ga = gem.get("action") or {}
        gtype = str(ga.get("type", "")).upper()
        gtarget = nav.validate_target(ga.get("target"))
        if gtype in ACTION_TYPES:
            action = {"type": gtype, "target": gtarget["name"] if gtarget else None,
                      "field": ga.get("field"), "value": ga.get("value")}
            # sanitize: only registered targets; never arbitrary urls
            if gtype == "NAVIGATE" and not gtarget:
                action = {"type": "NONE", "target": None, "field": None, "value": None}
            if gtype == "OPEN_FORM":
                action["target"] = "complaint-registration"
                action["form"] = COMPLAINT_FORM_ID
        requires_confirmation = bool(gem.get("requires_confirmation", requires_confirmation))
        if gem.get("target_language") in ("te", "hi", "en"):
            target_language = gem["target_language"]
        if gem.get("suggested_category"):
            suggested = gem["suggested_category"]
    else:
        if _gemini() is not None:
            key_warning = "Gemini unavailable; answered from built-in knowledge."
        # fall back to retrieval-based grounded answer
        if intent in ("WEBSITE_QUESTION", "HELP", "UNCLEAR", "SMALLTALK"):
            response = _grounded_answer(message, snippets, lang)

    # ---- deterministic overrides for key intents (safe, grounded) ----
    if intent == "LANGUAGE_SWITCH":
        response = response or _lang_switch_msg(target_language or lang)
    elif intent == "REGISTER_COMPLAINT" or (base.get("intent") == "REGISTER_COMPLAINT"):
        intent = "REGISTER_COMPLAINT"
        action = {"type": "OPEN_FORM", "target": "complaint-registration",
                  "form": COMPLAINT_FORM_ID, "field": None, "value": None}
        response = response or _register_msg(lang)
    elif intent == "CHECK_STATUS":
        action = {"type": "NAVIGATE", "target": "status", "field": None, "value": None}
        response = response or _status_msg(lang)
    elif intent == "NAVIGATION":
        tgt = nav.validate_target(base.get("target"))
        if tgt:
            action = {"type": "NAVIGATE", "target": tgt["name"], "field": None, "value": None}
            response = response or _nav_msg(tgt["title"], lang)
        else:
            action = {"type": "NONE", "target": None, "field": None, "value": None}
            response = response or _invalid_target_msg(lang)
    elif intent == "EXPLAIN_PAGE":
        response = response or _explain_msg(context, lang)
    elif intent == "NEXT_STEP":
        response = response or _next_msg(context, lang)
    elif intent == "PROBLEM_IDENTIFICATION":
        action = {"type": "OPEN_FORM", "target": "complaint-registration",
                  "form": COMPLAINT_FORM_ID, "field": None, "value": None}
        response = response or _problem_msg(suggested, lang)

    if not response:
        response = _grounded_answer(message, snippets, lang)

    return _result(True, intent, response, action, requires_confirmation, lang,
                   sources=[{"title": s["title"], "kind": s["kind"]} for s in snippets],
                   key_warning=key_warning, target_language=target_language,
                   suggested_category=suggested, field_values={k: v for k, v in field_values.items() if v})


def _result(success, intent, response, action, requires_confirmation, lang,
            sources, key_warning, target_language=None, suggested_category=None,
            field_values=None) -> Dict[str, Any]:
    return {
        "success": success,
        "intent": intent,
        "response": response,
        "action": action,
        "requires_confirmation": requires_confirmation,
        "detected_language": lang,
        "target_language": target_language,
        "suggested_category": suggested_category,
        "field_values": field_values or {},
        "sources": sources,
        "key_warning": key_warning,
    }


# ---------------- grounded message helpers ----------------

def _grounded_unclear(lang: str) -> str:
    return "Sorry, I didn't understand. Please rephrase your question." if lang != "te" \
        else "క్షమించండి, నాకు అర్థం కాలేదు. దయచేసి మళ్లీ అడగండి."


def _grounded_answer(message: str, snippets: List[Dict[str, str]], lang: str) -> str:
    q = set(_tokens(message)) - _STOPWORDS
    relevant = [s for s in snippets
                if q & (set(_tokens(s["title"] + " " + s["text"])) - _STOPWORDS)]
    pool = relevant or snippets
    if relevant or snippets and _is_general_query(message):
        facts = " ".join(s["text"] for s in pool[:3])
        if lang == "te":
            return f"CivicVoice గురించి తెలిసిన దాని ఆధారంగా: {facts}"
        if lang == "hi":
            return f"CivicVoice के बारे में जो जानता हूँ, उसके आधार पर: {facts}"
        return facts
    return ("I don't have information about that in CivicVoice's website knowledge. "
            "I can only answer about what this app actually does.")


def _is_general_query(message: str) -> bool:
    m = _norm(message)
    return any(w in m for w in ("what is this", "what is civicvoice", "what does this",
                                "what can you do", "what services", "what is the website"))


def _tokens(s: str):
    return _WORD_TOKENS.findall((s or "").lower())


_WORD_TOKENS = re.compile(r"[a-z0-9ఀ-౿ऀ-ॿ]+", re.IGNORECASE)
_STOPWORDS = {"the","a","an","is","are","was","were","what","which","who","how","do","does",
              "i","you","your","yours","we","our","us","to","of","in","on","and","or","can","my","me",
              "this","that","it","for","about","be","with","as","at","by"}


def _lang_switch_msg(lang: str) -> str:
    return {"te": "భాష తెలుగుకు మార్చబడింది.", "hi": "भाषा हिंदी में बदल दी गई।",
            "en": "Language switched to English."}.get(lang, "Language updated.")


def _register_msg(lang: str) -> str:
    if lang == "te":
        return "నేను ఫిర్యాదు నమోదు చేయడంలో సహాయం చేస్తాను. ఫారం తెరుస్తున్నాను; సమస్యను చెప్పండి. సమర్పించే ముందు నేను నిర్ధారణ అడుగుతాను."
    if lang == "hi":
        return "मैं शिकायत दर्ज करने में मदद करूँगा। फॉर्म खोल रहा हूँ; समस्या बताइए। जमा करने से पहले मैं पुष्टि माँगूँगा।"
    return ("I'll help you register a complaint. Opening the form; tell me the "
            "problem. I ask one field at a time and require explicit confirmation before submitting.")


def _status_msg(lang: str) -> str:
    if lang == "te":
        return "మీ ఫిర్యాదులు మరియు స్థితి చూపిస్తున్నాను. మీ reference id చెప్పి స్థితి అడగవచ్చు."
    if lang == "hi":
        return "मैं आपकी शिकायतें और स्थिति दिखा रहा हूँ। आप अपना reference id बताकर स्थिति पूछ सकते हैं।"
    return "Showing your complaints and status. You can quote your reference id to check status."


def _nav_msg(title: str, lang: str) -> str:
    if lang == "te":
        return f"{title} కు తీసుకెళ్తున్నాను."
    if lang == "hi":
        return f"{title} पर ले जा रहा हूँ।"
    return f"Taking you to {title}."


def _invalid_target_msg(lang: str) -> str:
    return ("I can only navigate to known pages: " + ", ".join(nav.target_names()) +
            ". I won't open arbitrary links.")


def _explain_msg(context: Dict[str, Any], lang: str) -> str:
    page = context.get("page") or context.get("title") or context.get("route") or "this page"
    desc = context.get("description") or ""
    extra = (" " + str(desc)) if desc else ""
    return (f"You are on {page}.{extra} I can explain what's here and help you with the next step. "
            f"Ask 'what should I do next' or 'help me fill this section'.")


def _next_msg(context: Dict[str, Any], lang: str) -> str:
    missing = (context.get("form") or {}).get("missing_fields") if isinstance(context.get("form"), dict) else None
    if missing:
        return "Next, please provide: " + ", ".join(missing) + "."
    return "You can continue with the next field, or say 'submit' once everything is filled."


def _problem_msg(cat: Optional[str], lang: str) -> str:
    cat_txt = cat or "a civic issue"
    return (f"That sounds like {cat_txt}. The matching category is suggested; "
            f"I can open the complaint form and help you provide location, duration, and details. "
            f"Nothing is submitted without your confirmation.")
