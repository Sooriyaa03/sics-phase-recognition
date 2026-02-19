import os
import yaml
import torch
import argparse
import numpy as np

from models.mstcn.mstcn_pp import MSTCN
from data_utils.batch_generator import BatchGenerator
from inference.post_processing import post_process_predictions
from evaluation.metrics import (
    edit_score,
    sensitivity_specificity,
    roc_pr_auc
)


# Load phase mapping
def load_action_mapping(path):
    mapping = {}
    with open(path) as f:
        for line in f:
            idx, name = line.strip().split()
            mapping[name] = int(idx)
    return mapping


# Load one model
def load_model(cfg, checkpoint_path, device):
    model_cfg = cfg["model"]

    model = MSTCN(
        num_layers_pg=model_cfg["num_layers_pg"],
        num_layers_r=model_cfg["num_layers_r"],
        num_refinements=model_cfg["num_refinements"],
        num_f_maps=model_cfg["num_f_maps"],
        input_dim=cfg["dataset"]["feature_dim"],
        num_classes=cfg["dataset"]["num_classes"]
    ).to(device)

    state = torch.load(checkpoint_path, map_location=device)
    model.load_state_dict(state)
    model.eval()

    return model


# Ensemble evaluation (WITH post-processing)
def ensemble_evaluate(models, batch_gen, device, num_classes):
    total_correct = 0
    total_frames = 0
    edit_scores = []

    y_true_all = []
    y_pred_all = []
    y_prob_all = []

    with torch.no_grad():
        while batch_gen.has_next():
            x, y, mask = batch_gen.next_batch()

            x = x.to(device)
            y = y.to(device)
            mask = mask.to(device)

            probs_ensemble = None

            # Run all models
            for model in models:
                outputs = model(x)
                logits = outputs[-1]
                probs = torch.softmax(logits, dim=1)

                if probs_ensemble is None:
                    probs_ensemble = probs
                else:
                    probs_ensemble += probs

            probs_ensemble /= len(models)

            # Raw predictions
            preds = torch.argmax(probs_ensemble, dim=1)

            valid = mask.squeeze(1) == 1

            yt = y[valid].cpu().numpy()
            yp = preds[valid].cpu().numpy()
            yp_prob = probs_ensemble.permute(0, 2, 1)[valid].cpu().numpy()

            # POST-PROCESSING (IMPORTANT)
            yp = post_process_predictions(
                yp,
                median_kernel=11,
                min_duration=30
            )

            # Metrics
            total_correct += (yt == yp).sum()
            total_frames += len(yt)

            edit_scores.append(
                edit_score(yt.tolist(), yp.tolist())
            )

            y_true_all.append(yt)
            y_pred_all.append(yp)
            y_prob_all.append(yp_prob)

    batch_gen.reset()

    y_true_all = np.concatenate(y_true_all)
    y_pred_all = np.concatenate(y_pred_all)
    y_prob_all = np.concatenate(y_prob_all)

    frame_acc = total_correct / max(total_frames, 1)

    sens, spec = sensitivity_specificity(
        y_true_all, y_pred_all, num_classes
    )

    roc_auc, pr_auc = roc_pr_auc(
        y_true_all, y_prob_all, num_classes
    )

    return {
        "frame_accuracy": float(frame_acc),
        "edit_score": float(np.mean(edit_scores)),
        "sensitivity": float(sens),
        "specificity": float(spec),
        "roc_auc": float(roc_auc),
        "pr_auc": float(pr_auc),
    }


def main(config_path):

    with open(config_path) as f:
        cfg = yaml.safe_load(f)

    device = torch.device(
        cfg["training"]["device"]
        if torch.cuda.is_available()
        else "cpu"
    )

    print("Using device:", device)

    paths = cfg["dataset"]["paths"]

    actions_dict = load_action_mapping(paths["mapping"])

    # Batch generator (TEST SET)
    batch_gen = BatchGenerator(
        features_path=paths["features"],
        gt_path=paths["ground_truth"],
        actions_dict=actions_dict,
        sample_rate=cfg["dataset"]["sample_rate"]
    )
    batch_gen.read_data(paths["splits"]["test"])

    # Load all fold models (epoch-40)
    models = []
    num_folds = 7

    for fold in range(1, num_folds + 1):
        ckpt = f"checkpoints/SICS-105/cv_fold_{fold}/epoch-{cfg['training']['epochs']}.pth"
        print(f"Loading fold {fold}: {ckpt}")
        model = load_model(cfg, ckpt, device)
        models.append(model)

    # Ensemble evaluation
    metrics = ensemble_evaluate(
        models=models,
        batch_gen=batch_gen,
        device=device,
        num_classes=cfg["dataset"]["num_classes"]
    )

    print("\n===== ENSEMBLE TEST RESULTS =====")
    for k, v in metrics.items():
        print(f"{k:15s}: {v:.4f}")
    print("=================================\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        type=str,
        default="configs/mstcn_sics.yaml"
    )
    args = parser.parse_args()

    main(args.config)
