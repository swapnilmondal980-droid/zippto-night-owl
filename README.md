# Zippto Night Owl

**Are late-night orders making or losing money?** This project evaluates Zippto's midnight-to-4 AM delivery pilot across four cities, including the randomized free-delivery experiment. The analysis covers the 16-week order dataset, with the service launch on **28 September 2026**.

The source dataset is the [Zippto Night Owl challenge archive](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip).

## How to navigate this repository

Start at the repository root on the `main` branch and open the linked folder or file for the deliverable you need. The PDF deliverables have their editable LaTeX sources beside them in the same report folder.

| Deliverable | Open this location | What you will find |
| --- | --- | --- |
| Final analysis report | [`report/final/`](report/final/) — [`PDF`](report/final/Zippto_Night_Owl_Final_Report.pdf) · [`LaTeX source`](report/final/Zippto_Night_Owl_Final_Report.tex) | Full report covering the analysis, recommendation, and M1–M7 deliverables |
| M1 — Data quality and cleaning | [`notebooks/M1_data_cleaning.ipynb`](notebooks/M1_data_cleaning.ipynb) · [`data/cleaned/`](data/cleaned/) · [`results/m1/`](results/m1/) | Cleaning workflow, reusable cleaned tables, and quality summary |
| M2 — Unit economics | [`notebooks/M2_unit_economics.ipynb`](notebooks/M2_unit_economics.ipynb) · [`results/m2/`](results/m2/) | Night/day, city, hour-band, and store-night economics |
| M3 — Business questions | [`notebooks/M3_business_questions.ipynb`](notebooks/M3_business_questions.ipynb) · [`results/m3/`](results/m3/) | Answers to the 12 questions and supporting result tables |
| M4 — Experiment analysis | [`notebooks/M4_experiment_analysis.ipynb`](notebooks/M4_experiment_analysis.ipynb) · [`results/m4/`](results/m4/) | Experiment effects, randomization checks, and weekly trends |
| M5 — Dashboard | [`dashboard/app.py`](dashboard/app.py) · [`notebooks/M5_dashboard.ipynb`](notebooks/M5_dashboard.ipynb) · [`dashboard/`](dashboard/) | Streamlit app and the bundled files it reads; the notebook checks the bundle |
| M6 — CFO memo | [`report/memo/`](report/memo/) — [`PDF`](report/memo/M6_CFO_Memo.pdf) · [`LaTeX source`](report/memo/M6_CFO_Memo.tex) | One-page decision memo |
| M7 — AI judgment | [`report/ai-judgement/`](report/ai-judgement/) — [`PDF`](report/ai-judgement/M7_AI_Judgment.pdf) · [`LaTeX source`](report/ai-judgement/M7_AI_Judgment.tex) | How AI was used, checked, and where it was wrong |
| Bonus analysis | [`notebooks/bonus_analysis.ipynb`](notebooks/bonus_analysis.ipynb) · [`results/bonus/`](results/bonus/) | Supplementary analysis and its output index and tables |
| Source data | [`data/raw/`](data/raw/) | Original challenge files used by the analysis notebooks |

**To reproduce the analysis:** run M1 first, then M2, then M3 and M4. The bonus notebook needs M1’s cleaned tables but rebuilds its economics itself. M5 is separate from the analysis run and uses the bundled dashboard files. See [Notebook run order](#notebook-run-order) for setup details.

## Decision in brief

Keep night delivery only where order density has a credible path to covering store costs; **do not scale blanket free delivery**. Night orders produce positive variable contribution before the fixed night-store cost, but lose money after it. Free delivery lifts night order frequency, yet the lift fades by week 8 and treatment users generate less contribution.

| Finding | Result |
| --- | ---: |
| Clean delivered orders, all 16 weeks | 316,981 |
| Post-launch night orders | 29,343 (16.89% of delivered orders) |
| Night contribution per order, after store cost | **-Rs 21.52** |
| Day contribution per order | +Rs 97.17 |
| Worst night contribution by city | Hyderabad, -Rs 52.14/order |
| Free-delivery lift in night orders per assigned user | +14.86% |
| Free-delivery effect on night contribution per assigned user | -Rs 19.17 |

The full recommendation is to improve density selectively, using Bengaluru as the closest-to-break-even benchmark. Hyderabad and Gurugram need much larger improvements before expansion. See the [M6 one-page CFO memo](report/memo/M6_CFO_Memo.pdf) for the decision and risks.

## Deliverables

- [Live Streamlit dashboard](https://zippto-night-owl-yujrmze4w8hdqxcvgbfght.streamlit.app)
- [Final analysis report (PDF)](report/final/Zippto_Night_Owl_Final_Report.pdf)
- [M6 CFO decision memo (PDF)](report/memo/M6_CFO_Memo.pdf)
- [M7 AI judgment (PDF)](report/ai-judgement/M7_AI_Judgment.pdf)
- [M1 data-cleaning notebook](notebooks/M1_data_cleaning.ipynb)
- [M2 unit-economics notebook](notebooks/M2_unit_economics.ipynb)
- [M3 business-questions notebook](notebooks/M3_business_questions.ipynb)
- [M4 experiment notebook](notebooks/M4_experiment_analysis.ipynb)
- [M5 dashboard notebook](notebooks/M5_dashboard.ipynb)
- [Bonus analysis notebook](notebooks/bonus_analysis.ipynb)

## Definitions and method

- **Night** means orders placed from 00:00 to 03:59 **IST**. **Day** means all other hours.
- **Since launch** means orders on or after 28 September 2026, 00:00 IST.
- Business-question and unit-economics analyses use cleaned, delivered orders. Refund transactions are linked to their base orders for net-GMV and refund-rate calculations.
- Contribution is calculated as `0.22 × (GMV − discount) + delivery fee − rider cost − packaging cost − allocated night-store cost`. The 22% goods margin and cost inputs come from the supplied cost sheet.
- Each night-enabled store incurs **Rs 2,300 per store-night**. The analysis accounts for the fixed cost across the complete store-night calendar, rather than treating it as a cost only when orders arrive.
- Experiment outcomes are calculated at assigned-user level, retaining zero-order users. The readout checks pre-period balance, confidence intervals, statistical significance, and weekly changes.

## Data quality (M1)

| Issue | Before | Treatment | After / analytical result |
| --- | --- | --- | --- |
| Duplicate order IDs | 3,702 duplicate IDs (7,404 rows involved) | Normalize city and timestamps, confirm duplicate transaction fields match, then keep one row per order ID | 3,702 extra rows removed |
| City spelling variants | 13 raw spellings | Map spelling variants to canonical city names | 4 cities; 102,359 rows standardized |
| Mixed UTC and IST timestamps | 102,224 UTC timestamps | Convert UTC timestamps from `legacy_pos` to IST; retain local app timestamps as IST | One consistent IST analysis timestamp |
| Refund transactions | 10,128 raw refund rows (10,005 unique refund rows) | Retain negative refund records and link them using the base order ID | Included in refund and net-GMV calculations, not counted as delivered orders |
| Test orders | 917 raw test rows (900 unique test IDs) | Exclude test orders from business and experiment analyses | No test orders in the analytical population |
| Delivered population | 340,249 raw order rows | Apply the cleaning and exclusions above | 335,647 non-test transactions, including 316,981 delivered orders and 8,661 cancelled rows |

Customer, rider, store, experiment-assignment, and rider-cost files had no reported data-quality issues. The canonical detailed before/after counts are generated by M1 at [`results/m1/m1_quality_summary.csv`](results/m1/m1_quality_summary.csv); the cleaning workflow is in the [M1 notebook](notebooks/M1_data_cleaning.ipynb).

## Answers to the 12 business questions

All answers are for cleaned, delivered orders unless stated otherwise. The complete answer table, including the query used for each answer, is [`results/m3/m3_answer_table.csv`](results/m3/m3_answer_table.csv).

| # | Question | Answer |
| ---: | --- | --- |
| 1 | Delivered orders after cleaning, all 16 weeks | **316,981** |
| 2 | Net GMV by city since launch, ranked | Bengaluru Rs 32,123,771.74; Mumbai Rs 29,164,027.49; Gurugram Rs 17,017,372.66; Hyderabad Rs 16,815,852.52 |
| 3 | Night share since launch | **16.8904%** |
| 4 | Night and day AOV since launch | Night Rs 475.08; day Rs 575.30 |
| 5 | Night and day on-time rate | Night 80.3122%; day 66.5840% |
| 6 | Night and day contribution per order | Night -Rs 21.52; day +Rs 97.17 |
| 7 | City with the most negative night contribution per order | Hyderabad, **-Rs 52.14** |
| 8 | Night repeat rate | **85.7159%** (7,687 of 8,968 night customers placed 2+ night orders) |
| 9 | Refund rate | Night 2.7188%; day 1.8104% |
| 10 | Duplicate order rows removed | **3,702** |
| 11 | Raw rows with UTC timestamps | **102,224** |
| 12 | Night orders per assigned user, free delivery vs control | 0.746706 vs 0.650129; **+14.8550% lift** |

## Unit economics (M2)

| Post-launch measure | Night | Day |
| --- | ---: | ---: |
| Delivered orders | 29,343 | 144,383 |
| Gross GMV | Rs 13,940,154.26 | Rs 83,063,651.18 |
| Net revenue contribution before operating costs | Rs 3,336,581.57 | Rs 20,067,264.76 |
| Rider cost | Rs 1,701,894 | Rs 5,026,270 |
| Packaging cost | Rs 205,401 | Rs 1,010,681 |
| Allocated night-store cost | Rs 2,060,800 | Rs 0 |
| Total contribution | **-Rs 631,513.43** | **Rs 14,030,313.76** |
| Contribution per order | **-Rs 21.52** | **+Rs 97.17** |

Night orders have positive variable contribution of about **Rs 48.71/order** before store costs. Across 896 post-launch store-nights, allocated store cost totals Rs 2,060,800. At the observed variable contribution, estimated break-even is about **42,308 night orders** over the same period (44.2% above observed volume), assuming costs and per-order economics remain unchanged. This is a scenario, not a demand guarantee.

| City | Night orders | Night contribution / order |
| --- | ---: | ---: |
| Bengaluru | 10,070 | -Rs 1.77 |
| Mumbai | 8,973 | -Rs 9.41 |
| Gurugram | 5,239 | -Rs 50.65 |
| Hyderabad | 5,061 | -Rs 52.14 |

Contribution by IST hour band:

| Hour band | Contribution per order |
| --- | ---: |
| 00:00–03:59 | -Rs 21.52 |
| 04:00–07:59 | +Rs 98.44 |
| 08:00–11:59 | +Rs 97.48 |
| 12:00–15:59 | +Rs 98.88 |
| 16:00–19:59 | +Rs 97.48 |
| 20:00–23:59 | +Rs 95.17 |

The loss is concentrated in the 00:00–04:00 band. See [`results/m2/`](results/m2/) for city-, hour-, and store-level outputs.

## Experiment readout (M4)

The experiment included 21,098 free-delivery users and 20,902 control users. Measured pre-period characteristics were balanced (largest absolute standardized mean difference: 0.031). User-level outcomes include zeros for users who did not order at night.

| Outcome | Free delivery | Control | Effect (95% CI) | p-value |
| --- | ---: | ---: | ---: | ---: |
| Night conversion | 21.53% | 21.18% | +0.353 percentage points (-0.431 to +1.137 pp) | 0.377 |
| Night orders per assigned user | 0.7467 | 0.6501 | +0.0966 (0.0670 to 0.1262) | < 0.001 |
| Night AOV among night-ordering users | Rs 475.54 | Rs 474.54 | +Rs 0.99 (-Rs 4.21 to +Rs 6.19) | 0.708 |
| Night contribution per assigned user | -Rs 24.58 | -Rs 5.41 | -Rs 19.17 (-Rs 20.50 to -Rs 17.84) | < 0.001 |
| All-order contribution per assigned user | Rs 311.97 | Rs 326.13 | -Rs 14.16 (-Rs 20.39 to -Rs 7.93) | < 0.001 |

The frequency effect fades over time: relative lift falls from 36.57% in week 1 to approximately zero in week 8. The treatment increases night ordering frequency but does not significantly change conversion or AOV, and it reduces contribution per assigned user. Results and balance checks are in [`results/m4/`](results/m4/).

## Dashboard

The live dashboard includes filters for city, IST hour band, week, and experiment group; KPI cards for orders, GMV, AOV, contribution per order, repeat rate, and on-time rate; weekly trends; and city-to-store-to-order drill-down. Its GMV and AOV are explicitly **gross** measures; refund-adjusted metrics are reported separately in the analysis.

## Reproduce the project locally

The repository includes the raw challenge files in `data/raw/`, so you do not need to download or manually place the source data. Use Python 3.11, clone the public repository, and run commands from its root directory. The workflow below creates an isolated environment, installs the dashboard and analysis dependencies, and opens Jupyter:

```bash
git clone https://github.com/swapnilmondal980-droid/zippto-night-owl.git
cd zippto-night-owl
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt "pandas>=2.2" numpy scipy statsmodels jupyterlab ipykernel
jupyter lab
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1` instead of `source .venv/bin/activate`. If PowerShell blocks activation, use the Python executable inside `.venv` directly, for example `.venv\Scripts\python -m pip install ...` and `.venv\Scripts\jupyter lab`.

In Jupyter, open each notebook under `notebooks/` and use **Run → Run All Cells**, from top to bottom. Run them in this order:

1. [M1 — Data cleaning](notebooks/M1_data_cleaning.ipynb): reads `data/raw/` and regenerates the canonical tables in `data/cleaned/` and the quality outputs in `results/m1/`.
2. [M2 — Unit economics](notebooks/M2_unit_economics.ipynb): uses M1’s cleaned tables and writes economics outputs to `results/m2/`.
3. [M3 — Business questions](notebooks/M3_business_questions.ipynb) and [M4 — Experiment analysis](notebooks/M4_experiment_analysis.ipynb): use M1/M2 outputs and write to `results/m3/` and `results/m4/`.
4. [Bonus analysis](notebooks/bonus_analysis.ipynb): uses M1’s cleaned tables, rebuilds economics without requiring M2, and writes to `results/bonus/`.
5. [M5 — Dashboard checks](notebooks/M5_dashboard.ipynb): validates the compact files bundled in `dashboard/`; it is independent of the M1–M4 run order.

Run all cells in a notebook before moving to the next one. Running M1–M4 or the bonus notebook regenerates their corresponding output files. The notebooks locate the project by its `data/` folder, so start Jupyter from the repository root (as above) or open the notebooks from `notebooks/`.

The notebooks include saved outputs from a successful run. Jupyter collapses code-cell outputs by default to keep the notebooks compact; use a cell's output toggle to reveal its results. Running cells again refreshes their saved outputs.

Some wide notebook tables shorten long cell values with ellipses for display. The full values are saved in the corresponding result files: M1 quality details in [`results/m1/m1_quality_summary.csv`](results/m1/m1_quality_summary.csv), all 12 M3 answers and queries in [`results/m3/m3_answer_table.csv`](results/m3/m3_answer_table.csv), and the bonus ask-the-data examples in [`results/bonus/22_ask_data_examples.csv`](results/bonus/22_ask_data_examples.csv).

To launch the dashboard locally after installing the dependencies:

```bash
streamlit run dashboard/app.py
```

The app uses the compact data files already in `dashboard/`, so rebuilding them is not normally required. To regenerate that bundle after running M1, run `python dashboard/prepare.py data/cleaned` from the repository root.

The report PDFs are included in `report/`. To rebuild them from the LaTeX sources, install a LaTeX distribution with the packages used by each source and run `pdflatex -interaction=nonstopmode -halt-on-error <source>.tex` from that source’s directory. Run it twice for the final report to refresh its table of contents; compile `report/memo/M6_CFO_Memo.tex` before the final report because the report includes the M6 PDF. Compile `report/ai-judgement/M7_AI_Judgment.tex` separately for the M7 PDF. The committed PDFs can be read without installing LaTeX.

## Bonus work and limitations

- Checked whether night users also changed daytime ordering; the analysis does not establish a clear daytime-order effect.
- Built a four-week night-demand forecast and backtest. A last-week baseline had 55-order MAE and 1.53% MAPE on the held-out backtest; the forecast is directional and based on a short history.
- Added city/store break-even, store utilization, retention, treatment heterogeneity, sensitivity, and sample “ask the data” outputs under [`results/bonus/`](results/bonus/).
- The repository includes example ask-the-data outputs, not a live natural-language chat interface.
- AI assisted with analysis structure, Python code, debugging, and the Streamlit dashboard. Results were checked by rerunning calculations, reconciling output tables, checking formulas and data counts, and testing the dashboard. One concrete AI error was generating incorrect filenames and relative paths for the dashboard data; these were corrected after checking against the actual files.
- The experiment observes only eight post-launch weeks. User-level confidence intervals may understate uncertainty from shocks shared across stores, cities, or dates.
- The break-even scenario assumes the existing store cost is fixed and that per-order economics, capacity, and service quality hold as demand grows. It does not include corporate overhead or establish long-term customer lifetime value.

## Repository map

| Path | Contents |
| --- | --- |
| `dashboard/` | Streamlit app, compact dashboard data, and data-preparation script |
| `data/raw/` | Original challenge datasets and questions |
| `data/cleaned/` | Cleaned analytical tables and M1 quality summary |
| `notebooks/` | M1–M5 and bonus analysis notebooks |
| `report/` | Final report, CFO memo, and AI-judgment PDF/source files |
| `results/m1/`–`results/m4/` | Data-quality, unit-economics, business-question, and experiment outputs |
| `results/bonus/` | Forecast, break-even, retention, guardrails, and supplementary analyses |
| `requirements.txt` | Python dependencies for the dashboard |

The analysis notebooks read and write data under `data/` and `results/`. The dashboard has its own bundled compact inputs and is independently runnable using the steps above.
