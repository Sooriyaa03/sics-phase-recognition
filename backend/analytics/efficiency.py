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

    # Background (idle time)
    for p in phases:
        if p["name"].lower() == "background":
            percent = (p["frames"] / total_frames) * 100
            penalty = 0
            if percent > 30:
                penalty = 20
            elif percent > 20:
                penalty = 10
            elif percent > 10:
                penalty = 5
            
            if penalty > 0:
                score -= penalty
                print(f"      Background time {percent:.1f}% (penalty {penalty}%)")

    # Dominant phase penalty
    for p in phases:
        percent = (p["frames"] / total_frames) * 100
        if percent > 35:
            score -= 10
            print(f"      Phase '{p['name']}' dominates at {percent:.1f}% (penalty 10%)")
            break

    # Critical phase prolongation
    for p in phases:
        name = p["name"].lower()
        percent = (p["frames"] / total_frames) * 100

        if name == "stromal_hydration" and percent > 25:
            score -= 10
            print(f"      Prolonged stromal_hydration {percent:.1f}% (penalty 10%)")

        if name == "hydroprocedure" and percent > 35:
            score -= 8
            print(f"      Prolonged hydroprocedure {percent:.1f}% (penalty 8%)")

        if name == "scleral_groove" and percent > 35:
            score -= 8
            print(f"      Prolonged scleral_groove {percent:.1f}% (penalty 8%)")

    # Workflow instability
    if predictions:
        segments = 1
        for i in range(1, len(predictions)):
            if predictions[i] != predictions[i - 1]:
                segments += 1
        
        if segments > 40:
            score -= 10
            print(f"      High phase switching {segments} times (penalty 10%)")
        elif segments > 20:
            score -= 5
            print(f"      Moderate phase switching {segments} times (penalty 5%)")

    # clamp score
    final_score = max(40, min(100, score))
    return final_score