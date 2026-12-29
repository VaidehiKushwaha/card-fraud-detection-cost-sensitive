# Feature Dictionary

## Overview

The feature set contains 28 features across four groups: transaction-level, velocity, card-behaviour, and counterparty-risk features.

Features are calculated using transaction history available at the time of each transaction. Future transactions and immature fraud labels are excluded from historical calculations.

## 1. Transaction-level features

| Feature | Description | Expected relationship with fraud |
|---|---|---|
| `amt` | Transaction amount | Higher amounts may indicate higher fraud risk. |
| `log_amt` | Log-transformed transaction amount | Expected to capture amount-related risk while reducing skew. |
| `hour` | Hour of transaction | Fraud activity may vary by time of day. |
| `night` | Indicator for transactions between 22:00 and 03:59 | Expected to capture higher overnight fraud activity. |
| `dow` | Day of the week | May capture differences in transaction patterns across days. |
| `category` | Merchant transaction category | Fraud risk may differ across categories. |
| `dist_km` | Distance between cardholder and merchant coordinates | Greater distance may indicate unusual activity, although the initial EDA found little standalone signal. |

## 2. Transaction velocity features

These features measure recent transaction frequency and spending activity using only previous transactions.

| Feature | Description | Expected relationship with fraud |
|---|---|---|
| `cnt_1h` | Number of previous transactions in the last hour | Higher activity may indicate a transaction burst. |
| `sum_1h` | Total previous transaction amount in the last hour | Higher recent spending may indicate unusual activity. |
| `cnt_24h` | Number of previous transactions in the last 24 hours | Higher frequency may indicate rapid card usage. |
| `sum_24h` | Total previous transaction amount in the last 24 hours | Higher recent spending may indicate elevated risk. |
| `cnt_7d` | Number of previous transactions in the last seven days | Captures recent transaction frequency. |
| `sum_7d` | Total previous transaction amount in the last seven days | Captures recent spending intensity. |
| `cnt_small_24h` | Number of previous transactions of $25 or less in the last 24 hours | May capture repeated small transactions before larger fraudulent spending. |
| `amt_ratio_7d` | Current amount relative to the card's previous seven-day average transaction amount | A higher ratio may indicate unusual spending. |
| `min_since_prev` | Minutes since the card's previous transaction | A shorter gap may indicate rapid or unusual activity. |

## 3. Card-behaviour features

These features compare the current transaction with the card's historical behaviour.

| Feature | Description | Expected relationship with fraud |
|---|---|---|
| `amt_ratio_card` | Current amount relative to the card's previous average transaction amount | A higher ratio may indicate a deviation from normal spending. |
| `amt_z_card` | Standardised deviation of the current amount from the card's historical amount distribution | A larger positive deviation may indicate unusual spending. |
| `card_hist_n` | Number of previous transactions observed for the card | Captures the amount of available card history. |
| `first_txn` | Indicator for a card's first observed transaction | A transaction without prior card history may carry additional uncertainty. |
| `amt_ratio_card_cat` | Current amount relative to the card's historical average amount in the same category | A higher ratio may indicate unusual category-specific spending. |
| `card_cat_share` | Historical share of the card's transactions in the current category | A low share may indicate an unfamiliar spending category. |
| `cat_first_time` | Indicator that the card has not previously used the current category | First-time category usage may indicate unusual behaviour. |
| `merch_first_time` | Indicator that the card has not previously used the current merchant | First-time merchant usage may indicate unfamiliar activity. |
| `hour_share_card` | Historical share of the card's transactions occurring in the current hour | A low share may indicate unusual transaction timing. |
| `night_share_card` | Historical share of the card's transactions occurring during night hours | Captures the card's historical overnight activity pattern. |

## 4. Counterparty-risk features

| Feature | Description | Expected relationship with fraud |
|---|---|---|
| `merch_risk` | Smoothed historical fraud rate associated with the merchant, calculated using mature labels | Higher historical fraud risk may indicate a riskier merchant. |
| `cat_risk` | Smoothed historical fraud rate associated with the transaction category, calculated using mature labels | Higher category-level fraud risk may indicate greater transaction risk. |

## 5. Features not used as model predictors

The following fields are retained for identification, grouping, auditing, or split management, but are not used as predictive features:

- `trans_num`: transaction identifier.
- `trans_dt`: authoritative transaction timestamp.
- `cc_num`: card identifier, used for historical grouping.
- `merchant`: merchant identifier used to construct merchant-risk and first-time features.
- `split`: identifies the warmup, fit, validation, gap, or test window.
- `is_fraud`: target variable; unavailable for the test period during feature construction.
- `unix_time`: excluded because it contains a systematic timestamp offset.
- Personal attributes such as name, gender, date of birth, job, street, city, state, and ZIP code are excluded from model predictors.

## 6. Leakage prevention and validation

Feature construction was tested to ensure that future transactions do not affect historical features.

- Removing future rows did not change features for earlier transactions.
- Merchant and category risk remained unchanged before the 30-day label-maturity boundary and changed only when later mature labels became available.
- Five sampled transactions were checked against brute-force calculations for rolling counts, rolling amounts, card amount ratios, and merchant risk. All checks matched.
- Features requiring transaction history contain missing values when sufficient prior history is unavailable. These missing values are expected and are not automatically treated as data errors.

## 7. Initial feature diagnostics

Single-feature PR-AUC results showed that recent spending and transaction amount were among the strongest individual signals:

- `sum_24h`: 0.2158
- `sum_1h`: 0.2037
- `amt`: 0.1828
- `amt_ratio_card`: 0.1388
- `amt_z_card`: 0.1245

The fit fraud-rate baseline was approximately 0.0056. Distance and day-of-week features were close to this baseline.

Only 10.5% of fraud transactions started a burst; most had at least one preceding transaction. Fraud burst followers showed higher previous 24-hour transaction counts and spending than genuine transactions.

## 8. Stability and redundancy observations

- `cat_risk` showed substantial fit-to-validation drift (PSI 0.8250).
- `merch_risk` also showed meaningful drift (PSI 0.2769).
- `cnt_7d` showed moderate drift (PSI 0.1747).
- Most other examined features had PSI below 0.10.
- Strong correlations exist between some features, particularly `amt` and `log_amt`, and between transaction counts and spending sums.

Correlated features are retained at this stage. Their incremental contribution will be assessed during model development rather than removing them solely based on correlation.

## 9. Limitations

The dataset is synthetically generated, so some observed patterns may reflect simulator behaviour rather than real cardholder behaviour. Merchant coordinates were found to vary substantially across transactions, and distance had little standalone predictive value. Merchant-risk persistence also largely disappeared after adjusting for category-level risk.

These limitations will be considered when interpreting model performance and feature importance.

