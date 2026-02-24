import re

ANALYTIC_KEYWORDS = [
    "longest", "shortest", "list", "which", "how many",
    "exceeded", "greater", "less", "average", "duration",
    "time taken", "percentage", "threshold"
]

INTERPRETIVE_KEYWORDS = [
    "why", "explain", "reason", "interpret",
    "cause", "indicate", "significance", "can have",
    "may have", "risk of", "bleeding", "complication"
]

def classify_question(question: str) -> str:
    q = question.lower()

    has_analytic = any(k in q for k in ANALYTIC_KEYWORDS)
    has_interpretive = any(k in q for k in INTERPRETIVE_KEYWORDS)

    # Prioritize interpretive for medical questions
    if has_interpretive:
        return "interpretive"
    if has_analytic:
        return "analytic"
    return "interpretive"  # Default to interpretive for general questions