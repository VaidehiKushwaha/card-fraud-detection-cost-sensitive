
import numpy as np
import pandas as pd

AMT_EDGES = [0, 10, 25, 100, 250, 500, 1000, 1500, np.inf]
HIST_LOG   = ["cnt_1h","cnt_24h","cnt_7d","sum_1h","sum_24h","sum_7d","cnt_small_24h","min_since_prev"]
HIST_RATIO = ["amt_ratio_7d","amt_ratio_card","amt_ratio_card_cat"]
HIST_SHARE = ["card_cat_share","hour_share_card","night_share_card"]
HIST_FLAG  = ["first_txn","cat_first_time","merch_first_time"]

def prep_linear(X, level, cats):
    """level 1: transaction clues; 2: + card/behavior history; 3: + night x amount interactions."""
    out = pd.DataFrame(index=X.index)
    ab = pd.cut(X["amt"], AMT_EDGES, labels=False)                       # amount bin 0..7
    for k in range(len(AMT_EDGES) - 1):
        out[f"amt_bin{k}"] = (ab == k).astype(float)
    out["night"] = X["night"].astype(float)
    cat = pd.Series(pd.Categorical(X["category"].astype(str), categories=cats), index=X.index)
    out = out.join(pd.get_dummies(cat, prefix="cat", dtype=float))
    if level >= 2:
        for c in HIST_LOG:   out[c] = np.log1p(X[c])
        for c in HIST_RATIO: out[c] = np.log1p(X[c].clip(0, 100))
        out["amt_z_card"] = X["amt_z_card"].clip(-5, 20)
        for c in HIST_SHARE + HIST_FLAG + ["dist_km"]: out[c] = X[c].astype(float)
    if level >= 3:
        for k in range(len(AMT_EDGES) - 1):
            out[f"night_x_amt_bin{k}"] = out["night"] * out[f"amt_bin{k}"]
    return out

from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

def make_logit(C=1.0):
    return Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)),
                     ("sc", StandardScaler()),
                     ("lr", LogisticRegression(C=C, max_iter=3000))])




import pandas as pd
import numpy as np

AMT_EDGES = [0, 10, 25, 100, 250, 500, 1000, 1500, np.inf]

HIST_LOG   = ["cnt_1h","cnt_24h","cnt_7d","sum_1h","sum_24h","sum_7d","cnt_small_24h","min_since_prev"]
HIST_RATIO = ["amt_ratio_7d","amt_ratio_card","amt_ratio_card_cat"]
HIST_SHARE = ["card_cat_share","hour_share_card","night_share_card"]
HIST_FLAG  = ["first_txn","cat_first_time","merch_first_time"]

def prep_linear(X, level, cats):
    """level 1: transaction clues; 2: + card/behavior history; 3: + night x amount interactions."""
    out = pd.DataFrame(index=X.index)
    ab = pd.cut(X["amt"], AMT_EDGES, labels=False)

    for k in range(len(AMT_EDGES) - 1):
        out[f"amt_bin{k}"] = (ab == k).astype(float)

    out["night"] = X["night"].astype(float)

    cat = pd.Series(
        pd.Categorical(X["category"].astype(str), categories=cats),
        index=X.index
    )
    out = out.join(pd.get_dummies(cat, prefix="cat", dtype=float))

    if level >= 2:
        for c in HIST_LOG:
            out[c] = np.log1p(X[c])

        for c in HIST_RATIO:
            out[c] = np.log1p(X[c].clip(0, 100))

        out["amt_z_card"] = X["amt_z_card"].clip(-5, 20)

        for c in HIST_SHARE + HIST_FLAG + ["dist_km"]:
            out[c] = X[c].astype(float)

    if level >= 3:
        for k in range(len(AMT_EDGES) - 1):
            out[f"night_x_amt_bin{k}"] = out["night"] * out[f"amt_bin{k}"]

    return out


from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

def make_logit(C=1.0):
    return Pipeline([
        ("imp", SimpleImputer(strategy="median", add_indicator=True)),
        ("sc", StandardScaler()),
        ("lr", LogisticRegression(C=C, max_iter=3000))
    ])

