#!/usr/bin/env python3
"""Generate reproducible, watermarked synthetic loan documents and ground truth."""
from __future__ import annotations
import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path
from faker import Faker
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

fake = Faker()
WATERMARK = "SYNTHETIC SAMPLE - NOT A REAL PERSON OR FINANCIAL RECORD"
LAYOUTS = ("classic", "compact", "modern")

def render_pdf(path: Path, title: str, lines: list[str], layout: str, scanned: bool, rng: random.Random) -> None:
    if not scanned:
        page = canvas.Canvas(str(path), pagesize=letter)
        page.setTitle(f"{WATERMARK} - {title}")
        page.setFont("Helvetica-Bold", 15 if layout == "modern" else 12)
        page.drawString(36 if layout == "compact" else 48, 750, title)
        page.setFont("Helvetica", 7)
        page.drawString(48, 18, WATERMARK)
        y = 710
        for index, line in enumerate(lines):
            x = 36 if layout == "compact" else 48 + (22 if layout == "modern" and index % 2 else 0)
            page.setFont("Helvetica-Bold" if index % 3 == 0 else "Helvetica", 9 if layout == "compact" else 10)
            page.drawString(x, y, line[:100])
            y -= 25 if layout == "classic" else 19 if layout == "compact" else 22
        page.save()
        return
    image = Image.new("RGB", (1275, 1650), "white")
    draw = ImageDraw.Draw(image)
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    font = ImageFont.truetype(font_path, 31) if Path(font_path).exists() else ImageFont.load_default()
    draw.text((80, 65), title, fill="black", font=font)
    draw.text((80, 1600), WATERMARK, fill="black", font=font)
    y = 160
    for line in lines:
        draw.text((80 + (25 if layout == "modern" and y % 2 else 0), y), line[:100], fill=(25,25,25), font=font)
        y += 92 if layout == "classic" else 68 if layout == "compact" else 80
    image = image.rotate(rng.uniform(-1.1,1.1), resample=Image.Resampling.BICUBIC, fillcolor="white")
    if rng.random() < .8:
        image = image.filter(ImageFilter.GaussianBlur(radius=rng.uniform(.1,.35)))
    pixels = image.load()
    for _ in range(4000):
        x, y = rng.randrange(image.width), rng.randrange(image.height)
        shade = rng.randrange(130,245)
        pixels[x,y] = (shade,shade,shade)
    png = path.with_suffix(".png")
    image.save(png)
    page = canvas.Canvas(str(path), pagesize=letter)
    page.drawImage(str(png),0,0,width=letter[0],height=letter[1])
    page.save()
    png.unlink(missing_ok=True)

def build(output: Path, count: int, seed: int, test_fraction: float, as_of: date | None = None) -> dict:
    fake.seed_instance(seed)
    rng = random.Random(seed)
    output.mkdir(parents=True,exist_ok=True)
    as_of = as_of or date.today()
    manifest = []
    defect_types = ["income_mismatch","name_employer_mismatch","missing_document","nsf_overdraft","stale_pay_period","inflated_declared_income"]
    for index in range(count):
        app_id = f"SYNTHETIC-{index+1:05d}"
        name, employer = fake.name(), fake.company()
        gross = round(rng.uniform(2600,7800)/50)*50
        net = round(gross*rng.uniform(.70,.82),2)
        start = as_of-timedelta(days=30)+timedelta(days=14*(index%2))
        end = start+timedelta(days=13)
        declared = round(gross*26/12,2)
        deposit = net
        bank_name, bank_employer = name, employer
        overdrafts = 0
        defect = rng.choice(defect_types) if rng.random()<.30 else None
        if defect == "income_mismatch":
            deposit = round(net*rng.uniform(.55,.75),2)
        elif defect == "name_employer_mismatch":
            bank_name, bank_employer = fake.name(), fake.company()
        elif defect == "nsf_overdraft":
            overdrafts = rng.randint(1,3)
        elif defect == "stale_pay_period":
            start -= timedelta(days=120)
            end -= timedelta(days=120)
        elif defect == "inflated_declared_income":
            declared = round(declared*1.35,2)
        opening_balance = round(rng.uniform(1500,9500),2)
        closing_balance = round(rng.uniform(1200,12000),2)
        loan_amount = round(rng.uniform(140000,480000),2)
        property_value = round(rng.uniform(190000,620000),2)
        housing_payment = round(rng.uniform(1100,3200),2)
        monthly_debts = round(rng.uniform(100,1200),2)
        credit_score = rng.randint(620,790)
        ytd_gross = round(gross*(index%18+2),2)
        docs = {
          "pay_stub":[f"Borrower: {name}",f"Employer: {employer}",f"Pay Period Start: {start.isoformat()}",f"Pay Period End: {end.isoformat()}","Pay Frequency: Biweekly",f"Gross Pay: ${gross:,.2f}",f"YTD Gross: ${ytd_gross:,.2f}",f"Net Pay: ${net:,.2f}"],
          "bank_statement":[f"Account Holder: {bank_name}",f"Employer: {bank_employer}",f"Opening Balance: ${opening_balance:,.2f}",f"Payroll Deposits: ${deposit:,.2f}",f"Closing Balance: ${closing_balance:,.2f}",f"Overdrafts: {overdrafts}"],
          "loan_application_form":[f"Applicant: {name}",f"Monthly Income: ${declared:,.2f}",f"Loan Amount: ${loan_amount:,.2f}",f"Property Value: ${property_value:,.2f}",f"Monthly Housing Payment: ${housing_payment:,.2f}",f"Monthly Debts: ${monthly_debts:,.2f}",f"Credit Score: {credit_score}"]}
        missing = "bank_statement" if defect == "missing_document" else None
        folder = output/app_id
        folder.mkdir(exist_ok=True)
        truth = {"applicant_id":app_id,"watermark":WATERMARK,"applicant_name":name,"employer":employer,"gross_pay":gross,"net_pay":net,"payroll_deposits":deposit,"declared_monthly_income":declared,"pay_period_start":start.isoformat(),"pay_period_end":end.isoformat(),"overdraft_count":overdrafts,"defect":defect,"missing_document":missing,"documents":{}}
        scanned_types = []
        for doc_index,(kind,lines) in enumerate(docs.items()):
            if kind == missing:
                continue
            layout = LAYOUTS[(index+doc_index)%3]
            scanned = rng.random()<.20
            if scanned:
                scanned_types.append(kind)
            render_pdf(folder/f"{kind}.pdf",kind.replace("_"," ").title(),lines,layout,scanned,rng)
            truth["documents"][kind] = {"layout":layout,"is_scanned":scanned,"fields":lines}
        truth["document_fields"] = {
          "pay_stub":{"borrower_name":name,"employer":employer,"gross_pay":gross,"ytd_gross":ytd_gross,"net_pay":net,"pay_frequency":"Biweekly","pay_period_start":start.isoformat(),"pay_period_end":end.isoformat()},
          "bank_statement":{"borrower_name":bank_name,"employer":bank_employer,"opening_balance":opening_balance,"payroll_deposits":deposit,"closing_balance":closing_balance,"overdraft_count":overdrafts},
          "loan_application_form":{"borrower_name":name,"declared_monthly_income":declared,"loan_amount":loan_amount,"property_value":property_value,"monthly_housing_payment":housing_payment,"monthly_debts":monthly_debts,"credit_score":credit_score}}
        (folder/"ground_truth.json").write_text(json.dumps(truth,indent=2),encoding="utf-8")
        manifest.append({"applicant_id":app_id,"split":"test" if index>=int(count*(1-test_fraction)) else "dev","defect":defect,"missing_document":missing,"scanned_documents":scanned_types})
    result = {"seed":seed,"count":count,"test_fraction":test_fraction,"as_of":as_of.isoformat(),"applications":manifest}
    (output/"manifest.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--count",type=int,default=300)
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--test-fraction",type=float,default=.30)
    parser.add_argument("--as-of",type=date.fromisoformat,default=date.today())
    parser.add_argument("--output",type=Path,default=Path("data/samples"))
    args=parser.parse_args()
    if args.count<1 or not 0<args.test_fraction<1:
        parser.error("count must be positive and test-fraction between 0 and 1")
    result=build(args.output,args.count,args.seed,args.test_fraction,args.as_of)
    print(json.dumps({"generated":result["count"],"seed":args.seed,"defective":sum(bool(x["defect"]) for x in result["applications"]),"scanned_documents":sum(len(x["scanned_documents"]) for x in result["applications"])},indent=2))
