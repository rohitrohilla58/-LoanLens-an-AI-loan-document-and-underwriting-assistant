"""Synthetic gross-pay extraction smoke evaluation."""
import json
from pathlib import Path
import pdfplumber
from backend.app.services.extraction import extract_fields

def main():
    root=Path("data/samples"); correct=total=0
    for truth_path in root.glob("SYNTHETIC-*/ground_truth.json"):
        truth=json.loads(truth_path.read_text()); pdf=truth_path.parent/"pay_stub.pdf"
        with pdfplumber.open(pdf) as doc: text="\n".join(page.extract_text() or "" for page in doc.pages)
        fields=extract_fields(text); total+=1
        if fields.get("gross_pay",{}).get("value")==truth["gross_pay"]: correct+=1
    result={"applications_evaluated":total,"gross_pay_exact_match":correct/total if total else None,"note":"Synthetic smoke test only; not the held-out multi-layout benchmark."}
    Path("eval/results").mkdir(parents=True,exist_ok=True); Path("eval/results/extraction.json").write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
if __name__ == "__main__": main()
