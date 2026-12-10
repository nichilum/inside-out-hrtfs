from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import sofar as sf
import torch
import torch.nn as nn
from hartufo import HrirSpec, Sonicom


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


ckpt = torch.load("hrtf_ae.pt", weights_only=False)
subject = ckpt["val_subjects"][
    0
]  # idk if this is okay to do, but techically the model never saw it right?

base_dir = Path("assets/")
domain = "time"
side = "left"
ds = Sonicom(
    base_dir / "Sonicom", HrirSpec(domain, side), download=True, subject_ids="random20"
)

x = np.asarray(ds.features, dtype=np.float32)[0]  # (positions, length)
pos = np.asarray(
    ds.positions(), dtype=np.float32
)  # (posisitons, 3): az [deg], el [deg], dist [m]

model = HRTFAutoencoder(ds.hrir_length)
model.load_state_dict(ckpt["model"])
model.eval()

with torch.no_grad():
    cond = torch.from_numpy(pos[:, :2])  # az, el in degrees
    x_hat, z = model(torch.from_numpy(x), cond)
x_hat = x_hat.numpy()

mse = np.mean((x - x_hat) ** 2)
print(f"subject {subject}: MSE {mse:.3e}, latent shape {tuple(z.shape)}")


# ------------------------- SLOP ----------------------------
p = int(
    np.argmin(np.abs(pos[:, 0] - 90) + np.abs(pos[:, 1]))
)  # closest to az 90°, el 0°
fs = ds.hrir_samplerate
f = np.fft.rfftfreq(ds.hrir_length, 1 / fs)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
fig.suptitle(f"Subject {subject}, az {pos[p, 0]:.0f}°, el {pos[p, 1]:.0f}°")
ax1.plot(x[p], label="original")
ax1.plot(x_hat[p], label="reconstructed", alpha=0.8)
ax1.set_xlabel("samples")
ax1.legend()
db = lambda h: 20 * np.log10(np.abs(np.fft.rfft(h)) + 1e-12)
ax2.semilogx(f[1:], db(x[p])[1:], label="original")
ax2.semilogx(f[1:], db(x_hat[p])[1:], label="reconstructed", alpha=0.8)
ax2.set_xlabel("Hz")
ax2.set_ylabel("dB")
ax2.legend()
plt.tight_layout()
plt.show()

# ---------------- save as SOFA ----------------
sofa = sf.Sofa("SimpleFreeFieldHRIR")
ir = np.zeros((len(pos), 2, ds.hrir_length))
ir[:, 0, :] = x_hat  # left ear only; right ear stays zero
sofa.Data_IR = ir
sofa.Data_SamplingRate = fs
sofa.SourcePosition = pos.astype(np.float64)  # az [deg], el [deg], dist [m]
sofa.GLOBAL_Title = f"Autoencoder reconstruction, SONICOM subject {subject}"
sf.write_sofa(f"assets/reconstructed_subject_{subject}.sofa", sofa)
print(f"saved reconstructed_subject_{subject}.sofa")
