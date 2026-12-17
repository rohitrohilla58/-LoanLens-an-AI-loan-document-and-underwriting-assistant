#!/usr/bin/env python3
"""Download a reproducible California 2024 HMDA Data Browser subset."""
from __future__ import annotations
import argparse
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ENDPOINT = "https://ffiec.cfpb.gov/v2/data-browser-api/view/csv"

def download(output: Path, state: str = "CA", year: int = 2024) -> Path:
    params = {"states":state.upper(),"years":str(year),"actions_taken":"1,2,3","loan_products":"Conventional:First Lien","loan_purposes":"1","dwelling_categories":"Single Family (1-4 Units):Site-Built"}
    url = f"{ENDPOINT}?{urlencode(params)}"
    output.parent.mkdir(parents=True,exist_ok=True)
    request = Request(url,headers={"User-Agent":"LoanLens educational research project/1.0","Accept":"text/csv"})
    with urlopen(request,timeout=180) as response:
        content_type = response.headers.get("Content-Type","")
        if response.status != 200 or "csv" not in content_type.lower():
            raise RuntimeError(f"HMDA API did not return CSV (HTTP {response.status}, {content_type})")
        with output.open("wb") as target:
            while chunk := response.read(1024*1024):
                target.write(chunk)
    return output

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--state",default="CA")
    parser.add_argument("--year",type=int,default=2024)
    parser.add_argument("--output",type=Path,default=Path("data/raw/hmda_ca_2024.csv"))
    args=parser.parse_args()
    path=download(args.output,args.state,args.year)
    print(f"Downloaded HMDA subset to {path} on {date.today().isoformat()}")
