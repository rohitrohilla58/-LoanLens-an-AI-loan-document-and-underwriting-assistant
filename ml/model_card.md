# Model card: synthetic-demo-1

- **Intended use:** demonstrate a reproducible scikit-learn training pipeline only.
- **Training data:** generated numeric toy data with an artificial outcome function. No HMDA or applicant data were used.
- **Features:** three generated numeric variables with no demographic interpretation.
- **Metrics:** execute `python ml/train.py`; see the generated `metrics.json`.
- **Limitations:** not calibrated to lending outcomes, no fairness or external validation, no temporal validation, no SHAP explanations, and not approved for production.
- **Responsible use:** never use this model for a real lending decision. Protected attributes must never be model features. Any demographic analysis must be an independently governed audit only, never model input.
