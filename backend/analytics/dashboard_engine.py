from collections import defaultdict
from statistics import mean

# ----------------------------------------
# Helper: build phase stats
# ----------------------------------------

def _phase_counts(predictions):
    counts = defaultdict(int)

    for p in predictions:
        if p.lower() == "background":
            continue  # 🚫 ignore idle frames
        counts[p] += 1

    return counts


# ----------------------------------------
# 1️⃣ Average Phase Durations
# ----------------------------------------

def compute_average_phase_durations(surgeries):
    phase_totals = defaultdict(list)

    for surgery in surgeries:
        # Only include surgeries marked for averaging
        if not surgery.get("include_in_average", False):
            continue
            
        counts = _phase_counts(surgery["predictions"])
        for phase, frames in counts.items():
            
            if phase.lower() == "background":
                continue
            
            phase_totals[phase].append(frames)

    return {
        phase: round(mean(frames), 1)
        for phase, frames in phase_totals.items()
    }


# ----------------------------------------
# RELATIVE EFFICIENCY
# ----------------------------------------

def compute_relative_efficiency(current_counts, average_counts):
    total_score = 0
    phases_used = 0

    for phase, avg in average_counts.items():
        
        if phase.lower() == "background":
            continue
        
        current = current_counts.get(phase)

        if not current or avg == 0:
            continue

        ratio = avg / current
        score = ratio * 100

        deviation = abs(current - avg) / avg

        if deviation > 0.40:
            score -= 15
        elif deviation > 0.25:
            score -= 8
        elif deviation > 0.15:
            score -= 4

        total_score += score
        phases_used += 1

    if phases_used == 0:
        return 0

    return round(total_score / phases_used, 1)


# ----------------------------------------
# RELATIVE EFFICIENCY TREND
# ----------------------------------------

def compute_relative_efficiency_trend(surgeries, current_prediction=None):
    trend = []

    for i in range(len(surgeries)):
        if i == 0:
            trend.append(100)  # baseline case
            continue

        previous = surgeries[:i]
        averages = compute_average_phase_durations(previous)

        current_counts = _phase_counts(surgeries[i]["predictions"])

        score = compute_relative_efficiency(
            current_counts,
            averages
        )

        trend.append(score)
    
    # Add current prediction if provided and not in DB
    if current_prediction and surgeries:
        averages = compute_average_phase_durations(surgeries)
        current_counts = _phase_counts(current_prediction["predictions"])
        score = compute_relative_efficiency(current_counts, averages)
        trend.append(score)

    return trend


# ----------------------------------------
# SURGEON RELATIVE PERFORMANCE
# ----------------------------------------

def compute_surgeon_relative_performance(surgeries, current_prediction=None):
    surgeon_scores = defaultdict(list)

    for i in range(len(surgeries)):
        current = surgeries[i]
        
        if i == 0:
            # First surgery gets baseline score of 100
            surgeon = current.get("surgeon", "Unknown")
            surgeon_scores[surgeon].append(100)
            continue

        previous = surgeries[:i]
        averages = compute_average_phase_durations(previous)
        current_counts = _phase_counts(current["predictions"])

        score = compute_relative_efficiency(
            current_counts,
            averages
        )

        surgeon = current.get("surgeon", "Unknown")
        surgeon_scores[surgeon].append(score)
    
    # Add current prediction if provided and not in DB
    if current_prediction and surgeries:
        averages = compute_average_phase_durations(surgeries)
        current_counts = _phase_counts(current_prediction["predictions"])
        score = compute_relative_efficiency(current_counts, averages)
        surgeon = current_prediction.get("surgeon", "Unknown")
        surgeon_scores[surgeon].append(score)

    return {
        surgeon: round(mean(scores), 1)
        for surgeon, scores in surgeon_scores.items()
        if scores
    }


# ----------------------------------------
# PHASE SWITCH ANALYSIS
# ----------------------------------------

def compute_average_phase_switches(surgeries):
    """Calculate average phase switches from surgeries included in average"""
    included = [s for s in surgeries if s.get("include_in_average", False)]
    
    if not included:
        return None, None
    
    total_switches = [s.get("phase_switches", 0) for s in included]
    
    # Average phase repetitions per phase
    all_repetitions = defaultdict(list)
    for surgery in included:
        reps = surgery.get("phase_repetitions", {})
        for phase, count in reps.items():
            all_repetitions[phase].append(count)
    
    avg_repetitions = {
        phase: round(mean(counts), 1)
        for phase, counts in all_repetitions.items()
    }
    
    return round(mean(total_switches), 1) if total_switches else None, avg_repetitions