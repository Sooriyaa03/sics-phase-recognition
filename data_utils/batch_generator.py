import os
import random #shuffling
import numpy as np
import torch #tensor creation


class BatchGenerator:
    #batch size is 1
    #removes unlabeled gaps
    #outputs padded tensors

    def __init__(
        self,
        features_path, #.npy
        gt_path, #.txt
        actions_dict,
        sample_rate=1
    ):
        self.features_path = features_path
        self.gt_path = gt_path
        self.actions_dict = actions_dict
        self.sample_rate = sample_rate

        self.video_list = [] #list of training videos
        self.index = 0 #current batch pointer

    # loads train/test split list
    def read_data(self, split_file):
        with open(split_file) as f:
            self.video_list = f.read().splitlines()

        random.shuffle(self.video_list)
        self.index = 0

    # shuffles again at new epoch
    def reset(self):
        self.index = 0
        random.shuffle(self.video_list)

    # checks if more videos exists in the list
    def has_next(self):
        return self.index < len(self.video_list)

    def next_batch(self, batch_size=1): # 1 video per batch
        batch_videos = self.video_list[self.index:self.index + batch_size] # select videos for batch
        self.index += batch_size

        features_list = []
        labels_list = []
        max_len = 0

        for vid in batch_videos:
            #loads feature file
            feat_file = os.path.join(
                self.features_path,
                vid.replace(".txt", ".npy")
            )
            gt_file = os.path.join(self.gt_path, vid)

            features = np.load(feat_file)[:, ::self.sample_rate] # sample_rate skips every 1st frame

            # load ground truth labels
            with open(gt_file) as f:
                raw_labels = f.read().splitlines() #each line per frame

            #remove unlabeled frames
            valid_indices = []
            labels = []

            for i, lab in enumerate(raw_labels):
                if lab in self.actions_dict: #if label in valid actions
                    valid_indices.append(i)
                    labels.append(self.actions_dict[lab])

            # Convert labels to integers
            labels = np.array(labels, dtype=np.int64)

            # Align features with valid ground trueth frames
            features = features[:, valid_indices]

            # clip to shortest length to prevent mismatch error
            T = min(features.shape[1], len(labels))
            features = features[:, :T]
            labels = labels[:T]

            # save into batch list
            features_list.append(features)
            labels_list.append(labels)
            max_len = max(max_len, T)

        # Allocate padded tensors
        B = len(features_list)
        C = features_list[0].shape[0]

        x = torch.zeros(B, C, max_len)
        y = torch.ones(B, max_len, dtype=torch.long) * (-100) #pytorch ignores -100 labels, so padded labels are ignored
        mask = torch.zeros(B, 1, max_len)

        # 1 means valid, 0 means padding
        for i in range(B):
            T = features_list[i].shape[1]
            x[i, :, :T] = torch.from_numpy(features_list[i])
            y[i, :T] = torch.from_numpy(labels_list[i])
            mask[i, 0, :T] = 1

        return x, y, mask
