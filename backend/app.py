# backend/app.py
import os
import numpy as np
from fastapi import FastAPI, UploadFile, File, HTTPException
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
from backend.router.question_router import classify_question
from backend.llm.llm_runner import explain

# -------------------------
# App init
# -------------------------
app = FastAPI(title="SICS Phase Recognition API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

cfg = load_config()
predictor, device = load_predictor(cfg)
inference_cfg = cfg.get("inference", {})

FEATURES_DIR = cfg["dataset"]["paths"]["features"]


# -------------------------
# Request schema
# -------------------------
class AnalyzeRequest(BaseModel):
    predictions: List[str]
    question: str


# -------------------------
# Predict endpoint
# -------------------------
@app.post("/predict", response_model=PredictionResponse)
async def predict(file: UploadFile = File(...)):

    if not file.filename.endswith((".mp4", ".avi", ".mov")):
        raise HTTPException(
            status_code=400,
            detail="Only video files supported"
        )

    video_name = os.path.splitext(file.filename)[0]
    feature_path = os.path.join(FEATURES_DIR, f"{video_name}.npy")

    if not os.path.exists(feature_path):
        raise HTTPException(
            status_code=404,
            detail=f"No matching feature file for: {video_name}"
        )

    features = np.load(feature_path)

    preds = predictor.predict_from_features(
        features,
        inference_cfg=inference_cfg
    )

    return PredictionResponse(
        video_name=video_name,
        num_frames=len(preds),
        predictions=preds
    )


# -------------------------
# ANALYZE endpoint
# -------------------------
@app.post("/analyze")
async def analyze(req: AnalyzeRequest):

    # -------------------------
    # Build phase statistics
    # -------------------------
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

    # -------------------------
    # Analytics
    # -------------------------
    risks = detect_risks(phases)
    efficiency_score = compute_efficiency(phases, req.predictions)

    qtype = classify_question(req.question.lower())

    # =========================
    # ANALYTIC
    # =========================
    if qtype == "analytic":

        if "longest" in req.question.lower():
            lp = longest_phase(phases)

            return {
                "type": "analytic",
                "answer": (
                    f"The longest phase was **{lp['name']}**, "
                    f"lasting {lp['frames']} frames "
                    f"({lp['percent']}% of total surgery time)."
                ),
                "risks": risks,
                "efficiency": efficiency_score
            }

        if "exceeded" in req.question.lower() or "average" in req.question.lower():
            avg_frames = total_frames / len(phases)

            exceeded = [p for p in phases if p["frames"] > avg_frames]

            return {
                "type": "analytic",
                "answer": "Phases exceeding average duration:",
                "phases": exceeded,
                "risks": risks,
                "efficiency": efficiency_score
            }

        return {
            "type": "analytic",
            "answer": "Analytic question processed.",
            "risks": risks,
            "efficiency": efficiency_score
        }

    # =========================
    # INTERPRETIVE
    # =========================
    if qtype == "interpretive":
        explanation = explain(req.question).rstrip(".") + "."

        return {
            "type": "interpretive",
            "answer": explanation,
            "risks": risks,
            "efficiency": efficiency_score
        }

    # =========================
    # MIXED
    # =========================
    if qtype == "mixed":
        lp = longest_phase(phases)

        prompt = (
            f"Phase: {lp['name']}\n"
            f"Duration: {lp['frames']} frames "
            f"({lp['percent']}%)\n\n"
            f"Explain briefly why this phase may take longer."
        )

        explanation = explain(prompt).rstrip(".") + "."

        return {
            "type": "mixed",
            "analytics": lp,
            "explanation": explanation,
            "risks": risks,
            "efficiency": efficiency_score
        }

    return {
        "type": "unknown",
        "answer": "Unable to classify question.",
        "risks": risks,
        "efficiency": efficiency_score
    }
