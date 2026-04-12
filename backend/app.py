import os
import numpy as np
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List

from backend.config import load_config
from backend.model_loader import load_predictor
from backend.schemas import PredictionResponse

# analytics + LLM
from backend.analytics.phase_analysis import longest_phase
from backend.analytics.risk_detection import detect_risks
from backend.analytics.efficiency import compute_efficiency
from backend.analytics.surgery_store import add_surgery, SURGERY_DB
from backend.analytics.current_prediction import set_current_prediction
from backend.analytics.dashboard_engine import (
    compute_average_phase_durations,
    compute_relative_efficiency,
)
from backend.llm.llm_runner import ask_llm
from backend.router.dashboard_router import router as dashboard_router
from backend.router.report_router import router as report_router
from backend.router.surgery_router import router as surgery_router
from backend.router.admin_router import router as admin_router

# App init
app = FastAPI(title="SICS Phase Recognition API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard_router)
app.include_router(report_router)
app.include_router(surgery_router)
app.include_router(admin_router)

cfg = load_config()
predictor, device = load_predictor(cfg)
inference_cfg = cfg.get("inference", {})

FEATURES_DIR = cfg["dataset"]["paths"]["features"]

# Request schema
class AnalyzeRequest(BaseModel):
    predictions: List[str]
    question: str


# Predict endpoint
@app.post("/predict", response_model=PredictionResponse)
async def predict(file: UploadFile = File(...), doctor: str = Form(...)):
    print("\n" + "="*70)
    print("PREDICTION PIPELINE STARTED")
    print("="*70)

    if not file.filename.endswith((".mp4", ".avi", ".mov")):
        raise HTTPException(
            status_code=400,
            detail="Only video files supported"
        )

    video_name = os.path.splitext(file.filename)[0]
    feature_path = os.path.join(FEATURES_DIR, f"{video_name}.npy")
    print(f"\nVideo: {video_name}")
    print(f"Surgeon: {doctor}")

    if not os.path.exists(feature_path):
        raise HTTPException(
            status_code=404,
            detail=f"No matching feature file for: {video_name}"
        )

    features = np.load(feature_path)
    print(f"Loaded features: {features.shape[1]} frames\n")

    print("[1/5] Generating predictions from model...")
    preds = predictor.predict_from_features(
        features,
        inference_cfg=inference_cfg
    )
    print(f"      Generated {len(preds)} frame predictions\n")

    print("[2/5] Aggregating phase statistics...")
    phase_counts = {}
    for p in preds:
        phase_counts[p] = phase_counts.get(p, 0) + 1

    phases = [
        {"name": name, "frames": frames}
        for name, frames in phase_counts.items()
    ]

    total_frames = len(preds)

    for p in phases:
        p["percent"] = round((p["frames"] / total_frames) * 100, 1)
    
    print(f"      Found {len(phases)} phases in {total_frames} frames\n")

    print("[3/5] Computing workflow efficiency (efficiency.py)...")
    efficiency_score = compute_efficiency(phases, preds)
    print(f"      Workflow efficiency: {efficiency_score}%\n")

    print("[4/5] Computing relative efficiency (dashboard_engine.py)...")
    relative_efficiency = None

    if SURGERY_DB:
        print(f"      Comparing against {len(SURGERY_DB)} surgeries in database")
        averages = compute_average_phase_durations(SURGERY_DB)

        current_counts = {p["name"]: p["frames"] for p in phases}
        relative_efficiency = compute_relative_efficiency(
            current_counts,
            averages
        )
        print(f"      Relative efficiency: {relative_efficiency}%\n")
    else:
        print("      No database available for comparison\n")

    print("[5/5] Storing prediction (current_prediction.py)...")
    set_current_prediction(
        video_name=video_name,
        predictions=preds,
        phases=phases,
        total_frames=total_frames,
        efficiency_score=efficiency_score,
        surgeon=doctor
    )
    print("      Stored temporarily (not saved to database yet)")

    print("\n" + "="*70)
    print("PIPELINE COMPLETE")
    print("="*70 + "\n")

    return PredictionResponse(
        video_name=video_name,
        num_frames=len(preds),
        predictions=preds,
        efficiency=efficiency_score,
        relative_efficiency=relative_efficiency
    )


# ANALYZE endpoint
@app.post("/analyze")
async def analyze(req: AnalyzeRequest):

    if not req.predictions:
        answer = ask_llm(req.question, None)
        return {"answer": answer}

    phase_counts = {}
    for p in req.predictions:
        phase_counts[p] = phase_counts.get(p, 0) + 1

    phases = [
        {"name": name, "frames": frames}
        for name, frames in phase_counts.items()
    ]

    total_frames = sum(p["frames"] for p in phases)

    for p in phases:
        p["percent"] = round((p["frames"] / total_frames) * 100, 1)

    risks = detect_risks(phases)
    efficiency_score = compute_efficiency(phases, req.predictions)

    surgery_context = {
        "total_frames": total_frames,
        "efficiency": efficiency_score,
        "phases": phases,
        "risks": risks
    }
    
    answer = ask_llm(req.question, surgery_context)
    
    return {
        "answer": answer,
        "risks": risks,
        "efficiency": efficiency_score
    }