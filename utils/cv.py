import random
import os


def make_k_folds(split_file, k=7, seed=42):

    with open(split_file) as f:
        videos = f.read().splitlines()

    random.Random(seed).shuffle(videos)

    fold_size = len(videos) // k
    folds = []

    for i in range(k):
        val_start = i * fold_size
        val_end = (i + 1) * fold_size if i < k - 1 else len(videos)

        val_videos = videos[val_start:val_end]
        train_videos = videos[:val_start] + videos[val_end:]

        folds.append((train_videos, val_videos))

    return folds


def write_split(videos, out_path):
    with open(out_path, "w") as f:
        for v in videos:
            f.write(v + "\n")
