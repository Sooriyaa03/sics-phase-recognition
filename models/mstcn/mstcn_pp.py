import torch
import torch.nn as nn
import torch.nn.functional as F # relu, softmax
import copy
from .stages import PredictionGeneration, RefinementStage

# inherit from base class of pytorch
class MSTCN(nn.Module):
    # returns list of predictions (one per stage)

    def __init__(
        self,
        num_layers_pg,  # depth of first stage
        num_layers_r,   # depth of refinement stages
        num_refinements,# num of refinement stages
        num_f_maps,     # num of internal feature channels
        input_dim,      # feature size per frame (1024)
        num_classes     # number of phases (13)
    ):
        super().__init__()

        #  first stage 
        self.pg = PredictionGeneration(
            num_layers=num_layers_pg,
            num_f_maps=num_f_maps,
            input_dim=input_dim,
            num_classes=num_classes
        )

        # later stages
        self.refinement_stages = nn.ModuleList([ # pytorch list to track parameters
            copy.deepcopy( # duplicate refinement layers to have their own weights
                RefinementStage(
                    num_layers=num_layers_r,
                    num_f_maps=num_f_maps,
                    num_classes=num_classes
                )
            )
            for _ in range(num_refinements)
        ])

    # actual computation
    def forward(self, x): # passed x (batch_size (1), num_frames)
        outputs = [] # stores output of each stage

        out = self.pg(x) # output is (B, num_classes)
        outputs.append(out)

        for stage in self.refinement_stages:
            out = stage(F.softmax(out, dim=1)) # converts raw scores to probabilities and passes to refinement stage
            outputs.append(out)

        return outputs
