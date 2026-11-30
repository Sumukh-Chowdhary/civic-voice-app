import os
import io
import base64
import logging
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from nlu import (
    CATEGORIES,
    process_civic_text,
    transcribe_and_analyze_audio_gemini,
    rule_based_classify
)

# Optional edge-tts import
try:
    import edge_tts
    import asyncio
    EDGE_TTS_AVAILABLE = True
except ImportError:
    EDGE_TTS_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("voice-service")

app = Flask(__name__, static_folder=".", static_url_path="")
CORS(app)

# Voice mappings for edge-tts
TTS_VOICES = {
    "te": "te-IN-ShrutiNeural",
    "hi": "hi-IN-SwaraNeural",
    "en": "en-IN-NeerjaNeural",
    "default": "en-IN-NeerjaNeural"
}

@app.route("/", methods=["GET"])
def index():
    """Serves the interactive voice microphone screen."""
    index_path = os.path.join(os.path.dirname(__file__), "index.html")
    if os.path.exists(index_path):
        return send_file(index_path)
    return jsonify({"message": "CivicVoice Service Running. Open /index.html in browser."})

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "voice-service",
        "gemini_key_set": bool(os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("LLM_API_KEY", "").strip()),
        "edge_tts_available": EDGE_TTS_AVAILABLE
    })

@app.route("/categories", methods=["GET"])
def get_categories():
    return jsonify({
        "status": "success",
        "categories": list(CATEGORIES.values())
    })

@app.route("/identify-issue", methods=["POST"])
def identify_issue():
    """Identifies civic issue from text transcript."""
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    language_hint = data.get("language", "auto")
    
    if not text:
        return jsonify({"status": "error", "message": "Text parameter is required"}), 400
        
    result = process_civic_text(text, language_hint)
    return jsonify({
        "status": "success",
        "data": result
    })

@app.route("/transcribe", methods=["POST"])
def transcribe_audio():
    """Transcribes audio payload to text."""
    audio_bytes = None
    mime_type = "audio/webm"
    language_hint = "auto"
    
    if "file" in request.files:
        audio_file = request.files["file"]
        audio_bytes = audio_file.read()
        mime_type = audio_file.mimetype or "audio/webm"
        language_hint = request.form.get("language", "auto")
    elif request.is_json:
        data = request.get_json()
        b64 = data.get("audio_base64", "")
        if b64:
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            audio_bytes = base64.b64decode(b64)
            mime_type = data.get("mime_type", "audio/webm")
            language_hint = data.get("language", "auto")
            
    if not audio_bytes:
        return jsonify({"status": "error", "message": "No audio file or base64 payload provided"}), 400

    gemini_result = transcribe_and_analyze_audio_gemini(audio_bytes, mime_type, language_hint)
    if gemini_result and gemini_result.get("transcript"):
        return jsonify({
            "status": "success",
            "transcript": gemini_result["transcript"],
            "detected_language": gemini_result.get("detected_language", "en"),
            "data": gemini_result
        })
        
    return jsonify({
        "status": "partial",
        "message": "Audio received. When testing without Gemini API key, use browser speech recognition or text fallback.",
        "transcript": "",
        "detected_language": language_hint
    })

@app.route("/process-voice", methods=["POST"])
def process_voice():
    """Full pipeline: accepts audio or transcript and returns civic issue classification."""
    audio_bytes = None
    mime_type = "audio/webm"
    language_hint = "auto"
    transcript_provided = None

    if "file" in request.files:
        audio_file = request.files["file"]
        audio_bytes = audio_file.read()
        mime_type = audio_file.mimetype or "audio/webm"
        language_hint = request.form.get("language", "auto")
        transcript_provided = request.form.get("transcript", "").strip()
    elif request.is_json:
        data = request.get_json()
        b64 = data.get("audio_base64", "")
        if b64:
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            audio_bytes = base64.b64decode(b64)
        mime_type = data.get("mime_type", "audio/webm")
        language_hint = data.get("language", "auto")
        transcript_provided = data.get("transcript", "").strip()

    # 1. If Gemini is available and we have audio, use multimodal processing
    if audio_bytes and not transcript_provided:
        gemini_result = transcribe_and_analyze_audio_gemini(audio_bytes, mime_type, language_hint)
        if gemini_result:
            return jsonify({
                "status": "success",
                "data": gemini_result
            })

    # 2. If client supplied a transcript (from Web Speech API or manual input)
    if transcript_provided:
        result = process_civic_text(transcript_provided, language_hint)
        return jsonify({
            "status": "success",
            "data": result
        })

    # 3. Audio received but Gemini not configured
    return jsonify({
        "status": "notice",
        "message": "Audio received successfully. To transcribe directly on server, configure GEMINI_API_KEY. Web Speech API client transcription is active.",
        "data": {
            "category": "other",
            "category_name": "General Civic Complaint",
            "confidence": 0.5,
            "transcript": ""
        }
    })

@app.route("/tts", methods=["POST"])
def text_to_speech():
    """Generate audio speech for text."""
    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    lang = data.get("language", "en").lower()

    if not text:
        return jsonify({"status": "error", "message": "Text is required"}), 400

    if not EDGE_TTS_AVAILABLE:
        return jsonify({
            "status": "unsupported",
            "message": "edge-tts package is not installed on server. Use client-side Web SpeechSynthesis API.",
            "text": text,
            "language": lang
        })

    try:
        voice = TTS_VOICES.get(lang[:2], TTS_VOICES["default"])
        communicate = edge_tts.Communicate(text, voice)
        
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        async def _get_audio():
            audio_data = b""
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio_data += chunk["data"]
            return audio_data
            
        audio_content = loop.run_until_complete(_get_audio())
        loop.close()
        
        return send_file(
            io.BytesIO(audio_content),
            mimetype="audio/mpeg",
            as_attachment=False,
            download_name="speech.mp3"
        )
    except Exception as e:
        logger.error(f"TTS generation error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
