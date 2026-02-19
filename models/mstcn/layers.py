import torch
import torch.nn as nn
import torch.nn.functional as F

# Look at nearby frames (and far frames), smooth predictions, but don’t destroy the original signal
class DilatedResidualLayer(nn.Module):
    # Dilated Residual Layer used in Refinement stages
    # dilation -> How far in time to look
    # channels -> feature size
    def __init__(self, dilation, channels):
        super().__init__()

        self.conv_dilated = nn.Conv1d(
            channels,
            channels,
            kernel_size=3,
            padding=dilation, # keeps op len same as inp len
            dilation=dilation
        )
        self.conv_1x1 = nn.Conv1d(channels, channels, kernel_size=1)
        self.dropout = nn.Dropout(p=0.5) # Randomly turns off 50% of neurons during training

    def forward(self, x):
        out = F.relu(self.conv_dilated(x)) # Adds non-linearity
        out = self.conv_1x1(out) # Mixes internal features
        out = self.dropout(out) # Regularization
        return x + out # just add corrections to original signal
