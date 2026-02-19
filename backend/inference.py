# backend/inference.py

import torch
import numpy as np
from models.mstcn.mstcn_pp import MSTCN


class MSTCNInference:
    def __init__(self, cfg, checkpoint_path, device):
        self.device = device

        model_cfg = cfg["model"]

        self.model = MSTCN(
            num_layers_pg=model_cfg["num_layers_pg"],
            num_layers_r=model_cfg["num_layers_r"],
            num_refinements=model_cfg["num_refinements"],
            num_f_maps=model_cfg["num_f_maps"],
            input_dim=cfg["dataset"]["feature_dim"],
            num_classes=cfg["dataset"]["num_classes"]
        ).to(device)

        state = torch.load(checkpoint_path, map_location=device)
        self.model.load_state_dict(state)
        self.model.eval()

    def predict(self, features: np.ndarray):
        """
        features: np.ndarray of shape (1024, T)
        returns: np.ndarray of shape (T,)
        """

        with torch.no_grad():
            x = torch.tensor(features, dtype=torch.float32)
            x = x.unsqueeze(0).to(self.device)  # (1, 1024, T)

            outputs = self.model(x)
            logits = outputs[-1]

            preds = torch.argmax(logits, dim=1)
            return preds.squeeze(0).cpu().numpy()
