# backend/schemas.py
from pydantic import BaseModel
from typing import List

class PredictionResponse(BaseModel):
    video_name: str
    num_frames: int
    predictions: List[str]
