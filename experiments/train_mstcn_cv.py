import os
import yaml
import torch
import numpy as np

from models.mstcn.mstcn_pp import MSTCN
from data_utils.batch_generator import BatchGenerator
from trainers.mstcn_trainer import MSTCNTrainer
from data_utils.class_weights import compute_class_weights
from utils.cv import make_k_folds, write_split
from experiments.validate_mstcn import run_evaluation


def main(config_path="configs/mstcn_sics.yaml"):
    with open(config_path) as f:
        cfg = yaml.safe_load(f)

    device = torch.device(
        cfg["training"]["device"]
        if torch.cuda.is_available()
        else "cpu"
    )

    paths = cfg["dataset"]["paths"]

    # Load mapping
    actions_dict = {}
    with open(paths["mapping"]) as f:
        for line in f:
            idx, name = line.strip().split()
            actions_dict[name] = int(idx)

    # Create folds
    folds = make_k_folds(paths["splits"]["train"], k=7)

    all_results = []

    for fold_idx, (train_videos, val_videos) in enumerate(folds):
        print(f"\n===== Fold {fold_idx + 1}/7 =====")

        fold_dir = f"checkpoints/SICS-105/cv_fold_{fold_idx + 1}"
        os.makedirs(fold_dir, exist_ok=True)

        train_split = os.path.join(fold_dir, "train.txt")
        val_split = os.path.join(fold_dir, "val.txt")

        write_split(train_videos, train_split)
        write_split(val_videos, val_split)

        # Batch generators
        train_gen = BatchGenerator(
            features_path=paths["features"],
            gt_path=paths["ground_truth"],
            actions_dict=actions_dict,
            sample_rate=cfg["dataset"]["sample_rate"]
        )
        train_gen.read_data(train_split)

        val_gen = BatchGenerator(
            features_path=paths["features"],
            gt_path=paths["ground_truth"],
            actions_dict=actions_dict,
            sample_rate=cfg["dataset"]["sample_rate"]
        )
        val_gen.read_data(val_split)

        # Class weights
        class_weights = compute_class_weights(
            gt_path=paths["ground_truth"],
            split_file=train_split,
            actions_dict=actions_dict,
            device=device
        )

        # Model
        model = MSTCN(
            num_layers_pg=cfg["model"]["num_layers_pg"],
            num_layers_r=cfg["model"]["num_layers_r"],
            num_refinements=cfg["model"]["num_refinements"],
            num_f_maps=cfg["model"]["num_f_maps"],
            input_dim=cfg["dataset"]["feature_dim"],
            num_classes=cfg["dataset"]["num_classes"]
        )

        trainer = MSTCNTrainer(
            model=model,
            num_classes=cfg["dataset"]["num_classes"],
            device=device,
            lambda_mse=cfg["loss"]["smoothing_mse"]["lambda"],
            class_weights=class_weights
        )

        trainer.train(
            batch_gen=train_gen,
            num_epochs=cfg["training"]["epochs"],
            lr=cfg["optimizer"]["lr"],
            save_dir=fold_dir,
            save_every=cfg["training"]["save_every"]

        )

        # Evaluate last checkpoint
        ckpt = os.path.join(fold_dir, f"epoch-{cfg['training']['epochs']}.pth")

        results = run_evaluation(
            model=model,
            checkpoint_path=ckpt,
            batch_gen=val_gen,
            device=device,
            num_classes=cfg["dataset"]["num_classes"]
        )

        all_results.append(results)

    # Aggregate
    print("\n===== 7-FOLD CV RESULTS =====")
    for key in all_results[0]:
        values = [r[key] for r in all_results]
        print(f"{key}: {np.mean(values):.4f} ± {np.std(values):.4f}")


if __name__ == "__main__":
    main()
