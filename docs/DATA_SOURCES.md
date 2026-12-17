# Data sources and provenance

Last source check: **2026-12-17**. A URL being verified does not mean its data was downloaded or processed.

| Source | Official URL | Retrieval status | Terms / handling |
|---|---|---|---|
| HMDA Data Browser API | https://ffiec.cfpb.gov/documentation/api/data-browser/ | API docs checked; no LAR records downloaded in this environment | Review current CFPB/FFIEC platform terms before redistribution. |
| HMDA 2024 publication | https://ffiec.cfpb.gov/data-publication/2024 | Landing page checked; no CSV downloaded | Modified public HMDA data includes privacy protections. |
| Fannie Mae B3-3.1-01 | https://selling-guide.fanniemae.com/sel/b3-3.1-01/general-income-information | Official topic page checked; concise source summary in code | Publisher copyright/site terms apply; link to publisher. |
| Fannie Mae B3-6-02 | https://selling-guide.fanniemae.com/sel/b3-6-02/debt-income-ratios | Official topic page checked; concise source summary in code | Publisher copyright/site terms apply. |
| Fannie Mae B3-1-01 | https://selling-guide.fanniemae.com/sel/b3-1-01/comprehensive-risk-assessment | Official topic page checked; concise source summary in code | Publisher copyright/site terms apply. |
| Synthetic data | data/scripts/generate_synthetic.py | Generated locally with seeded Faker and Python RNG | Project code MIT; PDFs watermarked SYNTHETIC SAMPLE. |

## HMDA filters and target

data/scripts/download_hmda.py calls the official CSV endpoint at https://ffiec.cfpb.gov/v2/data-browser-api/view/csv with filing year 2024, California, action codes 1/2/3, conventional first lien, home-purchase purpose and single-family (1–4 units) site-built dwelling category. The public Data Browser filter list does not expose owner occupancy; ml/etl_hmda.py applies occupancy_type == 1 after download, along with first-lien, home-purchase, one-to-four-family and site-built filters.

The binary target is 1 for action 1 (originated) or 2 (approved-not-accepted), and 0 for action 3 (denied). This is an application disposition, not repayment/default. DTI bands map to midpoints; Exempt, NA and unknown values become missing for median imputation. Race, sex and ethnicity are excluded from model-ready features.

**No HMDA rows were downloaded or used for the current metrics.** Run make data-hmda, make etl-hmda, make train to produce actual data-specific metrics.

## Guideline retrieval

data/scripts/download_guides.py retrieves the three linked Fannie Mae pages and writes source-attributed 380-word chunks with overlap, section ID, URL and retrieval date. The generated corpus is ignored by Git to avoid redistributing publisher text. The API uses concise source-linked summaries until the script is run. Freddie Mac content was not retrieved.
