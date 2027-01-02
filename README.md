# card-fr# Cost-Sensitive Card Fraud Detection

## Business problem
Decide, within milliseconds, whether to approve or block each card transaction so that total cost (fraud losses plus the cost of declining genuine customers) is minimized.

## Headline result
(To be added at the end of the project)

## Data
Simulated card transactions generated with the Sparkov generator
(Kaggle: "Credit Card Transactions Fraud Detection Dataset", Kartik Shenoy).
Place `fraudTrain.csv` and `fraudTest.csv` in `data/raw/`.
Synthetic data: fraud patterns are simpler than in real portfolios.

## Approach
1. Problem definition and data audit
2. Time-based split with a label-maturity gap
3. Leakage-free velocity, behavior, merchant and geography features
4. Baselines, imbalance experiment, LightGBM, Isolation Forest
5. Amount-dependent cost-based threshold with alert-capacity constraint
6. Single final evaluation, SHAP explanations, monitoring plan

## How to run
conda activate credit-risk
pip install -r requirements.txt

## Status
In progress

## Problem Definition

### 1. Business Question

A card issuer must decide whether to approve or block a card transaction as soon as it is initiated. Approving a fraudulent transaction can result in financial losses, while blocking a genuine transaction can inconvenience customers and potentially affect their trust and usage of the card. The objective is to identify transactions that should be blocked in order to minimise the total expected cost, while operating within a limited fraud-investigation capacity.

### 2. What This Project Delivers

The project aims to develop:

1. A predictive model that estimates the probability of fraud for each transaction, with probabilities calibrated to reflect actual fraud risk.
2. A cost-based decision rule that uses an amount-dependent threshold to determine whether a transaction should be blocked.
3. A comparison of the proposed approach against simpler decision strategies, evaluating their financial impact, fraud detection performance, and effect on genuine customers.

### 3. Target Definition

The unit of analysis is an individual card transaction. The target variable is `is_fraud`, where:

- `1` represents a fraudulent transaction.
- `0` represents a genuine transaction.

The observed fraud rate is 0.579% in the training data and 0.386% in the test data. This difference indicates a change in the fraud base rate between the two periods, which will be investigated during the data audit.

The dataset provides an immediate fraud label for every transaction. In a real payment environment, however, fraud is generally confirmed later through customer disputes, chargebacks, or investigations. Labels may therefore take days or weeks to become available, leaving recent transactions temporarily unlabelled.

### 4. Decision Point

The decision is made at the moment a transaction arrives, before it is approved or blocked.

At this point, the model can use:

- Information available in the current transaction, such as amount, merchant, category, timestamp, and transaction location.
- Historical information from the cardholder and merchant, provided it was available before the current transaction.

The model must not use information generated after the transaction being evaluated.

### 5. No-Future-Information Rule

Every model feature must be calculated using information that would genuinely have been available at the transaction's decision time. Rolling transaction counts, spending averages, customer behaviour patterns, and merchant fraud rates must therefore be based only on eligible historical information.

For example, a card's transaction count over the previous 24 hours must exclude transactions occurring after the transaction being evaluated. Similarly, merchant fraud rates must use only fraud labels that would already have matured by that point.

This restriction is essential to prevent data leakage and ensure that the model's evaluation reflects a realistic transaction-screening environment.

### 6. Label Delay and the 30-Day Gap

This project assumes a 30-day label-maturity period. A fraud label is treated as reliable only after 30 days have passed since the transaction.

Accordingly:

- Training observations must be at least 30 days older than the first transaction in the period being predicted.
- Merchant fraud-rate features must use only transactions whose labels would have been available at the decision time.
- A 30-day gap will be maintained between training, validation, and test periods.

Transactions within these gaps are not discarded entirely. Their occurrence can still contribute to historical behavioural features, but their fraud labels cannot be treated as mature training information.

### 7. Decision and Review Capacity

Transactions identified as potentially fraudulent may be blocked or referred for additional verification or investigation. However, fraud operations teams have limited capacity to review alerts.

For this project, the initial illustrative review capacity is set at 1% of daily transaction volume, equivalent to approximately 29 alerts per day during the test period. Sensitivity will also be evaluated at capacities of 0.25%, 0.5%, and 2%.

The final decision strategy must therefore balance fraud prevention, the cost of declining genuine transactions, and the operational limit on the number of alerts that can be handled.

## Costs and Decision Framework

The cost of a fraud decision is not the same for every transaction. Approving a fraudulent transaction can result in a financial loss, while declining a genuine transaction creates customer friction and potential lost business. The decision framework therefore considers both the probability of fraud and the transaction amount.

### Cost Assumptions

The following costs are illustrative assumptions used to develop the decision strategy:

| Cost component | Assumption | Rationale |
|---|---:|---|
| Cost of a missed fraud (`C_FN`) | Transaction amount + 25 | Represents the transaction loss along with a fixed handling and chargeback fee. |
| Cost of a false decline (`C_FD`) | 10 | Represents potential lost business, customer inconvenience, and attrition risk. |
| Cost of reviewing an alert (`C_REV`) | 3 | Represents the estimated investigator cost per alert and is used in the capacity analysis. |

### Amount-Dependent Blocking Threshold

Let (p) represent the model's estimated probability that a transaction is fraudulent.

The expected cost of approving a transaction is:

Cost(Approve) = p * (Amount+25)

The expected cost of blocking a transaction is:

Cost(Block) = (1-p) * 10

A transaction should be blocked when the expected cost of approving it exceeds the expected cost of blocking it:

p * (Amount+25) > (1-p) * 10

Rearranging gives the amount-dependent decision threshold:

p > 10 ÷ (10+Amount+25)

This means that the probability required to justify blocking a transaction decreases as its amount increases.

| Transaction amount | Blocking threshold |
|---:|---:|
| 20 | 18.2% |
| 100 | 7.4% |
| 500 | 1.9% |
| 2,000 | 0.5% |

For example, a transaction worth 2,000 may justify blocking even at a fraud probability of approximately 0.5%, whereas a transaction worth 20 requires a much higher probability of approximately 18.2%.

### Limitations of the Cost Assumptions

These values are illustrative rather than estimates of actual issuer costs. In particular, the cost of declining a genuine transaction is difficult to quantify because customer dissatisfaction, lost spending, and long-term attrition may not be immediately observable. This assumption will therefore be varied between approximately 5 and 50 in the economic sensitivity analysis in Step 8.

The decision rule also depends on reliable probability estimates. If a model systematically underestimates fraud risk, the resulting decisions may approve transactions that should have been blocked. Probability calibration is therefore essential for translating model predictions into economically meaningful decisions.

## Success Criteria

The project will be evaluated on predictive performance as well as its ability to make economically meaningful fraud decisions. The following criteria are defined before model development to ensure that the final evaluation is objective and that the decision strategy is assessed against consistent benchmarks.

| Criterion | Measurement | Requirement |
|---|---|---|
| Ranking quality | PR-AUC on the locked test set | Far above the no-skill baseline (approximately 0.004, equal to the fraud rate) and above every simpler baseline. |
| Business ranking | Recall at 1% alert capacity | Report with a 95% confidence interval and must outperform the rule-based baseline. |
| Probability reliability | Calibration gap and calibration slope on test data | Mean predicted versus actual fraud rate within a factor of approximately 1.3; calibration slope between 0.8 and 1.2. |
| Business value | Total expected cost per 100,000 transactions | The amount-dependent threshold must outperform the fixed-threshold approach, with a bootstrap confidence interval that excludes zero. Comparisons will include approve-all and a rules-based baseline. |
| Stability | Population Stability Index (PSI) of the score and key features between train and test | Below the 0.10 warning level, with the observed fraud-rate shift investigated and explained. |
| Fairness and privacy | Performance comparison across customer groups | Report group-level performance gaps, including false declines and missed fraud, in Step 9. |

### Expected Performance and Data Limitations

The dataset is simulated, so its fraud patterns are likely to be cleaner and more predictable than those found in real-world transaction portfolios. Consequently, model performance may appear unusually strong, and a PR-AUC above 0.9 is plausible.

Such performance should not automatically be interpreted as evidence of data leakage. Leakage must instead be assessed by checking whether every feature uses only information available at the transaction's decision time.

Results obtained from this dataset should therefore be interpreted as evidence of the modelling and decision-making approach, not as an indication of the performance that would necessarily be achieved on a real card portfolio.

## Fairness and Privacy

The dataset contains personal and demographic information, including names, addresses, date of birth, gender, and occupation. These variables will not be used as model inputs.

Names and addresses are personal identifiers, while gender and date of birth are sensitive attributes in many jurisdictions. Occupation may act as a proxy for socio-economic status and is therefore excluded from prediction.

The card number (`cc_num`) will be used only as an anonymous grouping key to construct historical transaction behaviour. It will never be provided to the model as a numerical feature. Customer home coordinates will be used only to calculate the distance between the cardholder's home location and the merchant.

Fairness will be assessed by comparing model performance across gender and age groups. These attributes will be used exclusively for evaluation, not prediction. Particular attention will be given to differences in false-decline rates and missed-fraud rates across groups.

The objective is to ensure that reducing fraud losses does not create disproportionately high friction or harm for particular customer groups.

## Assumptions and Limitations

### Assumptions

The project uses the following assumptions to establish a consistent framework for model development and economic evaluation:

- The cost of a missed fraud includes the full transaction amount plus a fixed fee of 25.
- The cost of declining a genuine transaction is assumed to be 10 per incident.
- The cost of reviewing an alert is assumed to be 3 per alert.
- The initial daily alert capacity is set at 1% of transaction volume.
- Fraud labels are assumed to become reliable 30 days after the transaction.
- A blocked transaction generates no revenue.
- Each blocked genuine transaction creates the same customer friction, regardless of the customer's value.

These assumptions are illustrative and will be examined through sensitivity analysis where appropriate.

### Limitations

- **Synthetic data:** The dataset is generated using a simulator. Real-world fraud is more complex, adaptive, and less predictable than simulated fraud patterns.
- **Limited customer population:** The dataset contains approximately 1,000 cardholders. This relatively small population may lead to overly optimistic estimates of how well customer-level behavioural patterns generalise.
- **No observed label delay:** Every transaction in the dataset has an immediate fraud label. The 30-day label-maturity period is therefore imposed by the project design rather than observed directly.
- **Limited transaction information:** The dataset does not contain device identifiers, IP addresses, or chip/PIN information, which are important inputs in real fraud detection systems.
- **Fraud-rate shift:** The fraud rate changes from 0.579% in training to 0.386% in testing, indicating a difference in the underlying fraud prevalence that needs investigation.
- **Simplified review process:** A fixed review cost is assumed, without modelling differences in investigator accuracy or review outcomes.
- **No feedback loop:** In a real system, blocking a transaction prevents its actual outcome from being observed. This creates a feedback problem because the system may not learn whether a blocked transaction was genuinely fraudulent.

These limitations should be considered when interpreting model performance and the economic value of the proposed decision strategy.

## Features

The project uses 28 leakage-free features across four groups:

- **Transaction-level:** transaction amount, time, category, and geographic distance.
- **Velocity:** rolling transaction counts and spending amounts over 1-hour, 24-hour, and 7-day windows.
- **Card behaviour:** deviations from historical spending patterns, category usage, merchant familiarity, and transaction timing.
- **Counterparty risk:** smoothed merchant- and category-level historical fraud rates.

Historical features use only information available at the transaction time. Fraud labels are subject to a 30-day maturity lag to prevent future label information from entering model features.

Feature definitions, expected relationships, leakage tests, and stability observations are documented in `reports/feature_dictionary.md`.

## Step 6 findings
**Decision: no imbalance treatment (M0).** Ranking: M0 achieved mean PR-AUC of 0.977; no alternative outperformed it consistently across all three time-ordered folds. Class weighting, 2:1 undersampling and SMOTE lost between 0.001 and 0.020 in PR-AUC in every fold. Probability honesty: M0's predicted-to-actual fraud-rate ratio was 0.95, with a calibration slope of 0.93 on the later windows. Raw class weighting by 100 produced a slope of 0.78, while 2:1 undersampling predicted 2.4 times the actual fraud rate. Corrected undersampling probabilities were reasonably calibrated, but this did not translate into consistent ranking improvements. SMOTE with odds correction had a cost of $7,204 per 100,000 transactions, compared with $4,480 for M0. The experiment therefore retains the original class distribution. Caution: these results use three folds and one model family; odds correction was accurate for undersampling, over-corrected for class weighting and under-corrected for SMOTE.


## Step 7: Model Selection, Calibration & Validation

### 1. Model Development and Tuning

Four approaches were evaluated using chronological rolling-origin validation:

- **LightGBM:** Tuned 13 hyperparameter configurations using three rolling-origin folds. The final configuration was selected using mean PR-AUC, with model simplicity used to break near-ties.
- **Random Forest:** Compared two minimum leaf sizes (10 and 40).
- **Isolation Forest:** Evaluated as an unsupervised anomaly-detection benchmark.
- **Logistic Regression:** Retained as a supervised linear baseline.

The selected LightGBM configuration was:

| Parameter | Value |
|---|---:|
| `num_leaves` | 31 |
| `min_child_samples` | 100 |
| `learning_rate` | 0.06 |
| `n_estimators` | 200 |
| `colsample_bytree` | 0.8 |
| `reg_lambda` | 5.0 |

The selected configuration achieved a mean rolling-fold PR-AUC of 0.9771. Although another configuration achieved 0.9800, the selected model was simpler and within the pre-defined 0.003 tolerance of the best result.

### 2. Model Comparison

Models were evaluated on the validation set using PR-AUC, ROC-AUC, fraud recall and fraud-dollar recall at fixed alert-volume thresholds.

| Model | PR-AUC | ROC-AUC | Recall @ 1% | Dollar Recall @ 1% |
|---|---:|---:|---:|---:|
| Tuned LightGBM (G1) | 0.988 | 1.000 | 99.1% | 99.9% |
| Random Forest | 0.964 | 0.998 | 97.6% | 99.8% |
| Logistic Regression (L2) | 0.903 | 0.997 | 91.6% | 96.0% |
| Isolation Forest | 0.403 | 0.974 | 58.7% | 85.7% |

LightGBM achieved the strongest validation performance. Isolation Forest performed substantially better than the fraud prevalence baseline of approximately 0.006, but remained weaker than supervised models.

### 3. Matched-Volume Business Comparison

The champion was also compared with the R4 rule baseline at approximately 1.7% alert volume.

| Approach | Fraud Recall | Fraud-Dollar Recall |
|---|---:|---:|
| Tuned LightGBM | 99.6% | 100.0% |
| R4 rule baseline | 71.4% | 95.9% |

On the validation set containing 702 fraud transactions, LightGBM detected approximately 699, compared with approximately 501 detected by R4. This demonstrates the value of combining transaction characteristics and behavioural features rather than relying solely on fixed rules.

### 4. Statistical Validation

A paired bootstrap by card, using 300 resamples, was performed to assess whether the champion's improvement over competing models was meaningful.

- LightGBM validation PR-AUC: **0.988**, with a 95% bootstrap interval of **[0.979, 0.994]**.
- PR-AUC improvement over Random Forest: **+0.024**, with a 95% paired interval of **[+0.014, +0.036]**.
- Recall improvement over Random Forest at 1% alert volume: **+0.016**.

The paired interval for PR-AUC improvement was entirely above zero, supporting LightGBM's selection under the pre-defined model-selection protocol.

### 5. Probability Calibration

Calibration was fitted on the first half of validation (V1) and evaluated on the second half (V2). Raw probabilities, shift-only calibration and Platt scaling were compared.

| Model | Calibration Map | Predicted / Actual | Calibration Slope |
|---|---|---:|---:|
| LightGBM | Raw | 0.9985 | 1.2179 |
| LightGBM | Shift-only | 1.0102 | 1.2179 |
| LightGBM | Platt | 1.0137 | 1.0740 |
| Random Forest | Raw | 0.9486 | 1.7684 |
| Logistic Regression | Raw | 0.9746 | 1.1047 |

The pre-defined acceptable range for both predicted/actual ratio and calibration slope was 0.8–1.25. LightGBM's raw probabilities satisfied both conditions, so raw probabilities were retained as the simplest acceptable calibration option.

The reliability analysis showed strong separation at the high-risk end: transactions in the 60–100% predicted-risk band had an observed fraud rate of 97.77%. Middle-risk bands contained relatively few observations, so their observed rates require cautious interpretation.

### 6. Feature Ablation and Stability

Three features excluded from the CORE set were reintroduced individually and together to test their incremental value.

| Feature Set | PR-AUC | Gain vs CORE | 95% Paired Interval |
|---|---:|---:|---:|
| CORE | 0.9878 | 0.0000 | [0.0000, 0.0000] |
| CORE + `cat_risk` | 0.9875 | -0.0003 | [-0.0015, 0.0008] |
| CORE + `merch_risk` | 0.9866 | -0.0013 | [-0.0029, approximately 0] |
| CORE + `card_hist_n` | 0.9865 | -0.0014 | [-0.0031, approximately 0] |
| FULL | 0.9870 | -0.0009 | [-0.0023, 0.0001] |

None of the additional feature sets demonstrated a convincing improvement over CORE. They also raised stability concerns:

- `cat_risk`: PSI 0.83.
- `merch_risk`: PSI 0.28.
- `card_hist_n`: associated with early-period and card-history effects.

The original **25-feature CORE set** was therefore retained.

### 7. Champion Diagnostics

**Fraud starters vs. followers**

LightGBM achieved 98.7% recall on fraud starters and 99.2% on followers at the 1% alert threshold. This indicates that its performance was not driven solely by detecting subsequent transactions in an existing fraud burst.

**Feature importance**

The leading gain-based features were transaction amount (`log_amt` and `amt`), 24-hour spending (`sum_24h`), night-time activity and transaction category. The two amount representations together accounted for approximately 39.5% of total gain importance, while `sum_24h` contributed 26.1%.

**Overfitting diagnostic**

| Model | Fit PR-AUC | Validation PR-AUC | Gap |
|---|---:|---:|---:|
| LightGBM | 0.9939 | 0.9878 | 0.0060 |
| Random Forest | 0.9622 | 0.9639 | -0.0017 |

LightGBM showed a small fit-to-validation performance gap, with no strong evidence of material overfitting from this diagnostic.

### 8. Final Model Selection

**Tuned LightGBM with the 25-feature CORE set was selected as the champion model.**

The selection was supported by its superior validation PR-AUC, high fraud and fraud-dollar recall at constrained alert volumes, statistically positive improvement over Random Forest, acceptable raw probability calibration and consistent performance across fraud starters and followers.

**Limitations:** These are validation results from a synthetic transaction dataset, and validation was used for model selection. The simulator contains relatively simple, rule-like fraud patterns, so the high performance should not be interpreted as expected performance on a real card portfolio. In addition, velocity features may partly capture fraud bursts that a live system would truncate after an earlier transaction is detected and blocked. The next stage evaluates cost-sensitive thresholds, alert capacity and this operational effect before final test evaluation.

### Step 8 Cost-sensitive operating policy and validation

The selected operating policy is **P5: an amount-dependent break-even rule using raw probabilities from the G1 CORE LightGBM model**. On V2, P5 achieved a cost of 2,413 per 100,000 transactions, compared with 5,155 for the tuned fixed-threshold policy P4 and 32,550 for the R4 rule. P5 stopped approximately 99.96% of fraud dollars while declining 119 genuine transactions over 26 days (4.58 per day), compared with 723 genuine declines under R4. However, the paired card-bootstrap interval for P5 versus P4 crossed zero, so the observed G1 improvement over P4 is not statistically conclusive. The amount-dependent rule also produced mixed results across weaker models: it was substantially better than P4 for L2, but slightly worse for GW.

Under the 1% alert-capacity setting, ranking by net benefit produced a G1 cost of 2,413 per 100,000 transactions, versus 4,903 when ranking by fraud probability—a reduction of approximately 50.8%. The net-benefit policy generated an average of 20.54 alerts per day, with a maximum of 39, compared with 27.42 alerts per day and a maximum of 45 under probability ranking. The freeze policy was not adopted: the selected one-hour freeze increased G1 cost by 201.5 per 100,000 transactions on V2, with a paired 95% interval of [100.1, 316.8].

Sensitivity analysis showed the largest regret for L2 under a false-decline cost of 100 and missed-fraud fee of zero (24,668.1), followed by G1 (11,451.5). This demonstrates that policy comparisons depend materially on the assumed cost inputs and those inputs require business validation. All costs are illustrative rather than observed bank economics. V1 was used for tuning and model selection, while V2 provided the forward validation comparison; therefore, results are not an independent final test. The synthetic dataset is also unusually predictable, limiting real-world generalisation. Finally, the freeze replay assumes attempted transactions are logged during the freeze, an operational assumption that must be verified before deployment.

