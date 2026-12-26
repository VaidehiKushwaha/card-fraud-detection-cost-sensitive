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