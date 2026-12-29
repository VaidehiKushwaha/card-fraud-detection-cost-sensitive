# Data Audit Log

## Audit Summary

The audit covered 1,296,675 training transactions and 555,719 test transactions, involving 983 training cards, 693 merchants, and 14 transaction categories. No missing values, invalid transaction amounts, or duplicate transaction IDs were found. The training data was sorted by transaction timestamp, and the merchant prefix was removed.

Key limitations include the synthetic nature of the dataset, a systematic seven-year offset in `unix_time`, fraud amounts capped near 1,376, merchant coordinates that do not represent fixed physical locations, and a lower fraud rate in the test period. The audit also identified short consecutive transaction gaps, timestamp ties, and some customers under 18. These findings will inform leakage prevention, feature engineering, and final evaluation.

## Audit Findings

| Issue                                | Finding                                                                                                                                                                  | Action                                                                                     |
|:-------------------------------------|:-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-------------------------------------------------------------------------------------------|
| Timestamp consistency                | unix_time converts to dates in 2012–2013, while trans_dt correctly records 2019–2020                                                                                     | Use trans_dt as the authoritative timestamp; exclude unix_time from temporal features      |
| Duplicates                           | No duplicate IDs, cross-file overlaps, or identical train rows                                                                                                           | No action                                                                                  |
| Timestamp consistency                | unix_time is consistently offset by seven years in both datasets                                                                                                         | Use trans_dt; exclude unix_time from temporal features                                     |
| Missing values                       | No explicit missing values, empty strings, zero coordinates, or non-positive amounts                                                                                     | No imputation needed                                                                       |
| Timestamp ordering and coverage      | Train initially unsorted; test sorted; one zero-volume day; 16 new cards and no new merchants in test                                                                    | Sorted train by trans_dt; retain findings as temporal coverage limitations                 |
| Fraud rate shift                     | Monthly fraud rate ranges from 0.382% to 1.037%; 762 cards have fraud; top 10% account for 19.3% of fraud; 96% of fraud card-days contain multiple fraud events          | Not adjusted; tracked in Steps 3, 8, 9                                                     |
| Amount distribution and fraud cap    | Fraud represents 4.37% of transaction value; fraud rate rises sharply above 250; no fraud transactions exceed 1,400, while 0.117% of genuine transactions do             | Retain all amounts; document the synthetic cap and test sensitivity in Step 9              |
| Category and merchant audit          | Shopping_net has the highest category fraud rate (1.756%); fraud_ prefix present on all merchant names; 693 merchants with 14 having zero observed fraud                 | Stripped fraud_ prefix; merchant fraud rates require smoothing and historical-only labels  |
| Time-of-day and day-of-week patterns | Fraud rates peak around 22:00–23:00 and remain elevated from 00:00–03:00; weekday rates range from 0.5% to 0.7%                                                          | Retain temporal patterns for feature investigation; validate generalisation in later steps |
| Geography audit                      | Haversine tests passed; home coordinates are fixed per card; merchant coordinates vary substantially; fraud and genuine distance distributions are nearly identical      | Treat distance cautiously; merchant coordinates are not fixed physical locations           |
| Customer attributes                  | Gender, DOB, job, state and city are consistent per card; 13 cards have customers under 18, accounting for 15,568 transactions                                           | Retain records; exclude personal attributes from model predictors                          |
| Transaction time gaps                | 20 same-card timestamp duplicates; 4,093 consecutive transaction gaps under one minute; median gap is 82 minutes for fraud versus 277.5 minutes for genuine transactions | Retain transactions; investigate velocity features while handling timestamp ties carefully |
| First transaction history            | 983 first transactions have no preceding transaction history                                                                                                             | Keep historical features as NaN; use an indicator where specified                          |

## Step 5b: Investigating Strong Baseline Performance

The identity resampling check reproduced G0's original recall@1% of 0.933, confirming consistency in the resampling calculation. Scrambled-label experiments produced substantially lower PR-AUC (0.0128–0.0406) and recall@1% (4.99%–12.11%) compared with the genuine-label model (PR-AUC 0.983; recall@1% 92.9%). This provides evidence that the model's strong performance depends on genuine label-feature relationships rather than feature structure alone.

Feature-group ablation showed that velocity features contributed the largest improvement: PR-AUC increased from 0.847 with transaction-only features to 0.979 after adding velocity features. Card-deviation features also added value, with the complete CORE model reaching 0.983. LightGBM gain importance was highest for `log_amt` (27.3%) and `sum_24h` (27.0%), followed by `night` (8.9%).

Overall, the diagnostics support the predictive signal captured by G0 on this synthetic dataset. The results should not be assumed to represent performance on real card portfolios without further validation.


The identity-resample check reproduced G0's recall@1% of 0.933. Five scrambled-label runs produced PR-AUC values between 0.0128 and 0.0406 and recall@1% between 4.99% and 12.11%, substantially below the genuine-label model (PR-AUC 0.983; recall@1% 92.9%). Feature ablation showed that velocity features provided the largest improvement, increasing PR-AUC from 0.847 to 0.979, while card-deviation features added a smaller improvement to 0.983. The strongest gain importances were `log_amt` (27.3%) and `sum_24h` (27.0%). These diagnostics support genuine predictive relationships in the synthetic dataset, but the unusually high validation performance reflects its rule-based fraud patterns and should not be generalised to real card portfolios.

