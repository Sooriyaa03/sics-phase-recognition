from collections import defaultdict
from statistics import mean

# Helper: build phase stats

def _phase_counts(phases_array):
    """Extract phase counts from phases array"""
    counts = {}
    for phase_obj in phases_array:
        phase_name = phase_obj["name"]
        if phase_name.lower() != "background":
            counts[phase_name] = phase_obj["frames"]
    return counts


# 1️⃣ Average Phase Durations

def compute_average_phase_durations(surgeries, silent=False):
    phase_totals = defaultdict(list)

    included_count = 0
    for surgery in surgeries:
        if not surgery.get("include_in_average", False):
            continue
        
        included_count += 1
        counts = _phase_counts(surgery["phases"])
        for phase, frames in counts.items():
            phase_totals[phase].append(frames)
    
    if not silent:
        print(f"      Using {included_count} surgeries for baseline")

    averages = {
        phase: round(mean(frames), 1)
        for phase, frames in phase_totals.items()
    }
    
    return averages


# RELATIVE EFFICIENCY

def compute_relative_efficiency(current_counts, average_counts, silent=False):
    total_score = 0
    phases_used = 0
    penalties_applied = 0

    for phase, avg in average_counts.items():
        
        if phase.lower() == "background":
            continue
        
        current = current_counts.get(phase)

        if not current or avg == 0:
            continue

        ratio = avg / current
        score = ratio * 100

        deviation = abs(current - avg) / avg
        penalty = 0

        if deviation > 0.40:
            penalty = 15
        elif deviation > 0.25:
            penalty = 8
        elif deviation > 0.15:
            penalty = 4
        
        if penalty > 0:
            score -= penalty
            penalties_applied += 1
            if not silent:
                print(f"      {phase}: {current} vs {avg:.0f} avg (deviation {deviation:.0%}, penalty {penalty}%)")

        total_score += score
        phases_used += 1

    if phases_used == 0:
        return 0

    final_score = round(total_score / phases_used, 1)
    if not silent and penalties_applied > 0:
        print(f"      Applied {penalties_applied} penalties across {phases_used} phases")
    return final_score


# RELATIVE EFFICIENCY TREND
def compute_relative_efficiency_trend(surgeries, current_prediction=None):
    trend = []

    for i in range(len(surgeries)):
        if i == 0:
            trend.append(100)  # baseline case
            continue

        previous = surgeries[:i]
        averages = compute_average_phase_durations(previous, silent=True)

        current_counts = _phase_counts(surgeries[i]["phases"])

        score = compute_relative_efficiency(
            current_counts,
            averages,
            silent=True
        )

        trend.append(score)
    
    # Add current prediction if provided and not in DB
    if current_prediction and surgeries:
        averages = compute_average_phase_durations(surgeries, silent=True)
        current_counts = _phase_counts(current_prediction["phases"])
        score = compute_relative_efficiency(current_counts, averages, silent=True)
        trend.append(score)

    return trend


# SURGEON RELATIVE PERFORMANCE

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
        averages = compute_average_phase_durations(previous, silent=True)
        current_counts = _phase_counts(current["phases"])

        score = compute_relative_efficiency(
            current_counts,
            averages,
            silent=True
        )

        surgeon = current.get("surgeon", "Unknown")
        surgeon_scores[surgeon].append(score)
    
    # Add current prediction if provided and not in DB
    if current_prediction and surgeries:
        averages = compute_average_phase_durations(surgeries, silent=True)
        current_counts = _phase_counts(current_prediction["phases"])
        score = compute_relative_efficiency(current_counts, averages, silent=True)
        surgeon = current_prediction.get("surgeon", "Unknown")
        surgeon_scores[surgeon].append(score)

    return {
        surgeon: round(mean(scores), 1)
        for surgeon, scores in surgeon_scores.items()
        if scores
    }


# PHASE SWITCH ANALYSIS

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