import os
from pathlib import Path

import numpy as np
import sofar as sf
import torch
import torch.nn as nn
from hartufo import HrirSpec, Sonicom
from torch.utils.data import DataLoader, Dataset

# def main():
#     filename = os.path.join("assets", "KEMAR.sofa")

#     print(filename)
#     with sf.SofaStream(filename) as file:
#         # get information about shape of the variable Data_IR:
#         # If a variable is accessed without indexing (i.e., without []) the type
#         # and shape is can be obtained from the netCDF4.Variable
#         data = file.Data_IR
#         print(f"{data}\n")

#         # read data for first receiver:
#         # If a variable is accessed with indexing, only the requested data slice
#         # is read directly from disk. In this case, the first channel is read.
#         receiver_1 = file.Data_IR[:, 0]

#     print(receiver_1)


base_dir = Path("assets/")
domain = "time"
side = "left"

ds = Sonicom(
    base_dir / "Sonicom", HrirSpec(domain, side), download=True, subject_ids="random20"
)

features = np.asarray(ds.features, dtype=np.float32)  # (subjects, positions, length)
positions = np.asarray(
    ds.positions(), dtype=np.float32
)  # (posisitons, 3): az [deg], el [deg], dist [m]

rng = np.random.default_rng(0)
perm = rng.permutation(features.shape[0])
n_val = max(1, len(perm) // 5)
val_idx, train_idx = perm[:n_val], perm[n_val:]


class SofaDataset(Dataset):
    def __init__(self, feats, pos):
        self.feats = torch.from_numpy(feats)  # (subjects, positions, length)
        self.pos = torch.from_numpy(pos)  # (positions, 3)

    def __len__(self):
        return self.feats.shape[1]

    def __getitem__(self, p):
        """get all filters from all subjects for one position"""
        x = self.feats[:, p, :]  # (subjects, length)
        az, el = self.pos[p, 0], self.pos[p, 1]
        return x, az, el


train_loader = DataLoader(
    SofaDataset(features[train_idx], positions), batch_size=None, shuffle=True
)
val_loader = DataLoader(
    SofaDataset(features[val_idx], positions), batch_size=None, shuffle=False
)


class HRTFAutoencoder(nn.Module):
    def __init__(self, length, latent=20, cond_dim=2):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(length + cond_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, latent),
        )
        self.decoder = nn.Sequential(
            nn.Linear(latent + cond_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.Linear(256, length),
            nn.Tanh(),
        )

    def forward(self, x, cond):
        z = self.encoder(torch.cat([x, cond], dim=-1))
        return self.decoder(torch.cat([z, cond], dim=-1)), z


device = "cuda" if torch.cuda.is_available() else "cpu"
model = HRTFAutoencoder(ds.hrir_length, latent=20).to(device)
opt = torch.optim.Adam(model.parameters(), lr=1e-3)
loss_fn = nn.MSELoss()


def run_epoch(loader, train):
    model.train(train)
    total = 0.0
    with torch.set_grad_enabled(train):
        for x, az, el in loader:
            x = x.to(device)
            cond = torch.stack([az, el]).unsqueeze(0).expand(x.shape[0], -1).to(device)
            x_hat, _ = model(x, cond)
            loss = loss_fn(x_hat, x)
            if train:
                opt.zero_grad()
                loss.backward()
                opt.step()
            total += loss.item()
    return total / len(loader)


for epoch in range(1, 51):
    tr = run_epoch(train_loader, True)
    va = run_epoch(val_loader, False)
    if epoch % 5 == 0 or epoch == 1:
        print(f"epoch {epoch:3d}  train {tr:.6f}  val {va:.6f}")


torch.save(model.state_dict(), "hrtf_ae.pt")
