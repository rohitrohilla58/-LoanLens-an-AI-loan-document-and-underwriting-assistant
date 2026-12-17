"""Held-out synthetic extraction and labelled-defect evaluation."""
from __future__ import annotations
import json
from collections import defaultdict
from pathlib import Path
from backend.app.services.extraction import extract_fields
from backend.app.services.ingestion import extract_pdf
from backend.app.services.verification import verify_documents

def normalized(value):
    if isinstance(value,(int,float)) and not isinstance(value,bool):
        return round(float(value),2)
    return " ".join(str(value).casefold().split())

def main():
    root=Path("data/samples")
    manifest=json.loads((root/"manifest.json").read_text())
    test_rows=[row for row in manifest["applications"] if row["split"]=="test"]
    metrics=defaultdict(lambda:{"exact":0,"normalized":0,"total":0})
    tp=fp=fn=0
    for row in test_rows:
        folder=root/row["applicant_id"]
        truth=json.loads((folder/"ground_truth.json").read_text())
        by_type={}
        for doc_type,expected in truth["document_fields"].items():
            pdf=folder/f"{doc_type}.pdf"
            if not pdf.exists():
                continue
            text,_page_count,scanned=extract_pdf(pdf)
            extracted=extract_fields(text)
            by_type[doc_type]={key:value["value"] for key,value in extracted.items()}
            bucket=metrics[f"{doc_type}/{'scanned' if scanned else 'text'}"]
            for field,expected_value in expected.items():
                bucket["total"]+=1
                actual=by_type[doc_type].get(field)
                if actual==expected_value:
                    bucket["exact"]+=1
                if actual is not None and normalized(actual)==normalized(expected_value):
                    bucket["normalized"]+=1
        required={"pay_stub","bank_statement","loan_application_form"}
        present={path.stem for path in folder.glob("*.pdf")}
        checks=verify_documents(by_type.get("pay_stub",{}),by_type.get("bank_statement",{}),{"declared_monthly_income":truth["declared_monthly_income"]})
        detected=any(item["status"]=="warn" for item in checks) or bool(required-present)
        actual_defect=bool(truth["defect"])
        if detected and actual_defect:
            tp+=1
        elif detected and not actual_defect:
            fp+=1
        elif not detected and actual_defect:
            fn+=1
    breakdown={key:{"fields":v["total"],"exact_match_accuracy":round(v["exact"]/v["total"],4) if v["total"] else None,"normalized_match_accuracy":round(v["normalized"]/v["total"],4) if v["total"] else None} for key,v in sorted(metrics.items())}
    result={"split":"test","applications_evaluated":len(test_rows),"field_accuracy_by_document_and_scan_status":breakdown,"defect_detection":{"true_positive":tp,"false_positive":fp,"false_negative":fn,"precision":round(tp/(tp+fp),4) if tp+fp else None,"recall":round(tp/(tp+fn),4) if tp+fn else None},"limitations":"Synthetic-only small held-out split; OCR depends on installed Tesseract; not representative of real lender documents."}
    Path("eval/results").mkdir(parents=True,exist_ok=True)
    Path("eval/results/extraction.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
