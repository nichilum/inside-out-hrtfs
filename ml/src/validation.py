import matplotlib.pyplot as plt
import numpy as np
import sofar as sf
import torch
from safetensors import torch as stt
from tqdm.std import tqdm

import seeding
from model import HRIRModel
from sonicom import SonicomData

seeding.seed(42)

sdr = SonicomData(side="right", subject_ids="random20")

encoder = HRIRModel(sdr.hrir_length).encoder
stt.load_model(encoder, "outputs/encoder.safetensors")
encoder.eval()

decoder = HRIRModel(sdr.hrir_length).decoder
stt.load_model(decoder, "outputs/decoder.safetensors")
decoder.eval()

print(decoder.state_dict().keys())

with torch.no_grad():
    subjects, positions, _ = sdr.features.shape
    avg_mse = 0
    for s_idx, subject in tqdm(enumerate(range(subjects))):
        for p_idx, position in enumerate(range(positions)):
            az, el, dist = sdr.positions[position]
            x = sdr.features[subject, position, :]
            z = encoder(torch.from_numpy(x))
            x_hat = decoder(z, torch.Tensor([az, el]))

            mse = np.mean((x - x_hat.numpy()) ** 2)
            avg_mse += mse

            if s_idx == 0 and p_idx == 0:
                print(f"az: {az}, el: {el}, dist: {dist}")
                print("Z: ", z)
                print("MSE: ", mse)
                plt.plot(x)
                plt.plot(x_hat)
                plt.show()
    avg_mse = avg_mse / (subjects * positions)

print(avg_mse)


def save_as_sofa(left_hrir, right_hrir, positions, fs, filename):
    if left_hrir and right_hrir:
        assert left_hrir.shape == right_hrir.shape

    sofa = sf.Sofa("SimpleFreeFieldHRIR")
    ir = np.zeros((len(positions), 2, len(left_hrir)))
    ir[:, 0, :] = x_hat  # left ear only; right ear stays zero
    sofa.Data_IR = ir
    sofa.Data_SamplingRate = fs
    sofa.SourcePosition = positions.astype(np.float64)  # az [deg], el [deg], dist [m]
    sofa.GLOBAL_Title = f"Autoencoder reconstruction for {filename}"
    sf.write_sofa(filename, sofa)
