import json
import os
import uuid
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from collections import defaultdict
from statistics import mean
from typing import Optional

from backend.analytics.surgery_store import SURGERY_DB, _save_data
from backend.analytics.dashboard_engine import compute_average_phase_durations
from backend.analytics.competency import assess_surgeon_history

router = APIRouter(prefix="/admin")

PROFILES_FILE = "backend/data/surgeon_profiles.json"


# ─── Profile store helpers ─────────────────────────────────────────────────────

def _load_profiles():
    if not os.path.exists(PROFILES_FILE):
        return []
    with open(PROFILES_FILE, "r") as f:
        try:
            return json.load(f)
        except Exception:
            return []

def _save_profiles(profiles):
    with open(PROFILES_FILE, "w") as f:
        json.dump(profiles, f, indent=2)

SURGEON_PROFILES = _load_profiles()


# ─── Trainer Dashboard ────────────────────────────────────────────────────────

@router.get("/trainer-dashboard")
def trainer_dashboard():
    if not SURGERY_DB:
        return []

    average_counts = compute_average_phase_durations(SURGERY_DB, silent=True)
    surgeon_names = list({s.get("surgeon", "Unknown") for s in SURGERY_DB})

    results = []
    for name in surgeon_names:
        summary = assess_surgeon_history(name, SURGERY_DB, average_counts)
        if summary:
            results.append(summary)

    results.sort(key=lambda x: x["avg_skill_score"], reverse=True)
    return results


# ─── Surgeon Profiles ──────────────────────────────────────────────────────────

@router.get("/surgeon-profiles")
def get_surgeon_profiles():
    """Returns profiles enriched with live surgery stats."""
    surgeon_map = defaultdict(list)
    for s in SURGERY_DB:
        surgeon_map[s.get("surgeon", "Unknown")].append(s)

    result = []
    for profile in SURGEON_PROFILES:
        surgeries = surgeon_map.get(profile["name"], [])
        scores = [s["efficiency_score"] for s in surgeries if "efficiency_score" in s]
        result.append({
            **profile,
            "surgery_count": len(surgeries),
            "avg_efficiency": round(mean(scores), 1) if scores else None,
        })
    return result


class SurgeonProfileRequest(BaseModel):
    name: str
    title: Optional[str] = ""
    specialization: Optional[str] = ""
    bio: Optional[str] = ""
    avatar_color: Optional[str] = "#60a5fa"


@router.post("/surgeon-profiles")
def create_surgeon_profile(req: SurgeonProfileRequest):
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Name cannot be empty")
    if any(p["name"] == name for p in SURGEON_PROFILES):
        raise HTTPException(status_code=409, detail="A profile with this name already exists")

    profile = {
        "id": str(uuid.uuid4()),
        "name": name,
        "title": req.title.strip(),
        "specialization": req.specialization.strip(),
        "bio": req.bio.strip(),
        "avatar_color": req.avatar_color,
    }
    SURGEON_PROFILES.append(profile)
    _save_profiles(SURGEON_PROFILES)
    return profile


@router.patch("/surgeon-profiles/{profile_id}")
def update_surgeon_profile(profile_id: str, req: SurgeonProfileRequest):
    profile = next((p for p in SURGEON_PROFILES if p["id"] == profile_id), None)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    old_name = profile["name"]
    new_name = req.name.strip()

    profile.update({
        "name": new_name,
        "title": req.title.strip(),
        "specialization": req.specialization.strip(),
        "bio": req.bio.strip(),
        "avatar_color": req.avatar_color,
    })
    _save_profiles(SURGEON_PROFILES)

    # Cascade name change to surgeries
    if old_name != new_name:
        for s in SURGERY_DB:
            if s.get("surgeon") == old_name:
                s["surgeon"] = new_name
        _save_data(SURGERY_DB)

    return profile


@router.delete("/surgeon-profiles/{profile_id}")
def delete_surgeon_profile(profile_id: str):
    profile = next((p for p in SURGEON_PROFILES if p["id"] == profile_id), None)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    SURGEON_PROFILES.remove(profile)
    _save_profiles(SURGEON_PROFILES)
    return {"success": True, "name": profile["name"]}


# ─── Surgery Data Management ───────────────────────────────────────────────────

@router.get("/surgeries")
def get_all_surgeries():
    return [
        {
            "video_name": s.get("video_name"),
            "surgeon": s.get("surgeon", "Unknown"),
            "efficiency_score": s.get("efficiency_score"),
            "phase_switches": s.get("phase_switches"),
            "total_frames": s.get("total_frames"),
            "include_in_average": s.get("include_in_average", False),
            "valid": s.get("valid", True),
        }
        for s in SURGERY_DB
    ]


@router.delete("/surgeries/{video_name}")
def delete_surgery(video_name: str):
    match = next((s for s in SURGERY_DB if s["video_name"] == video_name), None)
    if not match:
        raise HTTPException(status_code=404, detail="Surgery not found")
    SURGERY_DB.remove(match)
    _save_data(SURGERY_DB)
    return {"success": True}


class PatchSurgeryRequest(BaseModel):
    surgeon: Optional[str] = None
    valid: Optional[bool] = None

@router.patch("/surgeries/{video_name}")
def patch_surgery(video_name: str, req: PatchSurgeryRequest):
    match = next((s for s in SURGERY_DB if s["video_name"] == video_name), None)
    if not match:
        raise HTTPException(status_code=404, detail="Surgery not found")
    if req.surgeon is not None:
        match["surgeon"] = req.surgeon.strip()
    if req.valid is not None:
        match["valid"] = req.valid
    _save_data(SURGERY_DB)
    return {"success": True}
