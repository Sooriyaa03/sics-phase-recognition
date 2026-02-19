# backend/model_loader.py

import yaml
import torch

from models.mstcn.mstcn_pp import MSTCN
from inference.predict import MSTCNPredictor


def load_predictor(cfg):
    """
    Loads MS-TCN++ model and predictor ONCE at backend startup
    """

    device = torch.device(
        cfg["training"]["device"]
        if torch.cuda.is_available()
        else "cpu"
    )

    # -----------------------------
    # Load phase mapping (ID → name)
    # -----------------------------
    id_to_phase = {}
    with open(cfg["dataset"]["paths"]["mapping"]) as f:
        for line in f:
            idx, name = line.strip().split()
            id_to_phase[int(idx)] = name

    # -----------------------------
    # Build model
    # -----------------------------
    model_cfg = cfg["model"]

    model = MSTCN(
        num_layers_pg=model_cfg["num_layers_pg"],
        num_layers_r=model_cfg["num_layers_r"],
        num_refinements=model_cfg["num_refinements"],
        num_f_maps=model_cfg["num_f_maps"],
        input_dim=cfg["dataset"]["feature_dim"],
        num_classes=cfg["dataset"]["num_classes"]
    )

    # -----------------------------
    # Create predictor (FIXED HERE)
    # -----------------------------
    predictor = MSTCNPredictor(
        model=model,
        checkpoint_path=cfg["inference"]["checkpoint"],
        device=device,
        action_mapping=id_to_phase
    )

    return predictor, device
