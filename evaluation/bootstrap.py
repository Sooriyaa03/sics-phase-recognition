# evaluation/bootstrap.py
import numpy as np


def bootstrap_ci(
    per_video_metrics,
    num_bootstrap=500,
    ci=95,
    seed=42
):
    """
    Compute bootstrap confidence intervals.

    Args:
        per_video_metrics : dict[str, list[float]]
            Example:
            {
              "frame_accuracy": [0.8, 0.75, ...],
              "edit_score": [...],
              ...
            }
        num_bootstrap : number of resamples (paper = 500)
        ci            : confidence interval (paper = 95)
        seed          : reproducibility

    Returns:
        dict:
            metric -> {
                "mean": float,
                "ci_low": float,
                "ci_high": float
            }
    """

    rng = np.random.default_rng(seed)

    results = {}

    for metric, values in per_video_metrics.items():
        values = np.asarray(values)
        n = len(values)

        boot_means = []

        for _ in range(num_bootstrap):
            idx = rng.integers(0, n, size=n)
            boot_means.append(values[idx].mean())

        boot_means = np.asarray(boot_means)

        alpha = (100 - ci) / 2
        low = np.percentile(boot_means, alpha)
        high = np.percentile(boot_means, 100 - alpha)

        results[metric] = {
            "mean": values.mean(),
            "ci_low": low,
            "ci_high": high
        }

    return results
