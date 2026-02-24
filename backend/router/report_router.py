from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from collections import defaultdict
from statistics import mean

from backend.analytics.surgery_store import SURGERY_DB
from backend.analytics.dashboard_engine import (
    compute_average_phase_durations,
    compute_relative_efficiency,
    compute_surgeon_relative_performance
)
from backend.analytics.risk_detection import detect_risks
from backend.analytics.report_generator import generate_pdf_report

router = APIRouter()

@router.get("/report/generate/{video_name}")
def generate_report(video_name: str):
    """Generate comprehensive surgical report PDF"""
    
    # Find surgery
    surgery = next((s for s in SURGERY_DB if s['video_name'] == video_name), None)
    if not surgery:
        raise HTTPException(status_code=404, detail="Surgery not found")
    
    # Compute analytics
    risks = detect_risks(surgery['phases'])
    
    # Historical averages (exclude background)
    averages = {}
    if len(SURGERY_DB) > 1:
        averages = compute_average_phase_durations(SURGERY_DB)
    
    # Relative efficiency
    relative_eff = None
    if averages:
        current_counts = {p['name']: p['frames'] for p in surgery['phases']}
        relative_eff = compute_relative_efficiency(current_counts, averages)
    
    # Surgeon performance
    surgeon_avg = None
    hospital_avg = None
    if len(SURGERY_DB) > 1:
        surgeon_perf = compute_surgeon_relative_performance(SURGERY_DB)
        surgeon_avg = surgeon_perf.get(surgery['surgeon'])
        
        # Hospital average (all surgeons)
        all_scores = [s for scores in surgeon_perf.values() for s in [scores]]
        if all_scores:
            hospital_avg = mean(all_scores)
    
    # Efficiency trend (all surgeries)
    efficiency_trend = [s['efficiency_score'] for s in SURGERY_DB]
    
    # Generate PDF
    pdf_buffer = generate_pdf_report(
        surgery=surgery,
        risks=risks,
        averages=averages,
        relative_eff=relative_eff,
        surgeon_avg=surgeon_avg,
        hospital_avg=hospital_avg,
        efficiency_trend=efficiency_trend
    )
    
    return StreamingResponse(
        pdf_buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={video_name}_surgical_report.pdf"}
    )
