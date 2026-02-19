import numpy as np
import torch

from inference.post_processing import post_process_predictions


class MSTCNPredictor:
    def __init__(
        self,
        model,
        checkpoint_path,
        device,
        action_mapping=None
    ):

        self.device = device
        self.model = model.to(device)

        # Load trained weights
        state = torch.load(checkpoint_path, map_location=device)
        self.model.load_state_dict(state)
        self.model.eval()

        self.action_mapping = action_mapping

    @torch.no_grad()
    def predict_from_features(self, features, inference_cfg):
        # Optional subsampling
        sample_rate = inference_cfg.get("sample_rate", 1)
        features = features[:, ::sample_rate]

        x = torch.tensor(
            features,
            dtype=torch.float32
        ).unsqueeze(0).to(self.device)  # (1, C, T)

        outputs = self.model(x)
        logits = outputs[-1]  # last refinement stage

        # Raw predictions
        preds = torch.argmax(logits, dim=1).squeeze(0).cpu().numpy()

        # post processing
        preds = post_process_predictions(
            preds,
            median_kernel=inference_cfg.get("median_kernel", 11),
            min_duration=inference_cfg.get("min_duration", 30)
        )

        # Optional label mapping
        if self.action_mapping is not None:
            preds = [self.action_mapping[p] for p in preds]

        return preds

    # Predict from feature file (.npy)
    def predict_from_file(self, feature_path, inference_cfg):
        features = np.load(feature_path)
        return self.predict_from_features(features, inference_cfg)
