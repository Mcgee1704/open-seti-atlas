"""Small PyTorch models for normalized time–frequency patches."""

import torch
from torch import nn

PATCH_SHAPE = (16, 32)


class RFIClassifier(nn.Module):
    """Predict an RFI logit. Labels must come from an external truth set."""

    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 16, 3, padding=1), nn.SiLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, 3, padding=1), nn.SiLU(),
            nn.AdaptiveAvgPool2d((4, 4)),
        )
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(512, 32), nn.SiLU(), nn.Linear(32, 1))

    def forward(self, samples):
        return self.head(self.features(samples)).squeeze(1)


class BackgroundAutoencoder(nn.Module):
    """Learn a compressed background representation without signal labels."""

    def __init__(self):
        super().__init__()
        self.encode = nn.Sequential(
            nn.Conv2d(1, 8, 4, stride=2, padding=1), nn.SiLU(),
            nn.Conv2d(8, 16, 4, stride=2, padding=1), nn.SiLU(),
            nn.Flatten(), nn.Linear(512, 24),
        )
        self.decode = nn.Sequential(
            nn.Linear(24, 512), nn.SiLU(), nn.Unflatten(1, (16, 4, 8)),
            nn.ConvTranspose2d(16, 8, 4, stride=2, padding=1), nn.SiLU(),
            nn.ConvTranspose2d(8, 1, 4, stride=2, padding=1),
        )

    def forward(self, samples):
        return self.decode(self.encode(samples))


def new_model(kind):
    return {"rfi": RFIClassifier, "anomaly": BackgroundAutoencoder}[kind]()


def score_model(model, kind, samples):
    if kind == "rfi":
        return model(samples).sigmoid()
    # Sparse features can disappear in a whole-patch mean.
    residual = (samples - model(samples)).abs().flatten(start_dim=1)
    return torch.topk(residual, k=residual.shape[1] // 10, dim=1).values.mean(dim=1)
