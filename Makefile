.PHONY: setup test lint demo demo-data eval eval-rag bench data-hmda etl-hmda train clean
setup:
	python -m pip install -e '.[dev]'
test:
	python -m pytest -q --cov=backend/app --cov-report=term-missing
lint:
	ruff check backend ml eval data
demo:
	uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
demo-data:
	python data/scripts/generate_synthetic.py --count 30
eval:
	python data/scripts/generate_synthetic.py --count 20 --output data/samples --seed 42
	PYTHONPATH=. python eval/extraction_eval.py
	PYTHONPATH=. python eval/rag_eval.py
eval-rag:
	PYTHONPATH=. python eval/rag_eval.py
bench:
	PYTHONPATH=. python eval/bench_ratelimit.py
data-hmda:
	python data/scripts/download_hmda.py --state CA --year 2024
etl-hmda:
	python ml/etl_hmda.py
train:
	python ml/train.py
clean:
	rm -rf data/samples data/raw data/processed data/guidelines uploads data/loanlens.sqlite3
