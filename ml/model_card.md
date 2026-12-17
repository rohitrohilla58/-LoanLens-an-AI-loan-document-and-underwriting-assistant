# Model card: HMDA application-action baseline (pipeline available; not yet trained)

## Intended use
Educational demonstration of a tabular ETL and model-comparison workflow only. Not intended for credit underwriting, pricing, eligibility, adverse-action decisions or borrower ranking.

## Dataset and target
The scripts download a filtered 2024 California HMDA public modified LAR subset. The target is 1 for HMDA action_taken 1 (originated) or 2 (approved but not accepted), and 0 for action_taken 3 (denied). This is historical application disposition, not default, delinquency, repayment or creditworthiness.

**No HMDA data were downloaded or used for the current repository metrics.** `ml/metrics.json` records `not_run` until the download, ETL and training commands are executed.

## Features
Numeric: loan amount, reported income, midpoint-mapped DTI band, property value, derived LTV and loan term. Categorical: loan type and occupancy type. Race, sex and ethnicity are excluded from the model-ready feature table and model features. Institution LEI is retained only for group splitting and never passed to the estimator.

## Method
Compare class-weighted logistic regression and histogram gradient boosting. Prefer an institution-group holdout; fall back to stratified random holdout only if a group split cannot preserve both classes. Missing numeric values, including DTI Exempt/NA, are median-imputed. Categorical values are most-frequent imputed and one-hot encoded.

## Metrics
No model metrics are reported until a real download and ETL run completes. Training writes ROC-AUC, PR-AUC, Brier score and a confusion matrix at threshold 0.5 to `ml/metrics.json`.

## Limitations and fairness
HMDA action labels reflect lender, product, policy and market context. They are not repayment outcomes. A one-state/one-year subset cannot establish generalization. No causal inference, fairness certification, calibrated decision threshold, SHAP explanation or production model validation is claimed. Protected demographic attributes must never be used as model inputs. Any future fair-lending analysis requires separate governance, legal review and careful interpretation.

## Responsible use
This project is educational. Never use this pipeline or its output to make or recommend real lending decisions.
