def calculate_phase_switches(predictions):
    """Calculate total phase switches and phase repetition counts"""
    if not predictions or len(predictions) < 2:
        return 0, {}
    
    total_switches = 0
    phase_repetitions = {}
    
    for i in range(1, len(predictions)):
        if predictions[i] != predictions[i-1]:
            total_switches += 1
            phase = predictions[i]
            phase_repetitions[phase] = phase_repetitions.get(phase, 0) + 1
    
    return total_switches, phase_repetitions
