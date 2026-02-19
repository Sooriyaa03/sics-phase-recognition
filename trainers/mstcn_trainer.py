import os
import torch
import torch.nn as nn
from torch import optim # optimizers that update model weight

from losses.truncated_mse import TruncatedMSELoss


class MSTCNTrainer:

    def __init__(
        self,
        model,
        num_classes,
        device,
        lambda_mse=0.35, # Strength of smoothing
        class_weights=None
    ):
        self.model = model.to(device)
        self.device = device
        self.num_classes = num_classes
        self.lambda_mse = lambda_mse

        # Cross-entropy loss
        self.ce_loss = nn.CrossEntropyLoss( # punishes wrong predictions, rewards correct ones
            weight=class_weights, # model doesn't ignore rare frames
            ignore_index=-100 # padded frames
        )

        # Truncated temporal smoothing loss
        self.tmse_loss = TruncatedMSELoss(tau=4.0)

    # train 1 epoch
    def train_one_epoch(self, batch_gen, optimizer):
        self.model.train()

        epoch_loss = 0.0
        correct = 0
        total = 0

        while batch_gen.has_next():
            x, y, mask = batch_gen.next_batch()

            x = x.to(self.device)
            y = y.to(self.device)
            mask = mask.to(self.device)

            optimizer.zero_grad()
            outputs = self.model(x) # forward pass (B, C, T) # list of predictions per stage

            loss = 0.0

            # loss computed for every stage
            for out in outputs:
                ce = self.ce_loss(
                    out.transpose(2, 1).reshape(-1, self.num_classes),
                    y.view(-1)
                )
                # temporal MSE
                tmse = self.tmse_loss(out, mask)

                loss += ce + self.lambda_mse * tmse

            # back propagation
            loss.backward()
            optimizer.step()

            epoch_loss += loss.item()
            
            # accuracy calculation
            with torch.no_grad():
                preds = torch.argmax(outputs[-1], dim=1)
                valid = mask.squeeze(1) == 1

                correct += ((preds == y) & valid).sum().item()
                total += valid.sum().item()

        batch_gen.reset()
        acc = correct / total if total > 0 else 0.0

        return epoch_loss, acc

    def train(
        self,
        batch_gen,
        num_epochs,
        lr,
        save_dir,
        save_every=1
    ):
        optimizer = optim.Adam(self.model.parameters(), lr=lr)

        # Learning rate scheduler 60% training, 90% training
        scheduler = optim.lr_scheduler.MultiStepLR(
            optimizer,
            milestones=[int(0.6 * num_epochs), int(0.9 * num_epochs)],
            gamma=0.3
        )

        os.makedirs(save_dir, exist_ok=True)

        for epoch in range(num_epochs):
            loss, acc = self.train_one_epoch(batch_gen, optimizer)
            scheduler.step()

            if (epoch + 1) % save_every == 0:
                torch.save(
                    self.model.state_dict(),
                    os.path.join(save_dir, f"epoch-{epoch + 1}.pth")
                )

            print(
                f"[Epoch {epoch + 1}] "
                f"Loss: {loss:.4f} | Acc: {acc:.4f}"
            )
