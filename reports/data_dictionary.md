# Data Dictionary and Leakage Assessment

This document describes the available transaction fields, whether they would be known at the time a transaction decision is made, and how each field will be treated during modelling.

## Data Dictionary

| Column | Known at decision time? | Used as | Notes |
|---|---|---|---|
| `trans_dt` | Yes | Time features, ordering | Parsed from the text column. |
| `cc_num` | Yes | Key only | Never used as a numerical feature. |
| `merchant` | Yes | Key for merchant history | Used to construct historical merchant-level features. |
| `category` | Yes | Feature | Represents the type of merchant. |
| `amt` | Yes | Feature and cost driver | Transaction amount. |
| `lat`, `long`, `merch_lat`, `merch_long` | Yes | Distance features | Home location assumed fixed. |
| `city_pop` | Yes | Candidate feature (review in Step 4) | Potential proxy risk. |
| `first`, `last`, `street`, `city`, `state`, `zip` | Yes | Excluded | Personal identifiers. |
| `gender`, `dob`, `job` | Yes | Excluded; measurement only | Sensitive or proxy variables. |
| `trans_num` | Yes | ID only | Used for duplicate checks. |
| `unix_time` | Yes | Duplicate of `trans_dt` | Drop. |
| `is_fraud` | No (arrives after a delay) | Target | Never used as a feature. |

## Leakage Watch-List

The following features require particular care during feature engineering to ensure that no future information enters the model:

1. **Rolling counts and sums:** Must include only transactions that occurred strictly before the transaction being evaluated.
2. **Customer average spend:** Must be calculated using the customer's earlier transactions only.
3. **Merchant fraud rate:** Must use only historical transactions whose fraud labels have matured, meaning transactions older than 30 days.
4. **Distance to the previous transaction:** Must use the previous transaction only, not a future transaction.
5. **First-ever transaction of a card or merchant:** When no historical information exists, retain the missing value as a feature rather than filling it with zero.

These restrictions ensure that all model features reflect information that would genuinely have been available when the transaction decision was made.