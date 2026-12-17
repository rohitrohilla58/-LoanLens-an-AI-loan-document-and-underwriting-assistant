.PHONY: setup test lint demo eval bench
setup:
	python -m pip install -e '.[dev]'
test:
	python -m pytest -q --cov=backend/app --cov-report=term-missing
lint:
	ruff check backend ml eval data
demo:
	uvicorn backend.app.main:app --reload
eval:
	PYTHONPATH=. python eval/extraction_eval.py
bench:
	PYTHONPATH=. python eval/bench_ratelimit.py
