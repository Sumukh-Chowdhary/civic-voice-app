import os
from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "voice-service",
        "gemini_key_set": bool(os.getenv("GEMINI_API_KEY", "").strip())
    })

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)