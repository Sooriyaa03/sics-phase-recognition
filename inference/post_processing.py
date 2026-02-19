import numpy as np
from scipy.signal import medfilt


def median_filter(preds, kernel_size=11):
    if kernel_size % 2 == 0:
        kernel_size += 1
    return medfilt(preds, kernel_size=kernel_size)


def apply_duration_prior(preds, min_length=30):
    preds = preds.copy()
    T = len(preds)

    start = 0
    while start < T:
        end = start
        while end < T and preds[end] == preds[start]:
            end += 1

        segment_len = end - start

        if segment_len < min_length:
            # Prefer merge with previous, else next
            if start > 0:
                preds[start:end] = preds[start - 1]
            elif end < T:
                preds[start:end] = preds[end]

        start = end

    return preds


def post_process_predictions(
    preds,
    median_kernel=11,
    min_duration=30
):

    preds = median_filter(preds, kernel_size=median_kernel)
    preds = apply_duration_prior(preds, min_length=min_duration)
    return preds
