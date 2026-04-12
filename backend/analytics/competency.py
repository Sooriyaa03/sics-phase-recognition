from statistics import mean, stdev


# Expected SICS phase order for order-correctness scoring
EXPECTED_PHASE_ORDER = [
    "cautery",
    "scleral_groove",
    "side_port",
    "main_incision_entry",
    "ovd_injection",
    "capsulorrhexis",
    "hydroprocedure",
    "ovd_iol_insertion",
    "cortical_wash",
    "ovd_wash",
    "stromal_hydration",
]


def _phase_label(name):
    return name.replace("_", " ").title()


def assess_competency(surgery, average_counts):
    """
    Returns a full competency scorecard for a single surgery.

    Inputs:
        surgery       — surgery record (phases, efficiency_score, phase_switches, phase_repetitions)
        average_counts — dict of {phase: avg_frames} from DB baseline

    Returns dict with:
        skill_level, skill_score, phase_scores, weak_phases,
        workflow_smoothness, risk_indicators, scorecard_summary
    """
    phases = surgery.get("phases", [])
    efficiency = surgery.get("efficiency_score", 0)
    phase_switches = surgery.get("phase_switches", 0)
    phase_repetitions = surgery.get("phase_repetitions", {})
    total_frames = surgery.get("total_frames", 1)

    # ── 1. Phase-wise deviation scores ────────────────────────────────────────
    phase_scores = {}
    weak_phases = []
    deviations = []

    for phase_obj in phases:
        name = phase_obj["name"]
        if name.lower() == "background":
            continue
        frames = phase_obj["frames"]
        avg = average_counts.get(name)

        if avg and avg > 0:
            deviation = (frames - avg) / avg  # positive = slower, negative = faster
            deviations.append(abs(deviation))

            # Score per phase: 100 at avg, penalised for deviation
            raw_score = max(0, 100 - abs(deviation) * 100)
            phase_scores[name] = {
                "label": _phase_label(name),
                "frames": frames,
                "avg_frames": round(avg),
                "deviation_pct": round(deviation * 100, 1),
                "score": round(raw_score, 1),
                "status": (
                    "optimal" if abs(deviation) <= 0.15
                    else "slow" if deviation > 0.15
                    else "fast"
                ),
            }

            # Weak phase: consistently >30% over average
            if deviation > 0.30:
                weak_phases.append({
                    "phase": name,
                    "label": _phase_label(name),
                    "deviation_pct": round(deviation * 100, 1),
                    "reason": f"{_phase_label(name)} took {round(deviation*100)}% longer than average",
                })
        else:
            # No baseline — just report presence
            phase_scores[name] = {
                "label": _phase_label(name),
                "frames": frames,
                "avg_frames": None,
                "deviation_pct": None,
                "score": None,
                "status": "no_baseline",
            }

    # ── 2. Workflow smoothness (0–100) ────────────────────────────────────────
    # Based on phase switches relative to expected (12 transitions for 11 phases)
    expected_switches = len(EXPECTED_PHASE_ORDER) - 1  # 10
    if phase_switches <= expected_switches:
        smoothness = 100
    elif phase_switches <= expected_switches * 1.5:
        smoothness = 80
    elif phase_switches <= expected_switches * 2.5:
        smoothness = 60
    elif phase_switches <= expected_switches * 4:
        smoothness = 40
    else:
        smoothness = 20

    # ── 3. Phase order correctness ────────────────────────────────────────────
    present_phases = [p["name"] for p in phases if p["name"].lower() != "background"]
    expected_present = [p for p in EXPECTED_PHASE_ORDER if p in present_phases]
    order_score = 100
    if len(expected_present) > 1:
        mismatches = sum(
            1 for i, p in enumerate(expected_present)
            if present_phases.index(p) != i
            if p in present_phases
        )
        order_score = max(0, round(100 - (mismatches / len(expected_present)) * 100))

    # ── 4. Risk indicators ────────────────────────────────────────────────────
    risk_indicators = []

    # High background time
    bg = next((p for p in phases if p["name"].lower() == "background"), None)
    if bg:
        bg_pct = (bg["frames"] / total_frames) * 100
        if bg_pct > 20:
            risk_indicators.append({
                "type": "warning",
                "message": f"High idle time: {bg_pct:.0f}% background frames",
            })

    # Excessive phase repetitions
    for phase, reps in phase_repetitions.items():
        if reps >= 3:
            risk_indicators.append({
                "type": "critical",
                "message": f"{_phase_label(phase)} repeated {reps} times — possible difficulty",
            })
        elif reps == 2:
            risk_indicators.append({
                "type": "warning",
                "message": f"{_phase_label(phase)} revisited — minor workflow disruption",
            })

    # Very low efficiency
    if efficiency < 60:
        risk_indicators.append({
            "type": "critical",
            "message": f"Low workflow efficiency: {efficiency}%",
        })

    # ── 5. Composite skill score ──────────────────────────────────────────────
    scored_phases = [v["score"] for v in phase_scores.values() if v["score"] is not None]
    avg_phase_score = round(mean(scored_phases), 1) if scored_phases else 0

    skill_score = round(
        avg_phase_score * 0.40
        + efficiency * 0.30
        + smoothness * 0.20
        + order_score * 0.10,
        1
    )

    # ── 6. Skill level mapping ────────────────────────────────────────────────
    if skill_score >= 78:
        skill_level = "Advanced"
        skill_color = "#4ade80"
    elif skill_score >= 55:
        skill_level = "Intermediate"
        skill_color = "#fbbf24"
    else:
        skill_level = "Beginner"
        skill_color = "#f87171"

    return {
        "skill_level": skill_level,
        "skill_color": skill_color,
        "skill_score": skill_score,
        "efficiency_score": efficiency,
        "workflow_smoothness": smoothness,
        "order_score": order_score,
        "phase_scores": phase_scores,
        "weak_phases": weak_phases,
        "risk_indicators": risk_indicators,
        "phase_switches": phase_switches,
        "avg_phase_score": avg_phase_score,
    }


def assess_surgeon_history(surgeon_name, surgeries, average_counts):
    """
    Aggregates competency across all surgeries for one surgeon.
    Returns summary used in trainer dashboard.
    """
    surgeon_surgeries = [
        s for s in surgeries
        if s.get("surgeon") == surgeon_name and s.get("valid", True)
    ]

    if not surgeon_surgeries:
        return None

    scorecards = [assess_competency(s, average_counts) for s in surgeon_surgeries]

    skill_scores = [sc["skill_score"] for sc in scorecards]
    efficiencies = [sc["efficiency_score"] for sc in scorecards]

    # Aggregate weak phases across all surgeries
    weak_phase_counts = {}
    for sc in scorecards:
        for wp in sc["weak_phases"]:
            weak_phase_counts[wp["phase"]] = weak_phase_counts.get(wp["phase"], 0) + 1

    # Most consistently weak phase
    top_weak = max(weak_phase_counts, key=weak_phase_counts.get) if weak_phase_counts else None

    # Progress: compare first half vs second half skill scores
    progress = None
    if len(skill_scores) >= 4:
        mid = len(skill_scores) // 2
        first_half = mean(skill_scores[:mid])
        second_half = mean(skill_scores[mid:])
        progress = round(second_half - first_half, 1)

    latest = scorecards[-1]

    return {
        "surgeon": surgeon_name,
        "surgery_count": len(surgeon_surgeries),
        "avg_efficiency": round(mean(efficiencies), 1),
        "avg_skill_score": round(mean(skill_scores), 1),
        "skill_level": latest["skill_level"],
        "skill_color": latest["skill_color"],
        "weak_phase": _phase_label(top_weak) if top_weak else None,
        "weak_phase_key": top_weak,
        "progress": progress,
        "skill_trend": skill_scores,
    }
