def longest_phase(phases):
    return max(phases, key=lambda p: p["frames"])


def average_frames(phases):
    return sum(p["frames"] for p in phases) / len(phases)


def phases_exceeding_average(phases):
    avg = average_frames(phases)
    return [p for p in phases if p["frames"] > avg]
