
import numpy as np, pandas as pd
from utils import haversine_km

LAG_DAYS    = 30       # labels are trusted only when 30+ days old
PRIOR_RATE  = 0.0056   # FIXED constant: fraud rate of the fit window (written down, never recomputed)
M_SMOOTH    = 500      # strength of the prior, in pseudo-transactions
SMALL_AMT   = 25       # "small purchase" threshold (card-testing style)
NIGHT_HOURS = [22, 23, 0, 1, 2, 3]

def _secs(d):
    """Timestamps as whole seconds (works for any pandas time resolution)."""
    return d["trans_dt"].values.astype("datetime64[s]").astype("int64")

def window_sums(d, key, value, seconds):
    """For each row: the sum of `value` over EARLIER rows of the same `key`
    that happened within the last `seconds` seconds. The current row is excluded."""
    t, v = _secs(d), np.asarray(value, dtype=float)
    out = np.zeros(len(d))
    for pos in d.groupby(key).indices.values():          # pos = row positions of one card, in time order
        tt, vv = t[pos], v[pos]
        cs = np.concatenate([[0.0], np.cumsum(vv)])      # running totals, starting from 0
        left = np.searchsorted(tt, tt - seconds, side="left")   # first row inside the window
        out[pos] = cs[np.arange(len(pos))] - cs[left]    # (rows before me) minus (rows before the window)
    return out

def prev_mean_std(d, keys, value):
    """Mean, std and count of `value` over EARLIER rows with the same keys (current row excluded)."""
    v = pd.Series(np.asarray(value, dtype=float), index=d.index)
    grp = [d[k] for k in keys]
    n  = d.groupby(keys).cumcount().astype(float)        # how many earlier rows
    s  = v.groupby(grp).cumsum() - v                     # earlier sum
    s2 = (v ** 2).groupby(grp).cumsum() - v ** 2         # earlier sum of squares
    nn = n.where(n > 0)
    mean = s / nn
    var = (s2 - s ** 2 / nn) / (n - 1).where(n > 1)
    return mean, np.sqrt(var.clip(lower=0)), n

def mature_rate(d, key, lag_days=LAG_DAYS, m=M_SMOOTH, prior=PRIOR_RATE):
    """Smoothed fraud rate per `key`, using ONLY rows at least `lag_days` old (labels mature)."""
    t, y = _secs(d), d["is_fraud"].values.astype(float)
    lag = lag_days * 86400
    rate, count = np.full(len(d), np.nan), np.zeros(len(d))
    for pos in d.groupby(key).indices.values():
        tt, yy = t[pos], y[pos]
        cy = np.concatenate([[0.0], np.cumsum(yy)])
        j = np.searchsorted(tt, tt - lag, side="right")  # rows with time <= (now - lag)
        count[pos] = j
        rate[pos] = (cy[j] + m * prior) / (j + m)
    return rate, count


def build_features(d):
    """d must be time-sorted with a default 0..n-1 index. Returns one row of clues per transaction."""
    assert d["trans_dt"].is_monotonic_increasing and d.index.equals(pd.RangeIndex(len(d)))
    f = pd.DataFrame(index=d.index)
    amt  = d["amt"].values.astype(float)
    hour = d["trans_dt"].dt.hour
    hr   = hour.rename("hr")
    night = hour.isin(NIGHT_HOURS).astype(int)

    # ---- A. The transaction itself ----
    f["amt"], f["log_amt"] = amt, np.log1p(amt)
    f["hour"], f["night"] = hour, night
    f["dow"] = d["trans_dt"].dt.dayofweek
    f["category"] = d["category"].astype("category")
    f["dist_km"] = haversine_km(d["lat"], d["long"], d["merch_lat"], d["merch_long"])

    # ---- B. Velocity: how fast is this card being used? (earlier rows only) ----
    ones = np.ones(len(d))
    for nm, sec in {"1h": 3600, "24h": 86400, "7d": 7 * 86400}.items():
        f[f"cnt_{nm}"] = window_sums(d, "cc_num", ones, sec)
        f[f"sum_{nm}"] = window_sums(d, "cc_num", amt, sec)
    f["cnt_small_24h"] = window_sums(d, "cc_num", (amt <= SMALL_AMT).astype(float), 86400)
    avg7 = f["sum_7d"] / f["cnt_7d"].where(f["cnt_7d"] > 0)
    f["amt_ratio_7d"] = amt / avg7                                  # this amount vs the card's last-7-days average
    prev_t = d.groupby("cc_num")["trans_dt"].shift(1)
    f["min_since_prev"] = (d["trans_dt"] - prev_t).dt.total_seconds() / 60

    # ---- C. Deviation from this card's normal behavior (earlier rows only) ----
    mean_c, std_c, n_c = prev_mean_std(d, ["cc_num"], amt)
    f["amt_ratio_card"] = amt / mean_c                              # amount vs the card's all-time average
    f["amt_z_card"] = (amt - mean_c) / std_c.where(std_c > 0)       # in "typical wobbles" above average
    f["card_hist_n"] = n_c.clip(upper=50)                           # capped, so it cannot act as a calendar
    f["first_txn"] = (n_c == 0).astype(int)
    mean_cc, _, n_cc = prev_mean_std(d, ["cc_num", "category"], amt)
    f["amt_ratio_card_cat"] = amt / mean_cc                         # vs the card's average in THIS category
    f["card_cat_share"] = n_cc / n_c.where(n_c > 0)                 # how often the card shops in this category
    f["cat_first_time"] = (n_cc == 0).astype(int)
    f["merch_first_time"] = (d.groupby(["cc_num", "merchant"]).cumcount() == 0).astype(int)
    f["hour_share_card"] = d.groupby(["cc_num", hr]).cumcount() / n_c.where(n_c > 0)   # how often it shops at this hour
    f["night_share_card"], _, _ = prev_mean_std(d, ["cc_num"], night.values)             # how often it shops at night

    # ---- D. Risk of the counterparty (labels at least 30 days old) ----
    f["merch_risk"], _ = mature_rate(d, "merchant")
    f["cat_risk"],   _ = mature_rate(d, "category")

    num = f.select_dtypes("number").columns
    f[num] = f[num].replace([np.inf, -np.inf], np.nan)
    return f

    