#!/usr/bin/env python3
"""Fetch public Fannie Mae topic pages and split them into source-attributed chunks."""
from __future__ import annotations
import argparse
import json
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

SOURCES = {
 "B3-3.1-01":"https://selling-guide.fanniemae.com/sel/b3-3.1-01/general-income-information",
 "B3-6-02":"https://selling-guide.fanniemae.com/sel/b3-6-02/debt-income-ratios",
 "B3-1-01":"https://selling-guide.fanniemae.com/sel/b3-1-01/comprehensive-risk-assessment",
}
class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in {"script","style","nav","footer","header"}:
            self.skip+=1
        if tag in {"p","li","h1","h2","h3","h4","tr"}:
            self.parts.append("\n")
    def handle_endtag(self,tag):
        if tag in {"script","style","nav","footer","header"} and self.skip:
            self.skip-=1
        if tag in {"p","li","h1","h2","h3","h4","tr"}:
            self.parts.append("\n")
    def handle_data(self,data):
        if not self.skip and data.strip():
            self.parts.append(data.strip()+" ")

def chunks(text: str,max_words: int=380,overlap: int=45):
    words=text.split()
    start=0
    while start<len(words):
        end=min(len(words),start+max_words)
        yield " ".join(words[start:end])
        if end==len(words):
            break
        start=end-overlap

def download(output: Path):
    output.parent.mkdir(parents=True,exist_ok=True)
    corpus=[]
    for section,url in SOURCES.items():
        request=Request(url,headers={"User-Agent":"LoanLens educational research prototype/1.0"})
        with urlopen(request,timeout=45) as response:
            if response.status!=200:
                raise RuntimeError(f"Could not retrieve {url}: HTTP {response.status}")
            html=response.read().decode("utf-8",errors="replace")
        parser=TextExtractor()
        parser.feed(html)
        text=re.sub(r"\s+"," "," ".join(parser.parts)).strip()
        for index,chunk in enumerate(chunks(text)):
            corpus.append({"source":"Fannie Mae Selling Guide","section_id":section,"title":section+" — Fannie Mae Selling Guide","chunk_index":index,"text":chunk,"page":None,"url":url,"retrieved_at":date.today().isoformat()})
    output.write_text(json.dumps(corpus,indent=2),encoding="utf-8")
    return corpus

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=Path("data/guidelines/fannie_mae_chunks.json"))
    args=parser.parse_args()
    result=download(args.output)
    print(json.dumps({"chunks":len(result),"sections":sorted({row["section_id"] for row in result}),"output":str(args.output)},indent=2))
