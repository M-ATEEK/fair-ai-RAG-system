import numpy as np


def minmax_1_2(scores):
    s = np.asarray(scores, dtype=float)
    width = s.max() - s.min()
    if width == 0:
        return np.full_like(s, 1.5)
    return 1 + (s - s.min()) / width


def minmax_0_1(scores):
    s = np.asarray(scores, dtype=float)
    width = s.max() - s.min()
    if width == 0:
        return np.full_like(s, 0.5)
    return (s - s.min()) / width


def zscore(scores):
    s = np.asarray(scores, dtype=float)
    std = s.std()
    if std == 0:
        return np.zeros_like(s)
    return (s - s.mean()) / std


METHODS = {"minmax_1_2": minmax_1_2, "minmax_0_1": minmax_0_1, "zscore": zscore}


def normalize(scores, method: str):
    return METHODS[method](scores)
