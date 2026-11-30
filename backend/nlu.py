"""
Multilingual NLU & Civic Issue Identification Engine.
Supports English, Telugu, Hindi, and code-mixed speech (Tenglish, Hinglish).
Provides both Google Gemini GenAI integration and a standalone rule-based NLU fallback.
"""

import os
import re
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Categories catalog with metadata
CATEGORIES = {
    "garbage_collection": {
        "id": "garbage_collection",
        "name": "Garbage Collection Complaint",
        "icon": "🗑️",
        "department": "Sanitation & Solid Waste Management",
        "keywords": [
            # English
            "garbage", "trash", "waste", "rubbish", "dump", "bin", "dustbin", "litter",
            "debris", "refuse", "not collected", "uncollected", "stinking waste",
            # Hindi / Hinglish
            "kachra", "kachada", "kooda", "kuda", "safai", "kachre", "gandagi",
            "कचरा", "कूड़ा", "गंदगी", "सफाई",
            # Telugu / Tenglish
            "chettha", "chetta", "chetha", "duste", "aparishubhrata", "chethakunda",
            "చెత్త", "కచరా", "అపరిశుభ్రత", "చెత్తకుండీ"
        ]
    },
    "drainage_sewage": {
        "id": "drainage_sewage",
        "name": "Drainage & Sewage Issue",
        "icon": "🚰",
        "department": "Drainage & Sewerage Board",
        "keywords": [
            # English
            "drain", "drainage", "sewage", "sewer", "gutter", "overflow", "blocked drain",
            "manhole", "stink", "foul smell", "clogged", "waste water", "choked",
            # Hindi / Hinglish
            "naali", "nali", "naala", "nala", "gatar", "gutter", "seewer", "badboo",
            "नाली", "गटर", "सीवर", "बदबू", "नाला",
            # Telugu / Tenglish
            "drainage", "kaluva", "murugu", "drayineji", "kaluvalu", "vasana",
            "డ్రైనేజీ", "కాలువ", "మురుగు", "దుర్వాసన"
        ]
    },
    "damaged_roads": {
        "id": "damaged_roads",
        "name": "Damaged Roads & Potholes",
        "icon": "🚧",
        "department": "Roads & Public Works Department (PWD)",
        "keywords": [
            # English
            "road", "pothole", "potholes", "crater", "broken road", "damaged road",
            "tar", "asphalt", "patchwork", "accident", "speed breaker", "uneven road",
            # Hindi / Hinglish
            "sadak", "sarak", "gaddha", "gaddhe", "rasta", "khatta", "tooti sadak",
            "सड़क", "गड्ढा", "गड्ढे", "रास्ता", "टूटी सड़क",
            # Telugu / Tenglish
            "road", "roddu", "guntha", "gunthalu", "guntalu", "rahadari", "pagilipoyina",
            "రోడ్డు", "గుంతలు", "గుంత", "రహదారి"
        ]
    },
    "streetlights": {
        "id": "streetlights",
        "name": "Streetlight Malfunction",
        "icon": "💡",
        "department": "Electricity & Street Lighting Division",
        "keywords": [
            # English
            "streetlight", "street light", "streetlamp", "lamp", "pole", "bulb",
            "dark", "darkness", "light not working", "flickering light", "no light",
            # Hindi / Hinglish
            "light", "bijli", "batti", "khamba", "andhera", "street light kharab",
            "लाइट", "बिजली", "बत्ती", "खंभा", "अंधेरा",
            # Telugu / Tenglish
            "light", "vidhi deepam", "veedhi deepam", "deepam", "velagadam ledu",
            "cheekati", "current pole", "stambham",
            "లైట్", "వీధి దీపం", "దీపం", "చీకటి", "స్తంభం", "వెలగడం లేదు"
        ]
    },
    "water_supply": {
        "id": "water_supply",
        "name": "Water Supply Problem",
        "icon": "💧",
        "department": "Water Supply & Distribution Board",
        "keywords": [
            # English
            "water", "drinking water", "tap", "pipeline", "pipe leak", "water shortage",
            "low pressure", "dirty water", "contaminated water", "no water supply", "tanker",
            # Hindi / Hinglish
            "paani", "pani", "nal", "peyejal", "supply band", "pani nahi aa raha",
            "पानी", "नल", "पेयजल", "जल",
            # Telugu / Tenglish
            "neellu", "neeru", "tagu neeru", "taaguneeru", "pipe", "leakeji", "neellu ravadam ledu",
            "నీళ్లు", "నీరు", "తాగునీరు", "పైప్", "పైపు లీక్", "నీళ్లు రావడం లేదు"
        ]
    }
}

# Regex patterns for slot extraction
DURATION_PATTERNS = [
    r"(\b\w+\s+(?:days?|weeks?|months?|hours?)\b)",
    r"(\b\d+\s*(?:days?|weeks?|months?|hours?|din|hafte|roz|roju|rojulu)\b)",
    r"(\b(?:since|for)\s+[\w\s]{2,15}\b)",
    r"(\b\d+\s*రోజులు?\b)",
    r"(\b\d+\s*రోజులుగా\b)",
    r"(\b\d+\s*दिन(?:\s*से)?\b)",
    r"(\b\d+\s*हफ़्ते(?:\s*से)?\b)",
    r"(\bగడిచిన\s*[\w\s]{2,15}\b)",
    r"(\bचार\s*दिन\b)",
    r"(\bనాలుగు\s*రోజులు\b)"
]

LOCATION_PATTERNS = [
    r"(\b(?:near|in front of|behind|opposite|beside|at|across|outside|around)\s+(?:our|my|the)?\s*[\w\s]{2,30}\b)",
    r"(\b(?:house|home|street|colony|area|lane|cross|road|main road|bazaar|market|nagar)\b)",
    r"(\bమా\s*ఇంటి\s*(?:దగ్గర|ముందు|వెనుక|పక్కన)\b)",
    r"(\b(?:కాలనీలో|వీధిలో|రోడ్డుపై)\b)",
    r"(\bहमारे\s*घर\s*के\s*(?:पास|सामने|पीछे)\b)",
    r"(\b(?:गली\s*में|मोहल्ले\s*में|सड़क\s*पर)\b)",
    r"(\bnear\s+our\s+house\b)",
    r"(\bnear\s+my\s+house\b)"
]

def extract_slots(text: str) -> Dict[str, Optional[str]]:
    """Extract location, duration, and urgency indicators from text."""
    duration = None
    location = None
    
    # Extract duration
    for pattern in DURATION_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            duration = match.group(0).strip()
            break
            
    # Extract location
    for pattern in LOCATION_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            location = match.group(0).strip()
            break

    # Determine urgency
    urgency = "medium"
    urgency_high_keywords = [
        "accident", "dangerous", "emergency", "overflowing", "hazard", "sick",
        "stinking", "rotting", "4 days", "four days", "5 days", "one week",
        "1 week", "months", "critical", "severe", "darkness", "crime",
        "ప్రమాదం", "భయంకరంగా", "దుర్వాసన", "నాలుగు రోజులు", "चार दिन", "खतरा", "हादसा"
    ]
    if any(k in text.lower() for k in urgency_high_keywords):
        urgency = "high"
        
    return {
        "duration": duration,
        "location": location,
        "urgency": urgency
    }

def detect_language(text: str) -> str:
    """Detect primary language: Telugu (te), Hindi (hi), English (en), or mixed."""
    telugu_chars = len(re.findall(r'[\u0C00-\u0C7F]', text))
    hindi_chars = len(re.findall(r'[\u0900-\u097F]', text))
    total_chars = len(text.strip())
    
    if total_chars == 0:
        return "en"
    if telugu_chars / total_chars > 0.15:
        return "te"
    if hindi_chars / total_chars > 0.15:
        return "hi"
    
    # Check for Tenglish/Hinglish romanized cues
    tenglish_cues = ["chettha", "guntalu", "neellu", "kaluva", "velagadam", "ledu", "undhi", "ikkada"]
    hinglish_cues = ["kachra", "sadak", "paani", "naali", "kharab", "hai", "nahi", "raha", "yahan"]
    
    lower_text = text.lower()
    if any(cue in lower_text for cue in tenglish_cues):
        return "te-Latn (Tenglish)"
    if any(cue in lower_text for cue in hinglish_cues):
        return "hi-Latn (Hinglish)"
        
    return "en"

def generate_english_translation(text: str, detected_lang: str, category: str, slots: Dict[str, Any]) -> str:
    """Provides English translation for Indian languages or returns original if English."""
    if detected_lang == "en":
        return text
        
    # Known phrase translations
    known_phrases = {
        "మా కాలనీలో చెత్త కుప్పలు పేరుకుపోయాయి నాలుగు రోజులుగా ఎవరూ తీయలేదు": "Garbage has accumulated in our colony for four days and nobody has collected it.",
        "మా ఇంటి దగ్గర నాలుగు రోజులుగా చెత్త తీయడం లేదు చాలా వాసన వస్తుంది": "Garbage has not been collected near our house for four days and it smells foul.",
        "మా ఇంటి దగ్గర నాలుగు రోజులుగా చెత్త తీయడం లేదు": "Garbage has not been collected near our house for four days.",
        "हमारे घर के पास कचरा चार दिन से पड़ा है और कोई उठाने नहीं आया": "There has been garbage lying near our house for four days and nobody has collected it.",
        "हमारे घर के पास कचरा चार दिन से पड़ा है और कोई नहीं आया": "There has been garbage lying near our house for four days and nobody came.",
        "వీధి దీపం పని చేయడం లేదు చాలా చీకటిగా ఉంది": "The streetlight is not working and it is very dark.",
        "స్ట్రీట్ లైట్లు వెలగడం లేదు": "The streetlights are not turning on.",
        "पानी की सप्लाई नहीं आ रही है": "Water supply is not coming.",
        "తాగునీరు రావడం లేదు": "Drinking water supply is not coming."
    }
    
    stripped = text.strip()
    if stripped in known_phrases:
        return known_phrases[stripped]
        
    # Slot-based translation synthesis
    cat_names = {
        "garbage_collection": "Garbage has accumulated and is not collected",
        "drainage_sewage": "Drainage water is overflowing and blocked",
        "damaged_roads": "The road is damaged with severe potholes",
        "streetlights": "The streetlights are not working",
        "water_supply": "Water supply is disrupted"
    }
    base = cat_names.get(category, "Civic complaint reported")
    loc_part = f" near {slots.get('location')}" if slots.get("location") else ""
    dur_part = f" for {slots.get('duration')}" if slots.get("duration") else ""
    return f"{base}{loc_part}{dur_part}."

def rule_based_classify(text: str, language_hint: Optional[str] = None) -> Dict[str, Any]:
    """Fallback rule-based NLU classification."""
    clean_text = text.lower()
    scores = {}
    
    for cat_id, info in CATEGORIES.items():
        score = 0
        matched_words = []
        for kw in info["keywords"]:
            pattern = r'\b' + re.escape(kw.lower()) + r'\b'
            if re.search(pattern, clean_text) or kw.lower() in clean_text:
                score += 1
                matched_words.append(kw)
        scores[cat_id] = (score, matched_words)
        
    best_cat = "other"
    best_score = 0
    best_matches = []
    
    for cat_id, (score, matches) in scores.items():
        if score > best_score:
            best_score = score
            best_cat = cat_id
            best_matches = matches
            
    detected_lang = language_hint if (language_hint and language_hint != "auto") else detect_language(text)
    slots = extract_slots(text)
    
    category_meta = CATEGORIES.get(best_cat, {
        "id": "other",
        "name": "General Civic Complaint",
        "icon": "📋",
        "department": "Municipal Grievance Cell"
    })
    
    confidence = min(0.95, max(0.60, 0.5 + 0.15 * best_score)) if best_cat != "other" else 0.40
    translation = generate_english_translation(text, detected_lang, best_cat, slots)
    
    return {
        "category": best_cat,
        "category_name": category_meta["name"],
        "category_icon": category_meta["icon"],
        "department": category_meta["department"],
        "confidence": confidence,
        "urgency": slots["urgency"],
        "location": slots["location"],
        "duration": slots["duration"],
        "detected_language": detected_lang,
        "translation": translation,
        "matched_keywords": best_matches,
        "summary": translation,
        "source": "rule_based_nlu"
    }

def _gemini_manager():
    """Shared Gemini key manager (multi-key failover); None if SDK missing."""
    try:
        from services.gemini_key_manager import get_gemini_manager, GeminiError  # type: ignore
    except Exception:
        try:
            from backend.services.gemini_key_manager import get_gemini_manager, GeminiError  # type: ignore
        except Exception:
            return None
    return get_gemini_manager()


def _gemini_configured() -> bool:
    mgr = _gemini_manager()
    return bool(mgr and mgr.configured_keys > 0)


def analyze_with_gemini(text: str, language_hint: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Use Google GenAI SDK via the shared Gemini key manager; None on failure."""
    mgr = _gemini_manager()
    if mgr is None or mgr.configured_keys == 0:
        return None

    try:
        system_prompt = """You are a smart civic grievance analyzer for an Indian municipal voice platform.
Analyze citizen complaint texts (which may be in English, Telugu, Hindi, Tenglish, or Hinglish).
Identify:
1. Category: one of ["garbage_collection", "drainage_sewage", "damaged_roads", "streetlights", "water_supply", "other"]
2. Category Name (Human-friendly name in English)
3. Urgency: one of ["low", "medium", "high", "critical"]
4. Location mentioned (or null)
5. Duration mentioned (or null)
6. Translation: Clear English translation of what was said by the citizen (if already English, keep it verbatim)
7. Summary: A crisp 1-sentence summary of the issue
8. Detected language (e.g., 'Telugu', 'Hindi', 'English', 'Tenglish', 'Hinglish')
9. Confidence score (0.0 to 1.0)

Return JSON with exact keys:
{
  "category": "...",
  "category_name": "...",
  "urgency": "...",
  "location": "...",
  "duration": "...",
  "translation": "...",
  "summary": "...",
  "detected_language": "...",
  "confidence": 0.95
}"""

        prompt = f'Citizen Complaint Text: "{text}"'
        if language_hint and language_hint != "auto":
            prompt += f"\nCitizen Preferred Language: {language_hint}"

        result_text = mgr.generate_content(
            contents=[prompt],
            system_instruction=system_prompt,
            response_mime_type="application/json",
            temperature=0.2,
            model="gemini-2.5-flash",
        )

        parsed = json.loads(result_text.strip())

        cat_id = parsed.get("category", "other")
        meta = CATEGORIES.get(cat_id, {
            "name": parsed.get("category_name", "Civic Complaint"),
            "icon": "\U0001F4CB",
            "department": "Municipal Grievance Cell"
        })

        return {
            "category": cat_id,
            "category_name": meta.get("name", parsed.get("category_name")),
            "category_icon": meta.get("icon", "\U0001F4CB"),
            "department": meta.get("department", "Municipal Grievance Cell"),
            "confidence": float(parsed.get("confidence", 0.9)),
            "urgency": parsed.get("urgency", "medium"),
            "location": parsed.get("location"),
            "duration": parsed.get("duration"),
            "translation": parsed.get("translation", text),
            "detected_language": parsed.get("detected_language", detect_language(text)),
            "summary": parsed.get("summary", text),
            "source": "gemini_genai"
        }
    except Exception as e:
        logger.warning(f"Gemini API analysis failed: {e}. Falling back to rule-based NLU.")
        return None


def transcribe_and_analyze_audio_gemini(audio_bytes: bytes, mime_type: str = "audio/webm", language_hint: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Transcribe audio directly and extract civic issue using Gemini Multimodal,
    routed through the shared Gemini key manager."""
    mgr = _gemini_manager()
    if mgr is None or mgr.configured_keys == 0:
        return None

    try:
        from google.genai import types

        system_prompt = """You are a multilingual Indian civic voice assistant.
Listen to the user's audio complaint carefully (it can be in Telugu, Hindi, English, Tenglish, or Hinglish).
Perform:
1. Transcribe the audio verbatim into text as spoken.
2. Provide a clear English translation of the speech (translation).
3. Identify the civic issue and extract slot details:
   - category: one of ["garbage_collection", "drainage_sewage", "damaged_roads", "streetlights", "water_supply", "other"]
   - category_name: human friendly category title (e.g. "Garbage Collection Complaint")
   - urgency: ["low", "medium", "high", "critical"]
   - location: location extracted from audio (or null)
   - duration: duration problem has persisted (or null)
   - summary: concise summary of the issue
   - detected_language: primary language spoken
   - confidence: score between 0.0 and 1.0

Return ONLY valid JSON matching this schema:
{
  "transcript": "...",
  "translation": "...",
  "category": "...",
  "category_name": "...",
  "urgency": "...",
  "location": "...",
  "duration": "...",
  "summary": "...",
  "detected_language": "...",
  "confidence": 0.95
}"""

        audio_part = types.Part.from_bytes(
            data=audio_bytes,
            mime_type=mime_type
        )

        prompt = "Listen to this civic problem report and provide transcription, English translation, and structured classification."
        if language_hint and language_hint != "auto":
            prompt += f" The speaker's chosen language is {language_hint}."

        result_text = mgr.generate_content(
            contents=[audio_part, prompt],
            system_instruction=system_prompt,
            response_mime_type="application/json",
            temperature=0.1,
            model="gemini-2.5-flash",
        )

        parsed = json.loads(result_text.strip())
        cat_id = parsed.get("category", "other")
        meta = CATEGORIES.get(cat_id, {
            "name": parsed.get("category_name", "Civic Complaint"),
            "icon": "\U0001F4CB",
            "department": "Municipal Grievance Cell"
        })

        parsed["category_icon"] = meta.get("icon", "\U0001F4CB")
        parsed["department"] = meta.get("department", "Municipal Grievance Cell")
        parsed["source"] = "gemini_multimodal_audio"
        return parsed
    except Exception as e:
        logger.warning(f"Gemini multimodal audio processing failed: {e}")
        return None


def process_civic_text(text: str, language_hint: Optional[str] = None) -> Dict[str, Any]:
    """Process civic issue text: try Gemini first, then fallback to rule-based NLU."""
    if not text or not text.strip():
        return {
            "error": "Empty input text",
            "category": "other",
            "category_name": "Unknown",
            "confidence": 0.0
        }
        
    gemini_result = analyze_with_gemini(text, language_hint)
    if gemini_result:
        gemini_result["transcript"] = text
        return gemini_result
        
    result = rule_based_classify(text, language_hint)
    result["transcript"] = text
    return result
