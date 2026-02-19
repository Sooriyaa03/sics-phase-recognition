import re

ANALYTIC_KEYWORDS = [
    "longest", "shortest", "list", "which", "how many",
    "exceeded", "greater", "less", "average", "duration",
    "time taken", "percentage"
]

INTERPRETIVE_KEYWORDS = [
    "why", "explain", "reason", "interpret",
    "cause", "indicate", "significance"
]

def classify_question(question: str) -> str:
    q = question.lower()

    has_analytic = any(k in q for k in ANALYTIC_KEYWORDS)
    has_interpretive = any(k in q for k in INTERPRETIVE_KEYWORDS)

    if has_analytic and has_interpretive:
        return "mixed"
    if has_analytic:
        return "analytic"
    return "interpretive"