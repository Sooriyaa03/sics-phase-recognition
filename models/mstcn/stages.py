import torch
import torch.nn as nn # convolutional, dropout layers
import torch.nn.functional as F # relu, softmax
from .layers import DilatedResidualLayer

# first rough prediction
class PredictionGeneration(nn.Module):
    # Uses dual dilated convolutions

    def __init__(self, num_layers, num_f_maps, input_dim, num_classes):
        super().__init__()

        self.num_layers = num_layers
        # Conv1d -> 1D convolution, Looks at neighboring frames
        # kernel_size -> no neighborhood, only changes the number of channels
        self.conv_in = nn.Conv1d(input_dim, num_f_maps, kernel_size=1)

        # Dilated → skip words to see further context
        
        # Small dilation → local detail (backward-looking)
        self.conv_dilated_1 = nn.ModuleList([
            nn.Conv1d(
                num_f_maps,
                num_f_maps,
                kernel_size=3,
                padding=2 ** (num_layers - 1 - i),
                dilation=2 ** (num_layers - 1 - i)
            )
            for i in range(num_layers)
        ])
        
        # Large dilation → long-range context (forward-looking)
        self.conv_dilated_2 = nn.ModuleList([
            nn.Conv1d(
                num_f_maps,
                num_f_maps,
                kernel_size=3,
                padding=2 ** i,
                dilation=2 ** i
            )
            for i in range(num_layers)
        ])

        # Two dilated outputs are concatenated
        self.conv_fusion = nn.ModuleList([
            nn.Conv1d(2 * num_f_maps, num_f_maps, kernel_size=1)
            for _ in range(num_layers)
        ])

        # Randomly disables neurons during training, Prevents over-confidence, Helps generalization
        self.dropout = nn.Dropout(p=0.5)
        self.conv_out = nn.Conv1d(num_f_maps, num_classes, kernel_size=1) # Internal features → phase scores

    def forward(self, x):
        out = self.conv_in(x) # Convert input features → internal representation.

        for i in range(self.num_layers):
            residual = out

            out = torch.cat([
                self.conv_dilated_1[i](out),
                self.conv_dilated_2[i](out)
            ], dim=1)

            out = self.conv_fusion[i](out)
            out = F.relu(out)
            out = self.dropout(out)
            out = out + residual

        return self.conv_out(out)

# fixes mistakes made earlier
class RefinementStage(nn.Module):
    """
    Refinement stage of MS-TCN++
    """

    def __init__(self, num_layers, num_f_maps, num_classes):
        super().__init__()

        self.conv_in = nn.Conv1d(num_classes, num_f_maps, kernel_size=1)

        # Looks at increasingly larger temporal context, Smooths over time
        self.layers = nn.ModuleList([
            DilatedResidualLayer(
                dilation=2 ** i,
                channels=num_f_maps
            )
            for i in range(num_layers)
        ])

        self.conv_out = nn.Conv1d(num_f_maps, num_classes, kernel_size=1)

    def forward(self, x):
        out = self.conv_in(x)
        for layer in self.layers: # Repeated smoothing
            out = layer(out)
        return self.conv_out(out)
