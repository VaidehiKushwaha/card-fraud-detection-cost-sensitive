# Validation Plan

## Objective

This document defines the criteria that will be used to evaluate the fraud detection models and the final decision strategy. These criteria are established before model development to ensure that model selection and economic evaluation are based on predefined requirements.

## Success Criteria

| Criterion | Measurement | Requirement |
|---|---|---|
| Ranking quality | PR-AUC on the locked test set | Far above the no-skill baseline (approximately 0.004, equal to the fraud rate) and above every simpler baseline. |
| Business ranking | Recall at 1% alert capacity | Report with a 95% confidence interval and must outperform the rule-based baseline. |
| Honest probabilities | Calibration gap and slope on test | Mean predicted versus actual fraud rate within a factor of approximately 1.3; slope between 0.8 and 1.2. |
| Business value | Total expected cost per 100,000 transactions | The amount-dependent threshold must beat the fixed threshold, with a bootstrap confidence interval that excludes zero. Compare against approve-all and a rules-based baseline. |
| Stability | PSI of the score and key features between train and test | Below 0.10 warning level, with the fraud-rate shift explained. |
| Fairness and privacy | Performance comparison across customer groups | Report group-level performance gaps in Step 9. |

## Evaluation Principles

- The test set will remain locked until final evaluation.
- Model performance will be assessed using metrics appropriate for highly imbalanced classification.
- Probability calibration will be evaluated before applying cost-based decision thresholds.
- Business value will be measured using expected costs rather than classification accuracy alone.
- The amount-dependent decision rule will be compared with simpler alternatives.
- Fairness will be assessed across customer groups using attributes excluded from model prediction.
- All results will be interpreted in the context of the dataset's synthetic nature and stated assumptions.


# Validation Plan — Cost-Sensitive Card Fraud Detection

## 1. Data usage

- **Fit set:** Used to train models.
- **Validation set:** Used to compare models and select the modelling approach.
- **Test set:** Locked until Step 9. No test labels or test performance will be used during model development.

## 2. Primary evaluation metric

**PR-AUC (Average Precision)** is the primary ranking metric because fraud is a highly imbalanced target.

Results will also be reported as a multiple of the validation fraud rate (0.5984%) to show improvement over random ranking.

## 3. Business evaluation metrics

Models will be evaluated under daily alert-capacity constraints:

- 0.5% of daily transactions
- 1% of daily transactions (**primary operating capacity**)
- 2% of daily transactions

For each capacity, report:
- Fraud recall
- Dollar recall (share of total fraud value captured)
- Precision

Also report total expected cost per 100,000 transactions, using:
- Missed fraud cost = transaction amount + 25
- False-decline cost = 10

Secondary metrics: ROC-AUC, recall at 50% precision, and recall at 30% precision.

## 4. Feature sets

- **FULL:** 28 features.
- **CORE:** 25 features, excluding `cat_risk`, `merch_risk`, and `card_hist_n`.

CORE is the primary modelling feature set. The excluded features will be examined separately because merchant risk showed limited persistence beyond category (Spearman correlation 0.028), merchant and category risk showed validation drift (PSI approximately 0.277 and 0.825), and card history count may capture card-volume or dataset-timing effects.

## 5. Modelling approach

Step 5 will establish unweighted baselines using:
- Human-readable transaction rules
- Logistic regression with progressively richer feature sets
- A preliminary LightGBM model

No class weights or resampling will be used in this step. Their effects will be examined later.

## 6. Uncertainty estimation

Use 200 bootstrap resamples, sampling whole cards rather than individual transactions, to preserve within-card transaction dependence.

A model improvement will be treated as statistically supported when the paired 95% bootstrap confidence interval for its PR-AUC difference is entirely above zero.

## 7. Base-rate considerations

The validation fraud rate is 0.5984%, while the locked test period's audited fraud rate is 0.386%.

Because precision depends on fraud prevalence, validation precision may not carry over directly to the test period. PR-AUC will therefore be compared relative to the validation base rate, while recall and dollar recall will also be reported.


## Step 6 protocol (written before running)

Arms: M0 nothing; M1a/M1b class weight 10/100; M2a/M2b undersample genuine to 20:1 and 2:1; M2c = M2a on imputed data (control for SMOTE); M3 = undersample 20:1 then SMOTE to 2:1.

Model: same LightGBM settings in every arm; CORE features; rolling-origin folds on the fit window only.

Measured per fold: PR-AUC, recall at 1% daily capacity (ranking); mean predicted / actual fraud rate, Brier score, calibration slope (probability honesty); cost per 100k under the Step 1 amount-dependent rule (block if p > 10/(10+amt+25)), using raw probabilities and probabilities corrected by the known training-odds factor.

DEFAULT = M0 (do nothing). An arm replaces the default only if (a) its PR-AUC AND recall@1% beat M0 in all 3 folds by more than the fold-to-fold range, and (b) its corrected-probability cost is no worse than M0's. Any arm used must be paired with the stated probability correction.

## Step 7 protocol (written before running)

Candidates: G1 tuned LightGBM (CORE), RF random forest (CORE), IF Isolation Forest (unsupervised), baselines L2 logistic and R4 rule. Tuning: rolling-origin folds on the fit window only (as Step 6).

Selection among 13 LightGBM settings: best mean PR-AUC; among settings within 0.003 of the best, take the smallest (num_leaves × n_estimators).

Comparison: validation, fixed score thresholds at 0.5%, 1% and 1.7% of volume (1.7% = R4's volume), cluster bootstrap by card (300 resamples), paired.

Champion = G1 unless RF's paired PR-AUC gain interval is above 0 AND its recall@1% gain is positive.

Calibration: map fitted on V1 (first half of validation), checked on V2. Prefer the simplest map (raw, then shift-only, then Platt) that brings V2 predicted/actual into 0.8 to 1.25 and slope into 0.8 to 1.25.

Ablation: cat_risk, merch_risk, card_hist_n are re-added one at a time. A feature enters only if the paired PR-AUC gain interval is above 0 AND its fit-vs-validation PSI is below 0.10 AND it does not act as a clock or card fingerprint. Default: stay out.


## Step 8 protocol (written before running)

Costs (illustrative): missed fraud = amount + 25; false block = 10; review cost 0 in the base case.
Models: G1 (champion), GW (same LightGBM without velocity features), L2 logistic. Probabilities use the
calibration map chosen by the Step 7 rule (simplest of raw, shift, Platt that passes the 0.8-1.25 bands).
Halves: V1 tunes, V2 evaluates; then swapped as a robustness check.

Policies: P0 approve all; P1 rule R4; P2 fixed threshold 0.5; P3 fixed threshold = break-even of the
average fraud amount; P4 fixed threshold tuned on V1; P5 amount-dependent break-even (no tuning).

Primary metric: realized cost per 100,000 transactions on V2, paired bootstrap by card (300 resamples).
Adoption: P5 is the default operating rule because it is derived from costs, needs no tuning and adapts to
amount. We report whether it beats P4 with an interval above/below 0; if not, we report a tie.

Capacity: caps of 0.25%, 0.5%, 1%, 2% of volume; the flag threshold is set on V1 and applied to V2.
Policies compared under a cap: rank by probability vs rank by net benefit. Primary cap = 1%.

Freeze: H in {0, 1, 6, 24, 72} hours, chosen on V1 by lowest net cost; adopted only if its V2
gain is positive with a paired 95% interval above 0 (false-block cost during a freeze = 10).

Sensitivity: false-block cost {5,10,25,50,100} x fee {0,25,100}; odds multiplier {0.5..2};
regret of a rule built on stale (base) costs.

