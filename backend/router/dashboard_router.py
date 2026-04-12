from fastapi import APIRouter
from collections import defaultdict

from backend.analytics.dashboard_engine import (
    compute_average_phase_durations,
    compute_relative_efficiency,
    compute_relative_efficiency_trend,
    compute_surgeon_relative_performance,
    compute_average_phase_switches,
)
from backend.analytics.surgery_store import SURGERY_DB
from backend.analytics.current_prediction import get_current_prediction
from backend.analytics.competency import assess_competency

router = APIRouter()


@router.get("/dashboard/summary")
def dashboard_summary():

    # Latest surgery (or current prediction if not yet added)
    current = get_current_prediction()
    
    if not current and not SURGERY_DB:
        return {"message": "No surgeries recorded"}
    
    latest = current if current else (SURGERY_DB[-1] if SURGERY_DB else None)

    if not latest:
        return {"message": "No surgeries recorded"}

    current_counts = defaultdict(int)
    for p in latest["predictions"]:
        current_counts[p] += 1

    # Historical averages (only from DB)
    average_counts = compute_average_phase_durations(SURGERY_DB) if SURGERY_DB else {}

    # Relative efficiency (current case)
    relative_efficiency = None
    if average_counts:
        relative_efficiency = compute_relative_efficiency(
            current_counts,
            average_counts
        )

    # Surgeon legend list
    surgeons = list({
        surgery.get("surgeon", "Unknown")
        for surgery in SURGERY_DB
    }) if SURGERY_DB else []
    
    # Phase switch analysis
    avg_switches, avg_repetitions = compute_average_phase_switches(SURGERY_DB) if SURGERY_DB else (None, None)
    
    # Calculate current switches from latest
    from backend.analytics.phase_switches import calculate_phase_switches
    current_switches, current_repetitions = calculate_phase_switches(latest.get("predictions", []))

    # Check if current surgery is already in DB
    is_in_db = any(s["video_name"] == latest.get("video_name") for s in SURGERY_DB) if SURGERY_DB else False

    return {
        # Scorecard
        "scorecard": assess_competency(latest, average_counts) if average_counts else None,

        # Phase comparisons
        "average_phase_durations": average_counts,
        "current_phase_durations": dict(current_counts),
        
        # Current surgery stats
        "current_efficiency": latest.get("efficiency_score", 0),
        "current_total_frames": latest.get("total_frames", 0),
        "current_video_name": latest.get("video_name"),
        "current_surgeon": latest.get("surgeon"),
        "current_predictions": latest.get("predictions", []),
        "current_phases": latest.get("phases", []),
        "current_included_in_average": is_in_db and latest.get("include_in_average", False),
        "average_total_frames": sum(average_counts.values()),

        # legend
        "surgeons": surgeons,

        # ⭐ performance metric
        "relative_efficiency": relative_efficiency,

        # ⭐ charts now use RELATIVE efficiency
        "relative_efficiency_trend":
            compute_relative_efficiency_trend(SURGERY_DB, current if not is_in_db else None) if SURGERY_DB or current else [],

        "surgeon_relative_performance":
            compute_surgeon_relative_performance(SURGERY_DB, current if not is_in_db else None) if SURGERY_DB or current else {},
        
        # Phase switch proficiency
        "current_phase_switches": current_switches,
        "average_phase_switches": avg_switches,
        "current_phase_repetitions": current_repetitions,
        "average_phase_repetitions": avg_repetitions,
    }