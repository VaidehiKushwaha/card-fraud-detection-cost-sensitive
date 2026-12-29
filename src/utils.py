
import numpy as np

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi, dlmb = p2 - p1, np.radians(lon2 - lon1)
    a = np.sin(dphi/2)**2 + np.cos(p1)*np.cos(p2)*np.sin(dlmb/2)**2
    return 2 * R * np.arcsin(np.sqrt(a))


import pandas as pd

def psi(expected, actual, bins=10):
    expected = pd.Series(expected).dropna(); actual = pd.Series(actual).dropna()
    cuts = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)))
    if len(cuts) < 3: return 0.0
    cuts[0], cuts[-1] = -np.inf, np.inf
    e = pd.cut(expected, cuts).value_counts(normalize=True, sort=False).clip(lower=1e-4)
    a = pd.cut(actual, cuts).value_counts(normalize=True, sort=False).clip(lower=1e-4)
    return float(((a - e) * np.log(a / e)).sum())
    