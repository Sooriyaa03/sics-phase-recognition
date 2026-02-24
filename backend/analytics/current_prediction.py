# Temporary storage for current prediction (not yet added to average)
CURRENT_PREDICTION = None

def set_current_prediction(video_name, predictions, phases, total_frames, efficiency_score, surgeon):
    global CURRENT_PREDICTION
    CURRENT_PREDICTION = {
        "video_name": video_name,
        "surgeon": surgeon,
        "predictions": predictions,
        "phases": phases,
        "total_frames": total_frames,
        "efficiency_score": efficiency_score,
    }

def get_current_prediction():
    return CURRENT_PREDICTION

def clear_current_prediction():
    global CURRENT_PREDICTION
    CURRENT_PREDICTION = None
