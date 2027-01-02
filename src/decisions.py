# src/decisions.py
import numpy as np

def break_even(amt, c_fd=10.0, fee=25.0, c_rev=0.0):
    """Block when the fraud probability is above this number."""
    return (c_rev + c_fd) / (c_fd + np.asarray(amt, float) + fee)

def net_benefit(p, amt, c_fd=10.0, fee=25.0, c_rev=0.0):
    """Expected money saved by blocking instead of approving. Positive = block."""
    p, amt = np.asarray(p, float), np.asarray(amt, float)
    return p * (amt + fee) - c_rev - (1 - p) * c_fd

def row_cost(y, amt, flag, c_fd=10.0, fee=25.0, c_rev=0.0):
    """Realized cost of each transaction under a block/approve decision."""
    y, amt, flag = np.asarray(y), np.asarray(amt, float), np.asarray(flag, bool)
    missed  = np.where((y == 1) & ~flag, amt + fee, 0.0)
    blocked = np.where(flag, c_rev + np.where(y == 0, c_fd, 0.0), 0.0)
    return missed + blocked

def expected_cost(p, amt, flag, c_fd=10.0, fee=25.0, c_rev=0.0):
    """Expected cost if the probabilities are true."""
    p, amt, flag = np.asarray(p, float), np.asarray(amt, float), np.asarray(flag, bool)
    return np.where(flag, c_rev + (1 - p) * c_fd, p * (amt + fee)).sum()

def shift_odds(p, k):
    p = np.clip(np.asarray(p, float), 1e-9, 1 - 1e-9)
    o = p / (1 - p) * k
    return o / (1 + o)

    