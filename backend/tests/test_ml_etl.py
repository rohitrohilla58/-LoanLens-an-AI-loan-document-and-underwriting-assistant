import pandas as pd
from ml.etl_hmda import transform

def test_hmda_filters_and_dti_exempt_handling(tmp_path):
    rows=[]
    for index,action in enumerate([1,2,3,4]):
        rows.append({"action_taken":str(action),"loan_amount":"250","income":"90","property_value":"350","debt_to_income_ratio":["<20%","40%-<50%","Exempt","NA"][index],"loan_term":"360","loan_type":"1","occupancy_type":"1","lien_status":"1","loan_purpose":"1","property_type":"1","construction_method":"1","lei":f"BANK-{index}","race":"Sensitive value","sex":"Sensitive value","ethnicity":"Sensitive value"})
    source=tmp_path/"hmda.csv"
    output=tmp_path/"features.csv"
    pd.DataFrame(rows).to_csv(source,index=False)
    result=transform(source,output)
    processed=pd.read_csv(output)
    assert result["filtered_rows"]==3
    assert set(processed["target_approved"])=={0,1}
    assert processed["dti_ratio"].isna().any()
    assert not {"race","sex","ethnicity","action_taken"} & set(processed.columns)
