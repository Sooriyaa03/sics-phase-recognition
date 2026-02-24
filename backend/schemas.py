from pydantic import BaseModel
from typing import List, Optional

class PredictionResponse(BaseModel):
    video_name: str
    num_frames: int
    predictions: List[str]
    efficiency: float
    relative_efficiency: Optional[float] = None