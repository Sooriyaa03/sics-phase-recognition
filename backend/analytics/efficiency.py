def compute_efficiency(phases, predictions=None):
    """
    Computes surgery workflow efficiency score (0–100)

    Factors considered:
    • excessive idle/background time
    • dominant phase duration
    • prolonged critical phases
    • workflow instability (frequent switching)

    Designed for clinical workflow evaluation,
    not medical judgement.
    """

    score = 100
    total_frames = sum(p["frames"] for p in phases)

    if total_frames == 0:
        return 0

    # -----------------------------
    # Background (idle time)
    # -----------------------------
    for p in phases:
        if p["name"].lower() == "background":
            percent = (p["frames"] / total_frames) * 100

            if percent > 30:
                score -= 20
            elif percent > 20:
                score -= 10
            elif percent > 10:
                score -= 5

    # -----------------------------
    # Dominant phase penalty
    # -----------------------------
    for p in phases:
        percent = (p["frames"] / total_frames) * 100
        if percent > 35:
            score -= 10
            break

    # -----------------------------
    # Critical phase prolongation
    # -----------------------------
    for p in phases:
        name = p["name"].lower()
        percent = (p["frames"] / total_frames) * 100

        if name == "stromal_hydration" and percent > 25:
            score -= 10

        if name == "hydroprocedure" and percent > 35:
            score -= 8

        if name == "scleral_groove" and percent > 35:
            score -= 8

    # -----------------------------
    # Workflow instability
    # -----------------------------
    if predictions:
        segments = 1
        for i in range(1, len(predictions)):
            if predictions[i] != predictions[i - 1]:
                segments += 1

        if segments > 40:
            score -= 10
        elif segments > 20:
            score -= 5

    # clamp score
    return max(40, min(100, score))