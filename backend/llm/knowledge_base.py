# SICS Phase Knowledge Base

PHASE_KNOWLEDGE = {
    "incision": {
        "description": "Creating the initial surgical opening in the eye",
        "bleeding_risk": "High - involves cutting tissue and blood vessels",
        "complications": ["bleeding", "wound leak", "infection"],
        "duration_normal": "Short phase, typically 5-10% of surgery"
    },
    "scleral_groove": {
        "description": "Creating a groove in the sclera (white part of eye)",
        "bleeding_risk": "Moderate - careful dissection required",
        "complications": ["bleeding", "irregular groove", "perforation"],
        "duration_normal": "Moderate phase, typically 10-15% of surgery"
    },
    "tunnel_construction": {
        "description": "Building the surgical tunnel for lens removal",
        "bleeding_risk": "Low to moderate",
        "complications": ["tunnel tear", "irregular tunnel"],
        "duration_normal": "Moderate phase, typically 10-15% of surgery"
    },
    "anterior_capsulotomy": {
        "description": "Opening the lens capsule",
        "bleeding_risk": "Low - avascular tissue",
        "complications": ["capsule tear", "incomplete opening"],
        "duration_normal": "Short phase, typically 5-10% of surgery"
    },
    "hydroprocedure": {
        "description": "Using fluid to separate lens layers",
        "bleeding_risk": "Very low",
        "complications": ["inadequate hydration", "capsule damage"],
        "duration_normal": "Variable, typically 15-25% of surgery"
    },
    "nucleus_delivery": {
        "description": "Removing the hard lens nucleus",
        "bleeding_risk": "Low",
        "complications": ["nucleus drop", "zonular dialysis", "capsule tear"],
        "duration_normal": "Moderate phase, typically 10-20% of surgery"
    },
    "cortex_aspiration": {
        "description": "Removing remaining soft lens material",
        "bleeding_risk": "Low",
        "complications": ["capsule tear", "incomplete removal"],
        "duration_normal": "Moderate phase, typically 10-15% of surgery"
    },
    "iol_implantation": {
        "description": "Inserting the artificial intraocular lens (IOL)",
        "bleeding_risk": "Low",
        "complications": ["IOL malposition", "capsule damage"],
        "duration_normal": "Short to moderate, typically 5-10% of surgery"
    },
    "stromal_hydration": {
        "description": "Sealing the wound with fluid injection",
        "bleeding_risk": "Very low",
        "complications": ["inadequate seal", "wound leak"],
        "duration_normal": "Short phase, typically 5-10% of surgery"
    },
    "viscoelastic_removal": {
        "description": "Removing surgical gel from the eye",
        "bleeding_risk": "Very low",
        "complications": ["incomplete removal", "pressure spike"],
        "duration_normal": "Short phase, typically 5-10% of surgery"
    },
    "background": {
        "description": "Idle time or preparation between phases",
        "bleeding_risk": "None",
        "complications": [],
        "duration_normal": "Should be minimal, ideally <10% of surgery"
    }
}

def get_phase_info(phase_name, info_type="description"):
    """Get information about a specific phase"""
    phase_key = phase_name.lower().replace(" ", "_")
    if phase_key in PHASE_KNOWLEDGE:
        return PHASE_KNOWLEDGE[phase_key].get(info_type, "Information not available")
    return "Phase not recognized"

def get_bleeding_risk_phases():
    """Get phases with bleeding risk"""
    high_risk = []
    moderate_risk = []
    
    for phase, info in PHASE_KNOWLEDGE.items():
        risk = info.get("bleeding_risk", "").lower()
        if "high" in risk:
            high_risk.append(phase.replace("_", " ").title())
        elif "moderate" in risk:
            moderate_risk.append(phase.replace("_", " ").title())
    
    return high_risk, moderate_risk

def find_phase_by_keyword(keyword):
    """Find phase based on keyword (e.g., 'lens inserted' -> IOL implantation)"""
    keyword = keyword.lower()
    
    # Direct mappings
    if "lens" in keyword and ("insert" in keyword or "implant" in keyword):
        return "iol_implantation"
    if "incision" in keyword or "cut" in keyword:
        return "incision"
    if "groove" in keyword:
        return "scleral_groove"
    if "tunnel" in keyword:
        return "tunnel_construction"
    if "capsule" in keyword:
        return "anterior_capsulotomy"
    if "hydro" in keyword or "fluid" in keyword:
        return "hydroprocedure"
    if "nucleus" in keyword:
        return "nucleus_delivery"
    if "cortex" in keyword or "aspiration" in keyword:
        return "cortex_aspiration"
    if "seal" in keyword or "stromal" in keyword:
        return "stromal_hydration"
    if "gel" in keyword or "viscoelastic" in keyword:
        return "viscoelastic_removal"
    
    return None
