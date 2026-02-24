import json
import os
from backend.analytics.phase_switches import calculate_phase_switches

DATA_FILE = "backend/data/surgeries.json"

# -------------------------
# Load existing surgeries
# -------------------------
def _load_data():
    if not os.path.exists(DATA_FILE):
        return []

    with open(DATA_FILE, "r") as f:
        try:
            return json.load(f)
        except:
            return []


# -------------------------
# Save surgeries
# -------------------------
def _save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)


# in-memory cache
SURGERY_DB = _load_data()


# -------------------------
# Toggle include in average
# -------------------------
def toggle_include_in_average(video_name, include):
    for surgery in SURGERY_DB:
        if surgery["video_name"] == video_name:
            surgery["include_in_average"] = include
            _save_data(SURGERY_DB)
            return True
    return False


# -------------------------
# Add surgery safely
# -------------------------
def add_surgery(video_name, predictions, phases,
                total_frames, efficiency_score, surgeon):

    # ❌ Prevent duplicates
    for surgery in SURGERY_DB:
        if surgery["video_name"] == video_name:
            print(f"⚠ Surgery '{video_name}' already exists. Skipping.")
            return

    # Calculate phase switches
    total_switches, phase_repetitions = calculate_phase_switches(predictions)

    record = {
        "video_name": video_name,
        "surgeon": surgeon,
        "predictions": predictions,
        "phases": phases,
        "total_frames": total_frames,
        "efficiency_score": efficiency_score,
        "phase_switches": total_switches,
        "phase_repetitions": phase_repetitions,
        "include_in_average": False,  # Default: not included
    }

    SURGERY_DB.append(record)
    _save_data(SURGERY_DB)

    print(f"✅ Surgery '{video_name}' saved.")