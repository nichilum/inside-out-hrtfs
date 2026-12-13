from pathlib import Path

import numpy as np
from hartufo import HrirSpec, Sonicom

BASE_DIR = Path("assets/")
DOMAIN = "time"


class SonicomData:
    def __init__(self, side, subject_ids=None):
        self.side = side
        self.sonicom = Sonicom(
            (BASE_DIR / f"sonicom_{side}").as_posix(),
            HrirSpec(DOMAIN, side),
            download=True,
            subject_ids=subject_ids,
        )

    @property
    def features(self):
        return np.asarray(
            self.sonicom.features, dtype=np.float32
        )  # (subjects, positions, length)

    @property
    def positions(self):
        return np.asarray(
            self.sonicom.positions(), dtype=np.float32
        )  # (posisitons, 3): az [deg], el [deg], dist [m]

    @property
    def hrir_length(self):
        return self.sonicom.hrir_length

    @property
    def subject_ids(self):
        return self.sonicom.subject_ids
