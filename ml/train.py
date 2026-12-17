"""Compare logistic and gradient-boosted HMDA baselines; requires downloaded ETL data."""
from __future__ import annotations
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score,brier_score_loss,confusion_matrix,roc_auc_score
from sklearn.model_selection import GroupShuffleSplit,train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder,StandardScaler

NUMERIC=["loan_amount","income","dti_ratio","property_value","ltv_ratio","loan_term"]
CATEGORICAL=["loan_type","occupancy_type"]
FEATURES=NUMERIC+CATEGORICAL

def main(input_path:Path=Path("data/processed/hmda_ca_2024_model.csv")):
    if not input_path.exists():
        raise SystemExit("HMDA ETL output missing. Run make data-hmda and make etl-hmda first.")
    frame=pd.read_csv(input_path)
    if frame.target_approved.nunique()!=2 or len(frame)<100:
        raise SystemExit("Need at least 100 rows and both target classes.")
    X=frame[FEATURES]
    y=frame.target_approved.astype(int)
    groups=frame.lei_group.astype(str)
    try:
        splitter=GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42)
        train_idx,test_idx=next(splitter.split(X,y,groups))
        if y.iloc[train_idx].nunique()<2 or y.iloc[test_idx].nunique()<2:
            raise ValueError("group split lost a class")
        split_method="institution-group holdout"
    except ValueError:
        train_idx,test_idx=train_test_split(np.arange(len(frame)),test_size=.25,random_state=42,stratify=y)
        split_method="stratified random holdout fallback"
    numeric_pipe=Pipeline([("imputer",SimpleImputer(strategy="median",add_indicator=True)),("scale",StandardScaler())])
    categorical_pipe=Pipeline([("imputer",SimpleImputer(strategy="most_frequent")),("onehot",OneHotEncoder(handle_unknown="ignore",sparse_output=False))])
    prep=ColumnTransformer([("numeric",numeric_pipe,NUMERIC),("categorical",categorical_pipe,CATEGORICAL)])
    candidates={"logistic_regression":LogisticRegression(max_iter=2000,class_weight="balanced",random_state=42),"hist_gradient_boosting":HistGradientBoostingClassifier(max_iter=150,l2_regularization=1.0,random_state=42)}
    results={}
    fitted={}
    for name,estimator in candidates.items():
        model=Pipeline([("preprocess",prep),("classifier",estimator)])
        model.fit(X.iloc[train_idx],y.iloc[train_idx])
        pred=model.predict_proba(X.iloc[test_idx])[:,1]
        results[name]={"roc_auc":float(roc_auc_score(y.iloc[test_idx],pred)),"pr_auc":float(average_precision_score(y.iloc[test_idx],pred)),"brier":float(brier_score_loss(y.iloc[test_idx],pred)),"confusion_matrix_threshold_0_5":confusion_matrix(y.iloc[test_idx],pred>=.5).tolist()}
        fitted[name]=model
    selected=max(results,key=lambda name:results[name]["roc_auc"])
    Path("models").mkdir(exist_ok=True)
    joblib.dump(fitted[selected],"models/hmda_baseline.joblib")
    metrics={"dataset":"HMDA public modified LAR subset","rows":len(frame),"train_rows":len(train_idx),"test_rows":len(test_idx),"split_method":split_method,"feature_columns":FEATURES,"protected_attributes_used_as_features":False,"model_comparison":results,"selected_model":selected,"not_for_lending":True,"limitations":"Single state/year observational HMDA outcome model. Approval is not creditworthiness or repayment performance. Not validated for lending or causal/fair-lending conclusions."}
    Path("ml/metrics.json").write_text(json.dumps(metrics,indent=2))
    print(json.dumps(metrics,indent=2))

if __name__=="__main__":
    main()
