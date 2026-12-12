import matplotlib.pyplot as plt
import torch
from safetensors import torch as stt

import seeding
from model import HRIRModel
from sonicom import SonicomData

seeding.seed(42)

sdl = SonicomData(side="left")

encoder = HRIRModel(sdl.hrir_length).encoder
stt.load_model(encoder, "outputs/encoder.safetensors")
encoder.eval()

decoder = HRIRModel(sdl.hrir_length).decoder
stt.load_model(decoder, "outputs/decoder.safetensors")
decoder.eval()

with torch.no_grad():
    subject = 0
    position = 0
    az, el, dist = sdl.positions[position]
    print(az, el, dist)

    x = sdl.features[subject, position, :]
    plt.plot(x)

    z = encoder(torch.from_numpy(x))
    print(z)

    x_hat = decoder(z, torch.Tensor([az, el]))
    plt.plot(x_hat)
    plt.show()
