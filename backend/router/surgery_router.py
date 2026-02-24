from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.analytics.surgery_store import toggle_include_in_average

router = APIRouter()

class ToggleAverageRequest(BaseModel):
    video_name: str
    surgeon: str
    predictions: list
    phases: list
    total_frames: int
    efficiency_score: float

@router.post("/surgery/toggle-average")
def toggle_average(req: ToggleAverageRequest):
    # Check if surgery already exists
    from backend.analytics.surgery_store import SURGERY_DB, add_surgery
    
    existing = next((s for s in SURGERY_DB if s["video_name"] == req.video_name), None)
    
    if existing:
        # Already exists, just toggle
        from backend.analytics.surgery_store import toggle_include_in_average
        success = toggle_include_in_average(req.video_name, True)
        if not success:
            raise HTTPException(status_code=404, detail="Surgery not found")
    else:
        # Add new surgery with include_in_average=True
        add_surgery(
            video_name=req.video_name,
            predictions=req.predictions,
            phases=req.phases,
            total_frames=req.total_frames,
            efficiency_score=req.efficiency_score,
            surgeon=req.surgeon
        )
        # Set to included
        from backend.analytics.surgery_store import toggle_include_in_average
        toggle_include_in_average(req.video_name, True)
    
    return {"success": True, "video_name": req.video_name}
