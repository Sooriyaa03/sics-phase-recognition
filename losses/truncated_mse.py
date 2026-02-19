import torch
import torch.nn as nn
import torch.nn.functional as F


class TruncatedMSELoss(nn.Module):
    # Temporal → works across time
    # Truncated → limits extreme penalties
    # MSE → Mean Squared Error

    def __init__(self, tau=4.0):
        super().__init__()
        self.tau = tau # maximum allowed penalty   

    def forward(self, logits, mask):
        """
        Args:
            logits: (B, C, T)
            mask  : (B, 1, T)
        """

        log_probs = F.log_softmax(logits, dim=1)

        diff = log_probs[:, :, 1:] - log_probs[:, :, :-1]
        mse = diff.pow(2)

        # Mean over classes
        mse = mse.mean(dim=1, keepdim=True)

        # Truncate
        mse = torch.clamp(mse, max=self.tau)

        # Apply mask
        mse = mse * mask[:, :, 1:]

        return mse.mean()
