import os
import numpy as np
import torch
from collections import Counter


def compute_class_weights(
    gt_path,
    split_file,
    actions_dict,
    normalize=True,
    device="cpu"
):

    counter = Counter()

    with open(split_file) as f:
        video_list = f.read().splitlines()

    # count labels across all videos
    for vid in video_list:
        gt_file = os.path.join(gt_path, vid)
        with open(gt_file) as f:
            labels = f.read().splitlines()

        for label in labels:
            counter[actions_dict[label]] += 1

    # store counts in array
    num_classes = len(actions_dict)

    counts = np.zeros(num_classes, dtype=np.float32)
    for k, v in counter.items():
        counts[k] = v

    # Avoid division by zero
    counts[counts == 0] = 1.0

    # computes inverse frequency weights
    weights = 1.0 / counts

    # normalize weights
    if normalize:
        weights = weights / weights.mean()

    # converts to pytorch tensor for crossEntropyLoss
    return torch.tensor(weights, dtype=torch.float32).to(device)
