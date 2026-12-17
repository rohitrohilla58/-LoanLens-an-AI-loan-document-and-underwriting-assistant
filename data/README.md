# Synthetic data

Generate the default 300 fictional applications:

    python data/scripts/generate_synthetic.py --count 300 --seed 42

The generator creates pay stubs, bank statements and loan application forms in three layouts per type. It injects labelled income, identity/employer, missing-document, overdraft/NSF, stale-date and declared-income defects. A configurable share of PDFs are image-only scans with rotation, blur and noise. Each application has ground-truth JSON and a dev/test manifest. Every PDF contains the visible watermark SYNTHETIC SAMPLE - NOT A REAL PERSON OR FINANCIAL RECORD.

The generator defaults to a 70/30 dev/test split. Extraction evaluation reads only the manifest test split. Never put real applicant data in this repository.

HMDA is a separate optional public research dataset. See docs/DATA_SOURCES.md and run make data-hmda only if you want to download the documented subset.
