import os
import requests
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

VOICE_SERVICE_URL = os.getenv("VOICE_SERVICE_URL", "http://voice-service:5001")

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "backend"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)