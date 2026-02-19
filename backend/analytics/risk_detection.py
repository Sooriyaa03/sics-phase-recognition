def detect_risks(phases):
    """
    Flags phases that dominate workflow time.
    A phase > 30% of total time is considered a workflow risk.
    """

    risks = []

    for p in phases:
        percent = p.get("percent", 0)

        if percent >= 30:
            risks.append({
                "phase": p["name"],
                "percent": percent
            })

    return risks
