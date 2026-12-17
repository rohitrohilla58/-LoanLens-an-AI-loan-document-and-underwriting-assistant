#!/usr/bin/env python3
"""Generate watermarked fictional loan documents for local demos."""
import argparse, json, random
from pathlib import Path
from faker import Faker
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
fake = Faker()

def build(output: Path, count: int, seed: int) -> None:
    Faker.seed(seed); random.seed(seed); output.mkdir(parents=True, exist_ok=True); manifest = []
    for index in range(count):
        name=fake.name(); employer=fake.company(); gross=random.randrange(2500,9000,50); income=round(gross*26/12,2); app_id=f"SYNTHETIC-{index+1:04d}"
        truth={"applicant_id":app_id,"applicant_name":name,"employer":employer,"gross_pay":gross,"declared_monthly_income":income,"synthetic":True}
        folder=output/app_id; folder.mkdir(exist_ok=True); (folder/"ground_truth.json").write_text(json.dumps(truth,indent=2))
        docs={"pay_stub":[f"Borrower: {name}\nEmployer: {employer}\nGross Pay: ${gross:,.2f}\nNet Pay: ${gross*.76:,.2f}",f"Employee: {name}\nEmployer: {employer}\nGross Earnings: ${gross:,.2f}\nNet Paycheck: ${gross*.76:,.2f}",f"Pay statement\nBorrower: {name}\nEmployer: {employer}\nGross Pay: ${gross:,.2f}"],"bank_statement":[f"Account Holder: {name}\nPayroll Deposits: ${gross:,.2f}",f"Bank statement\nBorrower: {name}\nPayroll Deposit: ${gross:,.2f}",f"Statement holder: {name}\nPayroll Deposits: ${gross:,.2f}"],"loan_application_form":[f"Borrower: {name}\nMonthly Income: ${income:,.2f}",f"Loan application\nBorrower: {name}\nMonthly Income: ${income:,.2f}",f"Applicant: {name}\nMonthly Income: ${income:,.2f}" ]}
        for kind, layouts in docs.items():
            text="SYNTHETIC SAMPLE - NOT A REAL PERSON OR FINANCIAL RECORD\n"+layouts[index%3]; pdf=folder/f"{kind}.pdf"; page=canvas.Canvas(str(pdf),pagesize=letter); y=740
            for line in text.splitlines(): page.drawString(54,y,line); y-=24
            page.save()
        manifest.append({"applicant_id":app_id,"split":"dev" if index<int(count*.7) else "test","defect":None})
    (output/"manifest.json").write_text(json.dumps({"seed":seed,"applications":manifest},indent=2))
if __name__ == "__main__":
    parser=argparse.ArgumentParser(); parser.add_argument("--count",type=int,default=30); parser.add_argument("--seed",type=int,default=42); parser.add_argument("--output",type=Path,default=Path("data/samples")); args=parser.parse_args(); build(args.output,args.count,args.seed)
