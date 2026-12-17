"""Evaluate lexical, TF-IDF and reciprocal-rank-fusion guideline retrieval."""
import json
from pathlib import Path
from backend.app.services.rag import GUIDELINES, retrieve_methods

def metrics(ranked,gold):
    ids=[item["section_id"] for item in ranked]
    rank=ids.index(gold)+1 if gold in ids else None
    return {"hit_at_1":int(rank is not None and rank<=1),"hit_at_3":int(rank is not None and rank<=3),"hit_at_5":int(rank is not None and rank<=5),"reciprocal_rank":1/rank if rank else 0}

def main():
    questions=[json.loads(line) for line in Path("eval/rag_questions.jsonl").read_text().splitlines() if line.strip()]
    totals={name:{"hit_at_1":0,"hit_at_3":0,"hit_at_5":0,"reciprocal_rank":0} for name in ("sparse","tfidf","hybrid")}
    for question in questions:
        rankings=retrieve_methods(question["question"],limit=5)
        for name,ranked in rankings.items():
            result=metrics(ranked,question["gold_section_id"])
            for key,value in result.items():
                totals[name][key]+=value
    report={name:{key:round(value/len(questions),4) for key,value in values.items()} for name,values in totals.items()}
    output={"questions":len(questions),"corpus_chunks":len(GUIDELINES),"corpus_sections":len({row["section_id"] for row in GUIDELINES}),"retrievers":"term overlap, TF-IDF sparse vectors, reciprocal-rank fusion of the two sparse retrievers","metrics":report,"limitations":"No dense sentence-transformer embeddings or pgvector index are used; corpus is three curated source summaries, not the complete Selling Guide."}
    Path("eval/results").mkdir(parents=True,exist_ok=True)
    Path("eval/results/rag.json").write_text(json.dumps(output,indent=2))
    print(json.dumps(output,indent=2))

if __name__=="__main__":
    main()
