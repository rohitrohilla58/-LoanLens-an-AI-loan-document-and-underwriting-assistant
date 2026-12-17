"""Train a toy model on synthetic rows; never suitable for lending."""
import json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from joblib import dump

def main():
    rng=np.random.default_rng(7); x=rng.normal(size=(1000,3)); p=1/(1+np.exp(-(-.3+.8*x[:,0]+.5*x[:,1]-.4*x[:,2]))); y=(rng.random(1000)<p).astype(int)
    x_train,x_test,y_train,y_test=train_test_split(x,y,test_size=.25,random_state=7,stratify=y)
    model=make_pipeline(StandardScaler(),LogisticRegression(class_weight="balanced",random_state=7)).fit(x_train,y_train); pred=model.predict_proba(x_test)[:,1]
    metrics={"dataset":"synthetic generated toy data","rows":int(len(y)),"roc_auc":float(roc_auc_score(y_test,pred)),"pr_auc":float(average_precision_score(y_test,pred)),"brier":float(brier_score_loss(y_test,pred)),"not_for_lending":True}
    Path("models").mkdir(exist_ok=True); dump(model,"models/synthetic-demo.joblib"); Path("ml/metrics.json").write_text(json.dumps(metrics,indent=2)); print(json.dumps(metrics,indent=2))
if __name__ == "__main__": main()
