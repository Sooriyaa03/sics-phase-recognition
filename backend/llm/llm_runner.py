import requests
from backend.llm.prompts import SYSTEM_PROMPT

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "phi3:mini"


def explain(prompt: str) -> str:
    payload = {
        "model": MODEL,
        "prompt": SYSTEM_PROMPT + "\n\n" + prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 60
        }
    }

    r = requests.post(OLLAMA_URL, json=payload, timeout=20)
    r.raise_for_status()

    return r.json()["response"].strip()
