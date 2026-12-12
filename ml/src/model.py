import torch
from torch import nn


class HRIRModel:
    def __init__(self, hrir_sample_length, encoding_length=20, cond_dim=2) -> None:
        encoder = nn.Sequential(
            nn.Linear(hrir_sample_length, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, encoding_length),
        )

        decoder = nn.Sequential(
            nn.Linear(encoding_length + cond_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.Linear(256, hrir_sample_length),
            nn.Tanh(),
        )

        self.autoencoder = self.HRIRAutoencoder(decoder, encoder)
        self.encoder = self.HRIREncoder(encoder)
        self.decoder = self.HRIRDecoder(decoder)

    class HRIRAutoencoder(nn.Module):
        def __init__(self, decoder, encoder):
            super().__init__()
            self.encoder = encoder
            self.decoder = decoder

        def forward(self, x, cond):
            z = self.encoder(x)
            return self.decoder(torch.cat([z, cond], dim=-1))

    class HRIREncoder(nn.Module):
        def __init__(self, encoder):
            super().__init__()
            self.encoder = encoder

        def forward(self, x):
            return self.encoder(x)

    class HRIRDecoder(nn.Module):
        def __init__(self, decoder):
            super().__init__()
            self.decoder = decoder

        def forward(self, z, cond):
            return self.decoder(torch.cat([z, cond], dim=-1))
