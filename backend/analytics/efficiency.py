def compute_efficiency(phases, predictions):
    """
    Computes surgery workflow efficiency score (0–100).
    """

    score = 100

    total_frames = sum(p["frames"] for p in phases)

    # --------------------------------
    # Background penalty
    # --------------------------------
    bg = next((p for p in phases if p["name"].lower() == "background"), None)

    if bg:
        percent = (bg["frames"] / total_frames) * 100

        if percent > 30:
            score -= 20
        elif percent > 20:
            score -= 10
        elif percent > 10:
            score -= 5

    # --------------------------------
    # Dominant phase penalty
    # --------------------------------
    for p in phases:
        percent = (p["frames"] / total_frames) * 100
        if percent > 30:
            score -= 10
            break

    # --------------------------------
    # Prolonged phase penalties
    # --------------------------------
    for p in phases:
        percent = (p["frames"] / total_frames) * 100
        if percent > 25:
            score -= 5

    # --------------------------------
    # Workflow switching penalty
    # --------------------------------
    segments = 1
    for i in range(1, len(predictions)):
        if predictions[i] != predictions[i - 1]:
            segments += 1

    if segments > 40:
        score -= 10
    elif segments > 20:
        score -= 5

    return max(score, 0)
