"""
generate_phase_sequence.py

For a chosen test video, runs the MS-TCN++ model and plots
predicted vs ground truth phase sequences as two stacked
colour bars — one row per sequence.

Usage:
    python generate_phase_sequence.py
    python generate_phase_sequence.py --video BL_0101
"""

import argparse
import numpy as np
import torch
import yaml
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from models.mstcn.mstcn_pp import MSTCN
from inference.post_processing import post_process_predictions


# ── Config ────────────────────────────────────────────────────────────────────

CONFIG_PATH     = "configs/mstcn_sics.yaml"
CHECKPOINT_PATH = "checkpoints/SICS-105/cv_fold_1/epoch-40.pth"
OUTPUT_PATH     = "phase_sequence.png"

# Default video — change or pass via --video argument
DEFAULT_VIDEO = "BL_0101"


# ── Phase colour map (matches frontend phaseColors.js palette) ────────────────

PHASE_COLORS = {
    "background":          "#6b7280",
    "cautery":             "#f97316",
    "scleral_groove":      "#eab308",
    "sideport":            "#84cc16",
    "AB_injection_and_wash": "#06b6d4",
    "OVD_injection":       "#3b82f6",
    "capsulorrhexis":      "#8b5cf6",
    "main_incision_entry": "#ec4899",
    "hydroprocedure":      "#14b8a6",
    "cortical_wash":       "#f43f5e",
    "OVD_IOL_insertion":   "#a855f7",
    "OVD_wash":            "#22c55e",
    "stromal_hydration":   "#fb923c",
}


# ── Argument parsing ──────────────────────────────────────────────────────────

parser = argparse.ArgumentParser()
parser.add_argument("--video", type=str, default=DEFAULT_VIDEO,
                    help="Video name without extension (e.g. BL_0101)")
args = parser.parse_args()
video_name = args.video


# ── Load config ───────────────────────────────────────────────────────────────

with open(CONFIG_PATH) as f:
    cfg = yaml.safe_load(f)

device    = torch.device("cuda" if torch.cuda.is_available() else "cpu")
paths     = cfg["dataset"]["paths"]
infer_cfg = cfg.get("inference", {})
print(f"Device: {device}  |  Video: {video_name}")


# ── Load phase mapping ────────────────────────────────────────────────────────

id2name = {}
name2id = {}
with open(paths["mapping"]) as f:
    for line in f:
        idx, name = line.strip().split()
        id2name[int(idx)] = name
        name2id[name] = int(idx)

num_classes = cfg["dataset"]["num_classes"]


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


# ── Load features ─────────────────────────────────────────────────────────────

import os
feature_path = os.path.join(paths["features"], f"{video_name}.npy")
gt_path      = os.path.join(paths["ground_truth"], f"{video_name}.txt")

if not os.path.exists(feature_path):
    raise FileNotFoundError(f"Feature file not found: {feature_path}")
if not os.path.exists(gt_path):
    raise FileNotFoundError(f"Ground truth file not found: {gt_path}")

features = np.load(feature_path)
print(f"Features shape: {features.shape}")


# ── Load ground truth ─────────────────────────────────────────────────────────

with open(gt_path) as f:
    gt_labels_raw = f.read().splitlines()

gt_ids = []
for lab in gt_labels_raw:
    if lab in name2id:
        gt_ids.append(name2id[lab])
    else:
        gt_ids.append(0)  # unknown → background

gt_ids = np.array(gt_ids)


# ── Run inference ─────────────────────────────────────────────────────────────

with torch.no_grad():
    x = torch.tensor(features, dtype=torch.float32).unsqueeze(0).to(device)
    outputs = model(x)
    logits  = outputs[-1]
    preds   = torch.argmax(logits, dim=1).squeeze(0).cpu().numpy()

preds = post_process_predictions(
    preds,
    median_kernel = infer_cfg.get("median_kernel", 11),
    min_duration  = infer_cfg.get("min_duration", 30),
)
preds = np.array(preds)

# Align lengths — both sequences trimmed to the shorter one
T = min(len(preds), len(gt_ids))
preds  = preds[:T]
gt_ids = gt_ids[:T]

print(f"Sequence length: {T} frames  ({T/15/60:.1f} min at 15fps)")
print(f"Pred unique phases : {sorted(set(preds.tolist()))}")
print(f"GT   unique phases : {sorted(set(gt_ids.tolist()))}")
diff_frames = np.where(preds != gt_ids)[0]
print(f"Frames where pred != GT: {len(diff_frames)} / {T}")

# ── Find best window to show differences ─────────────────────────────────────
# Show full sequence, but also print the region with most disagreement
if len(diff_frames) > 0:
    # Find the 30-second window (450 frames) with the most mismatches
    win = 450
    best_start = 0
    best_count = 0
    for s in range(0, T - win, win // 2):
        count = ((preds[s:s+win] != gt_ids[s:s+win])).sum()
        if count > best_count:
            best_count = count
            best_start = s
    print(f"Most disagreement in window [{best_start}:{best_start+win}] "
          f"({best_start/15:.0f}s–{(best_start+win)/15:.0f}s) — {best_count} mismatched frames")
else:
    best_start = 0


# ── Build colour arrays ───────────────────────────────────────────────────────

# Map each phase id to an RGB colour
phase_names = [id2name[i] for i in range(num_classes)]

def ids_to_rgb(id_seq, label=""):
    rgb = np.zeros((1, len(id_seq), 3), dtype=np.float32)
    for t, pid in enumerate(id_seq):
        name = id2name.get(int(pid), "background")
        hex_col = PHASE_COLORS.get(name, "#6b7280").lstrip("#")
        r, g, b = tuple(int(hex_col[i:i+2], 16) / 255.0 for i in (0, 2, 4))
        rgb[0, t] = [r, g, b]
    if label:
        sample = [id2name.get(int(p), "?") for p in id_seq[:10]]
        print(f"  {label} first 10 phases: {sample}")
    return rgb

gt_rgb   = ids_to_rgb(gt_ids, "GT  ")
pred_rgb = ids_to_rgb(preds,  "Pred")


# ── Plot ──────────────────────────────────────────────────────────────────────

fig, axes = plt.subplots(
    2, 1,
    figsize=(16, 4.8),
    gridspec_kw={"hspace": 0.7},
)
fig.patch.set_facecolor("#0f1117")

# Reserve space: top for suptitle, bottom for legend
fig.subplots_adjust(top=0.82, bottom=0.22)

bar_height = 0.72

for ax, rgb, label in zip(axes, [gt_rgb, pred_rgb], ["Ground Truth", "Predicted"]):
    ax.set_facecolor("#0f1117")
    ax.imshow(rgb, aspect="auto", interpolation="nearest",
              extent=[0, T, 0, bar_height])
    ax.set_xlim(0, T)
    ax.set_ylim(0, bar_height)
    ax.set_yticks([])

    # X axis — time in minutes
    fps = cfg["dataset"]["fps"]
    max_min = T / fps / 60
    minute_ticks = np.arange(0, max_min + 0.5, 1.0)
    ax.set_xticks([m * 60 * fps for m in minute_ticks])
    ax.set_xticklabels([f"{m:.0f}m" for m in minute_ticks],
                       color="white", fontsize=8)
    ax.tick_params(colors="white", length=3)

    ax.set_title(label, color="white", fontsize=11, pad=5, loc="left")

    for spine in ax.spines.values():
        spine.set_edgecolor("#2a2d34")

# ── Legend ────────────────────────────────────────────────────────────────────

present_ids = set(gt_ids.tolist()) | set(preds.tolist())
patches = []
for pid in sorted(present_ids):
    name     = id2name.get(pid, "background")
    hex_col  = PHASE_COLORS.get(name, "#6b7280")
    label    = name.replace("_", " ").title()
    patches.append(mpatches.Patch(color=hex_col, label=label))

fig.legend(
    handles=patches,
    loc="lower center",
    ncol=min(len(patches), 7),
    bbox_to_anchor=(0.5, 0.01),
    fontsize=8,
    framealpha=0,
    labelcolor="white",
    handlelength=1.4,
    handleheight=0.9,
    columnspacing=1.0,
)

fig.suptitle(
    f"Predicted vs Ground Truth Phase Sequence — {video_name}",
    color="white", fontsize=12, y=0.97,
)

plt.savefig(
    OUTPUT_PATH, dpi=180,
    bbox_inches="tight",
    facecolor=fig.get_facecolor(),
)
print(f"Saved: {OUTPUT_PATH}")
plt.show()
