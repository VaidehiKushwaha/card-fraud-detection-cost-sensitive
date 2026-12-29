# src/metrics.py
import numpy as np, pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, precision_recall_curve

def pr_auc(y, s):
    return average_precision_score(y, s)

def roc_auc(y, s):
    return roc_auc_score(y, s)

def recall_at_precision(y, s, min_precision):
    """Highest recall achievable while keeping precision >= min_precision."""
    p, r, _ = precision_recall_curve(y, s)
    ok = p >= min_precision
    return float(r[ok].max()) if ok.any() else 0.0

def top_k(y, s, k):
    """Flag the k highest scores. Returns precision and recall."""
    y, s = np.asarray(y), np.asarray(s)
    idx = np.argsort(-s, kind="stable")[:k]
    tp = y[idx].sum()
    return {"precision": tp / k, "recall": tp / y.sum()}

def daily_capacity_flags(dates, s, frac):
    """Each day, flag the top floor(frac x that day's volume) transactions by score."""
    d = pd.DataFrame({"day": pd.to_datetime(pd.Series(dates)).dt.normalize().values, "s": np.asarray(s)})
    n = d.groupby("day")["s"].transform("size")
    rank = d.groupby("day")["s"].rank(method="first", ascending=False)
    return (rank <= np.floor(frac * n)).values

def dollar_recall(y, amt, flag):
    y, amt, flag = np.asarray(y), np.asarray(amt, float), np.asarray(flag, bool)
    return float((amt * y * flag).sum() / (amt * y).sum())

def total_cost(y, amt, flag, fee_fn=25.0, c_fd=10.0):
    """Missed fraud costs amount + fee; a blocked genuine transaction costs c_fd."""
    y, amt, flag = np.asarray(y), np.asarray(amt, float), np.asarray(flag, bool)
    missed = (y == 1) & ~flag
    false_block = (y == 0) & flag
    return float((amt[missed] + fee_fn).sum() + c_fd * false_block.sum())

def evaluate_scores(y, s, amt, dates, name, caps=(0.005, 0.01, 0.02)):
    y, s, amt = np.asarray(y), np.asarray(s), np.asarray(amt, float)
    row = {"model": name, "PR_AUC": pr_auc(y, s), "x_baseline": pr_auc(y, s) / y.mean(),
           "ROC_AUC": roc_auc(y, s),
           "rec@prec50": recall_at_precision(y, s, 0.5), "rec@prec30": recall_at_precision(y, s, 0.3)}
    for c in caps:
        flag = daily_capacity_flags(dates, s, c)
        row[f"rec@{c:.1%}"] = y[flag].sum() / y.sum()
        row[f"prec@{c:.1%}"] = y[flag].mean()
        row[f"$rec@{c:.1%}"] = dollar_recall(y, amt, flag)
    return row

def card_resamples(cards, B=200, seed=0):
    """Yield index arrays that re-draw whole cards with replacement (cluster bootstrap)."""
    codes, _ = pd.factorize(pd.Series(cards))
    order = np.argsort(codes, kind="stable")
    groups = np.split(order, np.flatnonzero(np.diff(codes[order])) + 1)
    rng = np.random.default_rng(seed)
    for _ in range(B):
        pick = rng.integers(0, len(groups), len(groups))
        yield np.concatenate([groups[j] for j in pick])