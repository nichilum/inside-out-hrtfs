import os

import numpy as np
import torch
from safetensors import torch as stt
from torch import nn
from torch.utils.data import DataLoader

import seeding
from dataset import SofaDataset
from model import HRIRModel
from sonicom import SonicomData

seeding.seed(42)

sdl = SonicomData(side="left")

rng = np.random.default_rng(0)
perm = rng.permutation(sdl.features.shape[0])
n_val = max(1, len(perm) // 5)
val_idx, train_idx = perm[:n_val], perm[n_val:]

print(sdl.features.shape)

train_loader = DataLoader(
    SofaDataset(sdl.features[train_idx], sdl.positions), batch_size=None, shuffle=True
)
val_loader = DataLoader(
    SofaDataset(sdl.features[val_idx], sdl.positions), batch_size=None, shuffle=False
)


model = HRIRModel(sdl.hrir_length, encoding_length=20, cond_dim=2)
device = "cuda" if torch.cuda.is_available() else "cpu"
autoencoder = model.autoencoder.to(device)
opt = torch.optim.Adam(autoencoder.parameters(), lr=1e-3)
loss_fn = nn.MSELoss()


def run_epoch(loader, train):
    autoencoder.train(train)
    total = 0.0
    with torch.set_grad_enabled(train):
        for x, az, el in loader:
            x = x.to(device)
            cond = torch.stack([az, el]).unsqueeze(0).expand(x.shape[0], -1).to(device)
            x_hat = autoencoder(x, cond)
            loss = loss_fn(x_hat, x)
            if train:
                opt.zero_grad()
                loss.backward()
                opt.step()
            total += loss.item()
    return total / len(loader)


for epoch in range(51):
    tr = run_epoch(train_loader, True)
    va = run_epoch(val_loader, False)
    if epoch % 5 == 0 or epoch == 1:
        print(f"epoch {epoch:3d}  train {tr:.6f}  val {va:.6f}")

if not os.path.isdir("outputs"):
    os.makedirs("outputs")

stt.save_model(model.decoder, "outputs/decoder.safetensors")
stt.save_model(model.encoder, "outputs/encoder.safetensors")
