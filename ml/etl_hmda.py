"""Clean HMDA LAR data; protected demographic columns are excluded from model features."""
from __future__ import annotations
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
DTI_MIDPOINTS={"<20%":.15,"20%-<30%":.25,"30%-<36%":.33,"36%-<40%":.38,"40%-<50%":.45,"50%-60%":.55,">60%":.65}

def numeric(series):
    return pd.to_numeric(series.replace({"Exempt":np.nan,"NA":np.nan,"":"nan","Not applicable":np.nan}),errors="coerce")

def transform(input_path:Path,output_path:Path)->dict:
    frame=pd.read_csv(input_path,low_memory=False,dtype=str)
    required={"action_taken","loan_amount","income","property_value","debt_to_income_ratio","loan_term","loan_type","occupancy_type","lien_status","loan_purpose","property_type","construction_method"}
    missing=sorted(required-set(frame.columns))
    if missing:
        raise ValueError(f"HMDA file missing columns: {', '.join(missing)}")
    original=len(frame)
    for col in ("action_taken","loan_type","occupancy_type","lien_status","loan_purpose","property_type","construction_method"):
        frame[col]=numeric(frame[col])
    frame=frame[frame.action_taken.isin([1,2,3])].copy()
    frame=frame[(frame.occupancy_type==1)&(frame.lien_status==1)&(frame.loan_purpose==1)&(frame.property_type==1)&(frame.construction_method==1)].copy()
    frame["target_approved"]=frame.action_taken.isin([1,2]).astype(int)
    for col in ("loan_amount","income","property_value","loan_term"):
        frame[col]=numeric(frame[col])
    frame["dti_ratio"]=frame.debt_to_income_ratio.str.strip().map(DTI_MIDPOINTS)
    frame["ltv_ratio"]=frame.loan_amount/frame.property_value.replace(0,np.nan)
    frame["lei_group"]=frame["lei"].fillna("UNKNOWN") if "lei" in frame.columns else "UNKNOWN"
    cols=["loan_amount","income","dti_ratio","property_value","ltv_ratio","loan_term","loan_type","occupancy_type","target_approved","lei_group"]
    result=frame[cols].replace([np.inf,-np.inf],np.nan).dropna(subset=["target_approved","loan_amount","income","property_value","ltv_ratio"])
    result=result[(result.loan_amount>0)&(result.income>0)&(result.property_value>0)&(result.ltv_ratio>0)&(result.ltv_ratio<3)]
    output_path.parent.mkdir(parents=True,exist_ok=True)
    result.to_csv(output_path,index=False)
    return {"input_rows":original,"filtered_rows":len(result),"output":str(output_path),"target_counts":result.target_approved.value_counts().to_dict(),"dti_missing_or_exempt":int(result.dti_ratio.isna().sum()),"dti_handling":"Band midpoints; Exempt, NA and unknown values are missing and median-imputed during training."}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",type=Path,default=Path("data/raw/hmda_ca_2024.csv"))
    parser.add_argument("--output",type=Path,default=Path("data/processed/hmda_ca_2024_model.csv"))
    args=parser.parse_args()
    print(transform(args.input,args.output))
