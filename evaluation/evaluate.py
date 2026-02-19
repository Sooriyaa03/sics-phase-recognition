import numpy as np
import torch

from evaluation.metrics import (
    edit_score,
    sensitivity_specificity,
    roc_pr_auc
)


def evaluate_model(
    model,
    batch_gen,
    device,
    num_classes,
    return_per_video=False
):
    """
    Paper-aligned evaluation for MS-TCN++

    If return_per_video=True:
        returns per-video metrics for bootstrap CI

    Else:
        returns paper-level aggregated metrics
    """

    model.eval()

    total_correct = 0
    total_frames = 0

    edit_scores = []

    y_true_all = []
    y_pred_all = []
    y_prob_all = []

    # For bootstrap
    per_video = {
        "frame_accuracy": [],
        "edit_score": [],
        "sensitivity": [],
        "specificity": [],
        "roc_auc": [],
        "pr_auc": []
    }

    with torch.no_grad():
        while batch_gen.has_next():
            x, y, mask = batch_gen.next_batch()

            x = x.to(device)
            y = y.to(device)
            mask = mask.to(device)

            outputs = model(x)
            logits = outputs[-1]  # last refinement stage

            probs = torch.softmax(logits, dim=1)
            preds = torch.argmax(probs, dim=1)

            valid = mask.squeeze(1) == 1

            yt = y[valid].cpu().numpy()
            yp = preds[valid].cpu().numpy()
            yp_prob = probs.permute(0, 2, 1)[valid].cpu().numpy()

            # -----------------------------
            # Frame-wise accuracy (weighted)
            # -----------------------------
            total_correct += (yt == yp).sum()
            total_frames += len(yt)

            # -----------------------------
            # Edit score (per video)
            # -----------------------------
            es = edit_score(yt.tolist(), yp.tolist())
            edit_scores.append(es)

            # -----------------------------
            # Global accumulators
            # -----------------------------
            y_true_all.append(yt)
            y_pred_all.append(yp)
            y_prob_all.append(yp_prob)

            # -----------------------------
            # Per-video (for bootstrap)
            # -----------------------------
            if return_per_video:
                sens, spec = sensitivity_specificity(
                    yt, yp, num_classes
                )
                roc_auc, pr_auc = roc_pr_auc(
                    yt, yp_prob, num_classes
                )

                per_video["frame_accuracy"].append(
                    (yt == yp).mean()
                )
                per_video["edit_score"].append(es)
                per_video["sensitivity"].append(sens)
                per_video["specificity"].append(spec)
                per_video["roc_auc"].append(roc_auc)
                per_video["pr_auc"].append(pr_auc)

    batch_gen.reset()

    # -----------------------------
    # Bootstrap mode
    # -----------------------------
    if return_per_video:
        return per_video

    # -----------------------------
    # Paper-level aggregation
    # -----------------------------
    y_true_all = np.concatenate(y_true_all)
    y_pred_all = np.concatenate(y_pred_all)
    y_prob_all = np.concatenate(y_prob_all)

    frame_acc = total_correct / max(total_frames, 1)

    sens, spec = sensitivity_specificity(
        y_true_all,
        y_pred_all,
        num_classes
    )

    roc_auc, pr_auc = roc_pr_auc(
        y_true_all,
        y_prob_all,
        num_classes
    )

    return {
        "frame_accuracy": float(frame_acc),
        "edit_score": float(np.mean(edit_scores)),
        "sensitivity": float(sens),
        "specificity": float(spec),
        "roc_auc": float(roc_auc),
        "pr_auc": float(pr_auc),
    }
