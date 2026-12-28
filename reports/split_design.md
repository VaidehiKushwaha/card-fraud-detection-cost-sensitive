# Time-Based Split Design

## 1. Split Windows

The dataset is divided chronologically into six windows to prevent future information from entering model development.

| Window | Date range | Purpose |
|---|---|---|
| Warm-up | 1 Jan – 30 Jan 2019 | Historical transactions only |
| Fit | 31 Jan 2019 – 29 Feb 2020 | Model training and exploratory analysis |
| Gap A | 1 Mar – 30 Mar 2020 | Label-maturity period; history only |
| Validation | 31 Mar – 21 May 2020 | Model selection, calibration and threshold selection |
| Gap B | 22 May – 20 Jun 2020 | Label-maturity period; history only |
| Test | 21 Jun – 31 Dec 2020 | Final evaluation |

## 2. Label-Maturity Assumption

A 30-day label-maturity period is assumed. Fraud labels are treated as reliable only after this period.

Transactions in the gap windows remain available as historical information for constructing features, but their labels are excluded from model fitting.

The fit-to-validation gap is 31 days, and the validation-to-test gap is approximately 30.51 days.

## 3. Test-Set Restrictions

1. Test labels will not be used for exploratory analysis, feature design, model tuning, calibration or threshold selection.
2. Features for each test transaction will use only information available from earlier transactions. Merchant-risk features will use only labels that have matured by the transaction time, including mature labels from earlier transactions in the test period.
3. The overall test fraud rate of 0.386% was observed during the initial data audit before the split design. This is disclosed as prior knowledge.
4. Imbalance experiments using cross-validation will use time-ordered folds within the fit window, with earlier periods used for training and later periods for validation. Random cross-validation will not be used.

## 4. Evaluation Strategy

Models and settings will be selected using the fit and validation windows. The final model will then be refitted using eligible mature labels from the fit and validation periods and evaluated once on the untouched test window.

The test window is reserved for final performance, cost and operational evaluation.
