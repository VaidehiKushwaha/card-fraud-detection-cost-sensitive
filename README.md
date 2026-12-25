# card-fr# Cost-Sensitive Card Fraud Detection

## Business problem
Decide, within milliseconds, whether to approve or block each card transaction so that
total cost (fraud losses plus the cost of declining genuine customers) is minimized.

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