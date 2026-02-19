import yaml
import torch
import argparse

from models.mstcn.mstcn_pp import MSTCN
from data_utils.batch_generator import BatchGenerator
from evaluation.evaluate import evaluate_model
from evaluation.bootstrap import bootstrap_ci


# Load phase mapping
def load_action_mapping(path):
    mapping = {}
    with open(path) as f:
        for line in f:
            idx, name = line.strip().split()
            mapping[name] = int(idx)
    return mapping


# evaluation function
def run_evaluation(
    model,
    checkpoint_path,
    batch_gen,
    device,
    num_classes,
    bootstrap=False,
    num_bootstrap=500
):

    print(f"Loading checkpoint: {checkpoint_path}")

    state = torch.load(checkpoint_path, map_location=device)
    model.load_state_dict(state)
    model.to(device)
    model.eval()

    if bootstrap:
        per_video_metrics = evaluate_model(
            model=model,
            batch_gen=batch_gen,
            device=device,
            num_classes=num_classes,
            return_per_video=True
        )
        return bootstrap_ci(
            per_video_metrics,
            num_bootstrap=num_bootstrap
        )

    return evaluate_model(
        model=model,
        batch_gen=batch_gen,
        device=device,
        num_classes=num_classes
    )


# CLI entry point
def main(config_path, checkpoint_path, split):

    # Load config
    with open(config_path, "r") as f:
        cfg = yaml.safe_load(f)

    device = torch.device(
        cfg["training"]["device"]
        if torch.cuda.is_available()
        else "cpu"
    )

    print("Using device:", device)
    
    # Dataset paths
    paths = cfg["dataset"]["paths"]

    # strict split check
    if split not in paths["splits"]:
        raise ValueError(
            f"Split '{split}' not available in dataset. "
            f"Available splits: {list(paths['splits'].keys())}\n"
            f"NOTE: validate_mstcn.py is intended for TEST SET evaluation only.\n"
            f"Validation happens exclusively inside CV."
        )

    split_file = paths["splits"][split]

    # Load mapping
    actions_dict = load_action_mapping(paths["mapping"])

    # Batch generator
    batch_gen = BatchGenerator(
        features_path=paths["features"],
        gt_path=paths["ground_truth"],
        actions_dict=actions_dict,
        sample_rate=cfg["dataset"]["sample_rate"]
    )
    batch_gen.read_data(split_file)
    
    # Model
    model_cfg = cfg["model"]

    model = MSTCN(
        num_layers_pg=model_cfg["num_layers_pg"],
        num_layers_r=model_cfg["num_layers_r"],
        num_refinements=model_cfg["num_refinements"],
        num_f_maps=model_cfg["num_f_maps"],
        input_dim=cfg["dataset"]["feature_dim"],
        num_classes=cfg["dataset"]["num_classes"]
    )

    # Run evaluation
    metrics = run_evaluation(
        model=model,
        checkpoint_path=checkpoint_path,
        batch_gen=batch_gen,
        device=device,
        num_classes=cfg["dataset"]["num_classes"],
        bootstrap=cfg["evaluation"]["confidence_intervals"]["enabled"],
        num_bootstrap=cfg["evaluation"]["confidence_intervals"]["num_bootstrap"]
    )

    print("\n===== TEST SET RESULTS =====")

    if isinstance(next(iter(metrics.values())), dict):
        for k, v in metrics.items():
            print(
                f"{k:15s}: "
                f"{v['mean']:.2f} "
                f"[{v['ci_low']:.2f} – {v['ci_high']:.2f}]"
            )
    else:
        for k, v in metrics.items():
            print(f"{k:15s}: {v:.4f}")

    print("=============================\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="MS-TCN++ TEST SET evaluation (paper-aligned)"
    )
    parser.add_argument("--config", type=str, required=True)
    parser.add_argument("--checkpoint", type=str, required=True)
    parser.add_argument(
        "--split",
        type=str,
        default="test",
        help="Dataset split (TEST ONLY)"
    )

    args = parser.parse_args()

    main(
        config_path=args.config,
        checkpoint_path=args.checkpoint,
        split=args.split
    )
