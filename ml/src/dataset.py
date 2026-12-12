import torch
from torch.utils.data import Dataset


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
