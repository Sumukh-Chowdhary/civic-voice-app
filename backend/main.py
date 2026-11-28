import os
import requests
from flask import Flask, jsonify, request, Response
from flask_cors import CORS
from db import init_db, save_complaint, get_complaints

app = Flask(__name__)
CORS(app)

VOICE_SERVICE_URL = os.getenv("VOICE_SERVICE_URL", "http://localhost:5001")

# Initialize database
init_db()

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "backend",
        "voice_service_target": VOICE_SERVICE_URL
    })

@app.route("/api/complaints", methods=["GET"])
def list_complaints():
    complaints = get_complaints()
    return jsonify({"status": "success", "data": complaints})

@app.route("/api/complaints", methods=["POST"])
def create_complaint():
    data = request.get_json(silent=True) or {}
    if not data.get("transcript") and not data.get("summary"):
        return jsonify({"status": "error", "message": "Transcript or summary is required"}), 400
    
    saved = save_complaint(data)
    return jsonify({"status": "success", "complaint": saved}), 201

# Proxy endpoints to voice-service
@app.route("/api/voice/identify", methods=["POST"])
def voice_identify():
    try:
        resp = requests.post(f"{VOICE_SERVICE_URL}/identify-issue", json=request.get_json(), timeout=10)
        return jsonify(resp.json()), resp.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": f"Could not connect to voice service: {str(e)}"}), 502

@app.route("/api/voice/process", methods=["POST"])
def voice_process():
    try:
        if request.is_json:
            resp = requests.post(f"{VOICE_SERVICE_URL}/process-voice", json=request.get_json(), timeout=15)
            return jsonify(resp.json()), resp.status_code
        else:
            files = {k: (v.filename, v.stream, v.mimetype) for k, v in request.files.items()}
            resp = requests.post(f"{VOICE_SERVICE_URL}/process-voice", data=request.form, files=files, timeout=20)
            return jsonify(resp.json()), resp.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": f"Could not connect to voice service: {str(e)}"}), 502

@app.route("/api/voice/tts", methods=["POST"])
def voice_tts():
    try:
        resp = requests.post(f"{VOICE_SERVICE_URL}/tts", json=request.get_json(), timeout=15)
        if resp.headers.get("content-type") == "audio/mpeg":
            return Response(resp.content, mimetype="audio/mpeg")
        return jsonify(resp.json()), resp.status_code
    except Exception as e:
        return jsonify({"status": "error", "message": f"TTS service unavailable: {str(e)}"}), 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
