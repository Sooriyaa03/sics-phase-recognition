"""
generate_confusion_matrix.py

Runs the MS-TCN++ model on the test split and saves a
publication-quality confusion matrix as a PNG.

Usage:
    python generate_confusion_matrix.py
"""

import numpy as np
import torch
import yaml
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from sklearn.metrics import confusion_matrix

from models.mstcn.mstcn_pp import MSTCN
from data_utils.batch_generator import BatchGenerator
from inference.post_processing import post_process_predictions


# ── Config ────────────────────────────────────────────────────────────────────

CONFIG_PATH     = "configs/mstcn_sics.yaml"
CHECKPOINT_PATH = "checkpoints/SICS-105/cv_fold_1/epoch-40.pth"
OUTPUT_PATH     = "confusion_matrix.png"


# ── Load config ───────────────────────────────────────────────────────────────

with open(CONFIG_PATH) as f:
    cfg = yaml.safe_load(f)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Device: {device}")

paths       = cfg["dataset"]["paths"]
num_classes = cfg["dataset"]["num_classes"]
infer_cfg   = cfg.get("inference", {})


# ── Phase labels (id → name) ──────────────────────────────────────────────────

id2name = {}
with open(paths["mapping"]) as f:
    for line in f:
        idx, name = line.strip().split()
        id2name[int(idx)] = name.replace("_", "\n")   # wrap long names

name2id = {v.replace("\n", "_"): int(k) for k, v in id2name.items()}
class_names = [id2name[i] for i in range(num_classes)]


# ── Load model ────────────────────────────────────────────────────────────────

model_cfg = cfg["model"]
model = MSTCN(
    num_layers_pg  = model_cfg["num_layers_pg"],
    num_layers_r   = model_cfg["num_layers_r"],
    num_refinements= model_cfg["num_refinements"],
    num_f_maps     = model_cfg["num_f_maps"],
    input_dim      = cfg["dataset"]["feature_dim"],
    num_classes    = num_classes,
)

state = torch.load(CHECKPOINT_PATH, map_location=device)
model.load_state_dict(state)
model.to(device)
model.eval()
print("Model loaded.")


# ── Load test split ───────────────────────────────────────────────────────────

actions_dict = {}
with open(paths["mapping"]) as f:
    for line in f:
        idx, name = line.strip().split()
        actions_dict[name] = int(idx)

batch_gen = BatchGenerator(
    features_path = paths["features"],
    gt_path       = paths["ground_truth"],
    actions_dict  = actions_dict,
    sample_rate   = cfg["dataset"]["sample_rate"],
)
batch_gen.read_data(paths["splits"]["test"])
print(f"Test videos loaded: {len(batch_gen.video_list)}")


# ── Run inference ─────────────────────────────────────────────────────────────

all_true = []
all_pred = []

with torch.no_grad():
    while batch_gen.has_next():
        x, y, mask = batch_gen.next_batch()
        x, y, mask = x.to(device), y.to(device), mask.to(device)

        outputs = model(x)
        logits  = outputs[-1]
        preds   = torch.argmax(logits, dim=1).squeeze(0).cpu().numpy()

        # Post-process
        preds = post_process_predictions(
            preds,
            median_kernel = infer_cfg.get("median_kernel", 11),
            min_duration  = infer_cfg.get("min_duration", 30),
        )

        valid = mask.squeeze(0).squeeze(0).cpu().numpy().astype(bool)
        true  = y.squeeze(0).cpu().numpy()

        # Align lengths
        T = min(len(preds), len(true), valid.sum())
        true_valid = true[valid][:T]
        pred_valid = np.array(preds)[valid[:len(preds)]][:T]

        all_true.extend(true_valid.tolist())
        all_pred.extend(pred_valid.tolist())

print(f"Total frames evaluated: {len(all_true)}")


# ── Compute confusion matrix ──────────────────────────────────────────────────

cm = confusion_matrix(all_true, all_pred, labels=list(range(num_classes)))

# Normalise row-wise (recall per class)
cm_norm = cm.astype(float)
row_sums = cm_norm.sum(axis=1, keepdims=True)
row_sums[row_sums == 0] = 1
cm_norm = cm_norm / row_sums


# ── Plot ──────────────────────────────────────────────────────────────────────

fig, ax = plt.subplots(figsize=(13, 12))
fig.patch.set_facecolor("#0f1117")
ax.set_facecolor("#0f1117")

# YlOrRd: low values = pale yellow (readable dark text), high = dark red (readable white text)
im = ax.imshow(cm_norm, interpolation="nearest", cmap="YlOrRd", vmin=0, vmax=1)

# Colorbar
cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
cbar.ax.yaxis.set_tick_params(color="white")
cbar.outline.set_edgecolor("#444")
plt.setp(cbar.ax.yaxis.get_ticklabels(), color="white", fontsize=9)
cbar.set_label("Recall (normalised)", color="white", fontsize=10)

# Tick labels
ax.set_xticks(range(num_classes))
ax.set_yticks(range(num_classes))
ax.set_xticklabels(class_names, rotation=40, ha="right", fontsize=8, color="white")
ax.set_yticklabels(class_names, fontsize=8, color="white")

# Cell annotations — dark text on pale cells, white text on dark cells
for i in range(num_classes):
    for j in range(num_classes):
        val = cm_norm[i, j]
        # YlOrRd: values > 0.55 are dark enough for white text
        color = "white" if val > 0.55 else "#111111"
        ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                fontsize=7.5, color=color,
                fontweight="bold" if i == j else "normal")

# Labels
ax.set_xlabel("Predicted Phase", color="white", fontsize=11, labelpad=10)
ax.set_ylabel("True Phase", color="white", fontsize=11, labelpad=10)

# Title inside figure area using suptitle with tight y
fig.suptitle(
    "Confusion Matrix — MS-TCN++ on SICS-105 Test Set\n(Row-normalised · diagonal = recall per class)",
    color="white", fontsize=11, y=0.98,
)

# Spine colours
for spine in ax.spines.values():
    spine.set_edgecolor("#444")

ax.tick_params(colors="white")

plt.tight_layout(rect=[0, 0, 1, 0.95])
plt.savefig(OUTPUT_PATH, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
print(f"Saved: {OUTPUT_PATH}")
plt.show()
