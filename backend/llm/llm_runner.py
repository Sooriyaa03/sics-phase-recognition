import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2:1b"

SICS_KNOWLEDGE = """
SICS Surgery Phases:
- Incision: Creating surgical opening (HIGH bleeding risk)
- Scleral Groove: Creating groove in sclera (HIGH bleeding risk)  
- Tunnel Construction: Building surgical tunnel (MODERATE bleeding risk)
- Anterior Capsulotomy: Opening lens capsule
- Hydroprocedure: Fluid separation of lens layers
- Nucleus Delivery: Removing hard lens nucleus (LOW bleeding risk)
- Cortex Aspiration: Removing soft lens material (LOW bleeding risk)
- IOL Implantation: Inserting artificial lens (LOW bleeding risk)
- Stromal Hydration: Sealing wound with fluid
- Viscoelastic Removal: Removing surgical gel

Key Facts:
- Lens is inserted during IOL Implantation phase
- Video recorded at 15 frames per second
"""

def ask_llm(question: str, surgery_data: dict = None) -> str:
    
    prompt = f"{SICS_KNOWLEDGE}\n\n"
    
    if surgery_data:
        total_frames = surgery_data.get('total_frames', 0)
        total_minutes = round(total_frames / 15 / 60, 1)  # Convert frames to minutes (15 fps)
        
        prompt += f"Current Surgery Data:\n"
        prompt += f"- Total duration: {total_minutes} minutes\n"
        
        if surgery_data.get('phases'):
            prompt += f"\nPhase Breakdown:\n"
            for p in surgery_data['phases']:
                frames = p['frames']
                minutes = round(frames / 15 / 60, 1)
                prompt += f"- {p['name']}: {minutes} minutes ({p.get('percent', 0)}%)\n"
        
        if surgery_data.get('risks'):
            prompt += f"\nRisks detected: {len(surgery_data['risks'])}\n"
            for r in surgery_data['risks']:
                prompt += f"- {r.get('phase', 'Unknown')}: {r.get('reason', 'N/A')}\n"
    
    prompt += f"\nQuestion: {question}\n\nAnswer (2-3 sentences based on the actual surgery data above):"
    
    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 200,
            "stop": ["\n\nQuestion:", "\n\n\n"]
        }
    }
    
    try:
        r = requests.post(OLLAMA_URL, json=payload, timeout=30)
        r.raise_for_status()
        response = r.json()["response"].strip()
        return response if response else "Unable to generate response."
        
    except Exception:
        return "Unable to connect to AI assistant. Please check if Ollama is running."

def explain(prompt: str, max_tokens: int = 60) -> str:
    return ask_llm(prompt)
