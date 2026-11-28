import os
import sys
import pytest

# Ensure voice-service directory is in sys.path
VOICE_DIR = os.path.dirname(os.path.abspath(__file__))
if VOICE_DIR not in sys.path:
    sys.path.insert(0, VOICE_DIR)

import main as voice_main
from nlu import process_civic_text, extract_slots, detect_language

@pytest.fixture
def client():
    voice_main.app.config["TESTING"] = True
    with voice_main.app.test_client() as client:
        yield client

def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "voice-service"

def test_user_garbage_example():
    """
    Test the exact prompt example from the user:
    "There has been garbage near our house for four days and nobody has collected it"
    Must be identified as garbage_collection complaint.
    """
    text = "There has been garbage near our house for four days and nobody has collected it"
    result = process_civic_text(text)
    
    assert result["category"] == "garbage_collection"
    assert "Garbage" in result["category_name"]
    assert result["duration"] is not None
    assert "four days" in result["duration"].lower() or "4 days" in result["duration"].lower()
    assert result["location"] is not None
    assert "house" in result["location"].lower()

def test_identify_issue_api(client):
    response = client.post("/identify-issue", json={
        "text": "There has been garbage near our house for four days and nobody has collected it"
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "success"
    assert data["data"]["category"] == "garbage_collection"
    assert data["data"]["category_name"] == "Garbage Collection Complaint"

def test_streetlights_example():
    text = "Streetlights on our road are not working for 3 days and it is very dark"
    result = process_civic_text(text)
    assert result["category"] == "streetlights"
    assert "Streetlight" in result["category_name"]

def test_drainage_example():
    text = "Drainage water is overflowing in our street and smelling foul"
    result = process_civic_text(text)
    assert result["category"] == "drainage_sewage"

def test_damaged_roads_example():
    text = "Big potholes on main road causing accidents"
    result = process_civic_text(text)
    assert result["category"] == "damaged_roads"

def test_water_supply_example():
    text = "No drinking water supply from municipal tap for two days"
    result = process_civic_text(text)
    assert result["category"] == "water_supply"

def test_multilingual_telugu():
    text = "మా కాలనీలో చెత్త కుప్పలు పేరుకుపోయాయి నాలుగు రోజులుగా ఎవరూ తీయలేదు"
    result = process_civic_text(text)
    assert result["category"] == "garbage_collection"
    assert result["detected_language"] == "te"

def test_multilingual_hindi():
    text = "हमारे घर के पास कचरा चार दिन से पड़ा है और कोई उठाने नहीं आया"
    result = process_civic_text(text)
    assert result["category"] == "garbage_collection"
    assert result["detected_language"] == "hi"

def test_code_mixed_hinglish():
    text = "Hamare ghar ke pass kachra bohot jama ho gaya hai 3 days se"
    result = process_civic_text(text)
    assert result["category"] == "garbage_collection"
