# Athar – Disability Funding Compass

**أثر — بوصلة تمويل الإعاقة**

A data analytics project that helps a nonprofit grants committee review how disability-related grants have been distributed, compare like-for-like portfolios, and explore transparent budget-allocation scenarios under a fixed budget, before any funding decision is made.

![Athar dashboard – portfolio and results view (Arabic interface)](files/phase2/dashboard-preview.jpg)

*The interactive Arabic dashboard: filters, headline indicators, regional count/amount shares and commitments by award year for the 170-grant comparison cohort.*

> **Qualified for the second stage of a data analytics hackathon** · Team Athar: [Ebdaa Btawi](https://github.com/EbdaaBtawi) & [Lama Alhefzi](https://github.com/Lama-Alhefzi) · Independent study on published open data. Not produced by, affiliated with, or endorsed by the funder.

### 🔗 [Open the live dashboard](https://ebdaabtawi.github.io/athar-disability-funding-compass/dashboard/) · [Project hub](https://ebdaabtawi.github.io/athar-disability-funding-compass/)

*Runs entirely in your browser (Python via WebAssembly). The first load downloads about 13 MB and may take a few seconds.*

**More:** [Run it locally](#installation-and-usage) · [Executive report, Arabic PDF](files/athar_submission/report/executive_report_ar.pdf) · [Presentation, PDF](files/phase2/athar-presentation.pdf) · [Demo video](files/phase2/athar-demo-ar.mp4) · [Arabic README](README_AR.md)

---

## Table of Contents

1. [Project Background and Problem Statement](#project-background-and-problem-statement)
2. [Project Objectives](#project-objectives)
3. [Data Source and Dataset Overview](#data-source-and-dataset-overview)
4. [Data Cleaning and Preprocessing](#data-cleaning-and-preprocessing)
5. [Exploratory Data Analysis](#exploratory-data-analysis)
6. [Funding Distribution Analysis](#funding-distribution-analysis)
7. [Budget Allocation Scenario Simulation](#budget-allocation-scenario-simulation)
8. [Interactive Dashboard](#interactive-dashboard)
9. [Key Findings and Results](#key-findings-and-results)
10. [Technologies and Tools](#technologies-and-tools)
11. [Repository Structure](#repository-structure)
12. [Installation and Usage](#installation-and-usage)
13. [Limitations and Considerations](#limitations-and-considerations)
14. [Data Source Attribution and License](#data-source-attribution-and-license)
15. [AI Usage Disclosure](#ai-usage-disclosure)
16. [Team and Hackathon Achievement](#team-and-hackathon-achievement)

---

## Project Background and Problem Statement

Grant committees often compare funding across regions or years using whatever totals are at hand. When portfolios that mix different programmes, eligibility rules and time periods are compared directly, the result can look like a regional imbalance when it is really a difference in **portfolio composition**.

**Decision question:** How can a nonprofit grants committee review the distribution of disability grants and test alternative allocation policies under a fixed budget, before the next funding round?

**Proposed decision support:** adopt comparisons that are scoped by programme and period, flag the differences that need context (duration, geographic scope, eligibility), and treat any reallocation simulation as a discussion tool, collecting needs and cost evidence before changing actual allocations.

## Project Objectives

- Use a real, openly licensed grants dataset from a UK foundation and keep the original file unchanged and fingerprinted (SHA-256).
- Define the disability scope from the funder's own classifications rather than inferring disability from free text.
- Document every cleaning step with its reason and the number of rows affected.
- Separate programmes and periods before comparing distributions.
- Build a transparent, budget-conserving allocation scenario and show its sensitivity.
- Verify all figures through an independent recalculation path.
- Deliver an interactive dashboard, an executive report, a presentation and a demo video for the committee audience.

## Data Source and Dataset Overview

| Item | Value |
|---|---|
| Publisher | Henry Smith Foundation (United Kingdom) |
| Registry | 360Giving GrantNav |
| Source file | `Henry-Smith-Charity-360Giving-Data-Jan-2012-July-2025.xlsx` ([link](https://henrysmith.foundation/wp-content/uploads/2025/06/Henry-Smith-Charity-360Giving-Data-Jan-2012-July-2025.xlsx)) |
| License | CC BY 4.0, as listed by the registry |
| Snapshot retrieved | 2026-10-30 |
| Coverage | Award dates 2012-01-10 to 2025-07-25 |
| Size | 8,065 grants × 22 columns |
| Currency | GBP, nominal amounts committed at award date |
| SHA-256 | `75d02623f2bc62073c299dfe65e077259ea888878c593099ff0dac0d4a401a4c` |

**Analysis cohorts** (defined in [`config.json`](files/athar_submission/config.json) and [`docs/methodology.md`](files/athar_submission/docs/methodology.md)):

| Cohort | Definition | Grants |
|---|---|---|
| Full source | All published grants | 8,065 |
| Disability scope | Source classifications *Disability* (515) or *Learning Disabilities* (319) | 834 (499 recipient IDs, £49,218,013) |
| Same period, all programmes | Disability scope, award years 2018–2024 | 346 |
| **Core comparison cohort** | All *Improving Lives* disability-scope grants, 2018–2024 | **170 grants · 133 recipients · £23,847,100** |
| 2025 supplements (kept separate) | *National Insurance Uplift* grants in 2025 | 51 (£202,790) |

The unit of analysis is one awarded grant. A full data dictionary is in [`files/athar_submission/docs/data_dictionary.md`](files/athar_submission/docs/data_dictionary.md) (Arabic).

## Data Cleaning and Preprocessing

All cleaning is performed by [`scripts/run_analysis.py`](files/athar_submission/scripts/run_analysis.py) and logged step by step in [`outputs/tables/cleaning_log.csv`](files/athar_submission/outputs/tables/cleaning_log.csv).

- **Original preserved:** the raw Excel file is never modified; its SHA-256 is checked on every run. Cleaned data is written to separate CSV files.
- **Headers:** trailing whitespace removed from one column name (`Beneficiary Location:Name `).
- **Text normalisation:** Unicode, line-break and edge whitespace normalised (e.g. 820 descriptions, 90 recipient names), with no fuzzy merging of organisations.
- **Category spelling:** the singular/plural variant *Holiday Grant → Holiday Grants* unified in the general classification (21 rows).
- **Mixed date formats:** Excel date cells and ISO text parsed together; any non-empty value that cannot be parsed raises an explicit error.
- **Integrity checks:** unique grant IDs, no duplicates, positive amounts, single currency (GBP). No rows are dropped.
- **Missing values stay missing:** e.g. 386 disability-scope grants have no published request amount; they are never filled with zero.
- **Zero durations:** 53 disability-scope grants have a zero planned duration; they are kept, but no monthly rate is computed for them.
- **Review flags instead of deletion:** large awards (22) and awards above the published request amount are retained with flags.

Derived columns include `award_year`, `is_disability_scope`, `is_supplement`, `is_national_scope`, `request_amount_published`, `award_exceeds_published_request` and `positive_duration`.

## Exploratory Data Analysis

The analysis profiles the disability portfolio by programme, year, region, recipient and data completeness. Outputs are in [`outputs/tables/`](files/athar_submission/outputs/tables) and [`outputs/figures/`](files/athar_submission/outputs/figures).

| Programme portfolio | Commitments by year (core cohort) |
|---|---|
| ![Programme portfolio](files/athar_submission/outputs/figures/01_programme_portfolio.png) | ![Core awards by year](files/athar_submission/outputs/figures/03_core_awards_by_year.png) |

Highlights from the disability scope (834 grants):

- The portfolio spans 15 programmes. The largest by count are *County* (314 grants, median £7,450), *Main Grant* (195, median £75,000) and *Improving Lives* (170, median £141,500). Programmes therefore differ greatly in grant size and purpose.
- Request-amount completeness varies by programme (e.g. *Main Grant* has no published request amounts; *Improving Lives* has 170 of 170), as shown in `05_request_data_completeness.png` and `request_completeness_by_programme_year.csv`.
- All 2025 records in scope are *National Insurance Uplift* supplements, so 2025 is reported separately and excluded from the core comparison.

## Funding Distribution Analysis

Within the core cohort, the analysis reports count share and amount share by beneficiary region, recipient concentration and year-by-year commitments.

![Core cohort regional shares](files/athar_submission/outputs/figures/02_core_region_shares.png)

- **Largest region:** London, 28 grants and 16.8% of committed amount.
- **Concentration:** the top 10 recipients hold 16.1% of the cohort amount; the largest single recipient holds 2.0%; HHI = 0.0093 (a descriptive concentration index, not a fairness test).
- **Award vs. request:** 59 of 170 grants exceed the published request amount. Values are kept as published; the data does not explain why.
- **Portfolio composition effect:** South East's share of grant *count* in 2018–2024 is:

| Comparison set (2018–2024) | South East share of grants |
|---|---|
| All disability programmes | 112 / 346 = **32.4%** |
| Excluding *County* programme | 31 / 234 = **13.2%** |
| *Improving Lives* only | 22 / 170 = **12.9%** |

*County* accounts for 81 of the 112 South East grants in that period. These are different cohorts, not a time series, and the difference describes portfolio composition only.

## Budget Allocation Scenario Simulation

A declared, linear policy scenario tests how much the regional distribution would move if part of each named region's historical amount were blended towards its share of grant counts, **within the same total budget**.

For named regions, with `B` = their combined amount, `a_i` = region amount, `n_i` = region grant count and `N` = total grants in those regions:

```
new_i = (1 − α) · a_i + α · B · n_i / N        α ∈ {0.10, 0.20, 0.30}
```

- National / UK-wide grants are held fixed (£1,062,100).
- A largest-remainder method rounds to whole pence, so the total remains exactly £23,847,100 in every scenario.
- α = 0.20 is an illustrative main example, not an estimated or learned parameter.

| α | Amount reallocated | Largest regional change | Budget difference |
|---|---|---|---|
| 10% | £89,861.96 | 3.09% | 0 pence |
| **20%** | **£179,723.92** | **6.17%** | **0 pence** |
| 30% | £269,585.89 | 9.26% | 0 pence |

![Policy sensitivity](files/athar_submission/outputs/figures/04_policy_sensitivity.png)

At α = 20%, the largest increases go to East Midlands (+£46,159; +6.17%), Wales (+3.20%), North West (+2.30%) and South East (+2.22%), and the largest decrease falls on North East (−£47,721; −3.92%). Full results are in [`scenario_region_allocations.csv`](files/athar_submission/outputs/tables/scenario_region_allocations.csv).

> **Important:** grant count is a policy assumption, **not** a measure of need. The scenario is a sensitivity test on a historical portfolio, not a recommendation to fund particular organisations or regions.

## Interactive Dashboard

An Arabic, right-to-left web dashboard ([`dashboard/`](dashboard)) built for the second stage of the hackathon. Its calculation engine, [`dashboard_core.py`](dashboard/dashboard_core.py), is plain Python (standard library only) and runs **inside the browser** through a bundled copy of [Pyodide 0.27.7](https://pyodide.org) (Python compiled to WebAssembly) in a Web Worker. JavaScript only renders the results and handles the interface. The dashboard works fully offline once served locally.

**Views:**

| View | Purpose |
|---|---|
| Portfolio & results | Headline indicators, regional count vs. amount shares, commitments by year |
| Programme comparison | Shows how programme mix changes regional shares (e.g. the *County* effect) |
| Scenario lab | Baseline, 10%, 20% and 30% scenarios on the fixed 170-grant cohort, with CSV download |
| Data quality | Request-amount completeness by programme, review flags and cleaning notes |
| Grant records | Searchable (recipient or grant ID), paginated record table with CSV export of the current selection |
| Methodology & sources | Definitions, formula, limitations and source links |

**Interactions:** choose one of three cohorts (core, same period, full disability scope), filter by programme, region, classification and year range, search, paginate and export. The scenario lab always uses the fixed core cohort and says so on screen.

The dashboard uses frozen scenario results produced by the original analysis code and re-checks them with `Decimal` arithmetic before display.

## Key Findings and Results

1. **Composition, not necessarily imbalance.** South East's share of disability grants in 2018–2024 drops from 32.4% across all programmes to 12.9% within *Improving Lives*, largely because the *County* programme contributes 81 of its 112 grants. Comparing across programmes without scoping would mislead a committee.
2. **The core cohort is not highly concentrated.** 170 grants to 133 recipients; the top 10 recipients hold 16.1% of commitments.
3. **Data gaps are significant and documented.** 386 disability-scope grants lack a published request amount and 53 have zero planned duration; these are reported, not imputed.
4. **Scenario sensitivity is modest and budget-neutral.** A 20% count-share blend moves £179,723.92 (0.75% of the budget), with no regional change above 6.17%, while the national allocation and total budget stay fixed.
5. **Reproducible and verified.** The pipeline re-runs from the raw file and passes 25 independent checks; the dashboard passes 156 checks against the analysis CSVs and 7 checks in the Pyodide runtime.

**Recommendation:** compare by programme and period, review flagged differences with context, and gather needs, population and cost data before changing actual allocations.

This project does **not** claim to prove funding inequality, identify unmet need, measure impact on individuals, or estimate savings.

## Technologies and Tools

| Area | Tools |
|---|---|
| Analysis pipeline | Python 3 (tested on 3.12), pandas, NumPy, openpyxl |
| Visualisation | matplotlib (static figures) |
| Arabic report generation | ReportLab, Pillow, arabic-reshaper, python-bidi, DejaVu Sans fonts |
| Independent verification | openpyxl + Python `decimal` (separate from the pandas path) |
| Dashboard engine | Python standard library (`csv`, `json`, `decimal`, `statistics`) running in Pyodide 0.27.7 / WebAssembly |
| Dashboard interface | HTML, CSS, vanilla JavaScript, Web Workers (no external chart library) |
| Dashboard checks | Python (`tools/verify_dashboard.py`), Node.js 18+ (`tools/verify_pyodide.mjs`) |
| Presentation and media | PPTX/PDF slides (LibreOffice for PDF export), FFmpeg for the demo video, Meta MMS TTS (`facebook/mms-tts-ara`) for synthetic Arabic narration |
| AI assistance | ChatGPT / Codex (see [AI Usage Disclosure](#ai-usage-disclosure)) |

No API keys, cloud services, SQL databases or Power BI are used.

## Repository Structure

The repository keeps the submission's original layout because the project hub, dashboard, launcher, verification scripts and SHA-256 manifests all reference these relative paths. Moving files would break links and integrity checks.

```
athar-disability-funding-compass/
├── README.md                      # This file (English)
├── README_AR.md                   # Original Arabic README for the final-stage package
├── index.html                     # Project hub page (Arabic), links to all deliverables
├── phase1.html                    # Stage-one submission page
├── style.css, phase2.css          # Styles for the hub pages
├── launch_athar.py                # Local server for the hub + dashboard (stdlib only)
├── launch_mac_linux.sh            # Launcher wrapper (macOS/Linux)
├── launch_windows.bat             # Launcher wrapper (Windows)
├── requirements.txt               # Points to the analysis dependencies
├── MANIFEST.sha256                # Checksums for the final-stage package
│
├── dashboard/                     # Interactive dashboard
│   ├── index.html, app.js, app.css
│   ├── worker.mjs                 # Web Worker that loads Pyodide and the engine
│   ├── dashboard_core.py          # Python calculation engine (filters, KPIs, exports)
│   ├── launch_dashboard.py        # Optional standalone launcher for the dashboard
│   ├── data/                      # portfolio.json (834 grants), scenarios.json, default snapshot
│   ├── fonts/                     # DejaVu Sans + license
│   └── vendor/pyodide/            # Bundled Pyodide 0.27.7 runtime + licenses
│
├── files/
│   ├── athar_submission/          # Stage-one analysis package (48 original files, unchanged)
│   │   ├── data_raw/              # Original Excel file from the funder
│   │   ├── data_clean/            # Cleaned CSVs: all grants, disability scope, core cohort
│   │   ├── scripts/               # run_analysis, build_report, verify_project, build_documentation, package_submission
│   │   ├── outputs/               # metrics.json, tables/, figures/, validation/
│   │   ├── report/                # Arabic executive report (8 pages, PDF)
│   │   ├── docs/                  # Methodology, data dictionary, source & license, rubric mapping
│   │   ├── submission/            # Submission form fields and presentation notes
│   │   ├── social/                # Project snapshot image and social post draft
│   │   ├── assets/fonts/          # DejaVu Sans + license
│   │   ├── ai_usage_log.md        # Original AI usage log
│   │   ├── config.json            # Cohort and scenario configuration
│   │   └── requirements.txt       # Pinned analysis dependencies
│   ├── phase2/                    # Final-stage deliverables
│   │   ├── athar-presentation.pptx / .pdf   # 12-slide presentation
│   │   ├── athar-executive-brief-ar.pdf      # One-page executive brief
│   │   ├── athar-demo-ar.mp4 (+ .srt, .vtt)  # ~4:20 demo video with subtitles
│   │   ├── dashboard-preview.jpg
│   │   └── docs/                  # Copy of the final-stage docs, linked from the hub page
│   ├── athar-executive-report-ar.pdf   # Copy of the report used by hub/dashboard links
│   ├── athar-project-snapshot.png      # Copy of the snapshot used by the stage-one page
│   └── athar-project-final.zip         # Stage-one package as submitted (download link on phase1.html)
│
├── docs/                          # Final-stage documentation (Arabic)
│   ├── METHODOLOGY_PHASE2_AR.md, CHANGELOG_PHASE2_AR.md
│   ├── AI_DISCLOSURE_AR.md, THIRD_PARTY_NOTICES.md
│   ├── SPEAKER_GUIDE_AR.md, RUBRIC_COVERAGE_AR.md, SUBMISSION_FIELDS_AR.md
│   ├── narration-script.json, narration/   # Narration script, model card and attribution
│   └── presentation-fonts/        # Noto Sans Arabic + license
│
├── tools/                         # Dashboard verification (CPython and Pyodide)
└── validation/                    # Verification results (dashboard, Pyodide, browser, video, presentation)
```

## Installation and Usage

The quickest option is the [live version on GitHub Pages](https://ebdaabtawi.github.io/athar-disability-funding-compass/dashboard/), which needs no setup.

### 1. Run the interactive dashboard locally (no dependencies)

Requirements: Python 3.10+ and a modern browser with WebAssembly and Web Worker support. No packages and no internet connection are needed.

```bash
git clone https://github.com/EbdaaBtawi/athar-disability-funding-compass.git
cd athar-disability-funding-compass
python launch_athar.py            # Windows: py launch_athar.py
```

Then open <http://127.0.0.1:8765/dashboard/> (it opens automatically). The project hub is at <http://127.0.0.1:8765/>. Use `--port 8766` to change the port, and press `Ctrl+C` to stop.

> The dashboard must be served over HTTP. Opening `index.html` directly from disk will not start the Web Worker or WebAssembly runtime.

### 2. Reproduce the original analysis

Requirements: Python 3.10+ (originally tested on 3.12; the `--skip-report` run and verification were also re-checked on 3.13 with the pinned versions).

```bash
cd files/athar_submission
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/run_analysis.py --skip-report   # cleaning, tables, figures, metrics
python scripts/run_analysis.py                 # same, and rebuilds the Arabic PDF report
python scripts/build_documentation.py          # regenerates documentation files
python scripts/verify_project.py               # independent verification (25 checks)
```

Running the analysis overwrites the files in `data_clean/` and `outputs/` with freshly computed versions. With `--skip-report`, these match the committed versions exactly; use `git status` / `git checkout` to compare or restore.

### 3. Verify the dashboard engine

```bash
python tools/verify_dashboard.py     # 156 checks against the analysis CSVs (stdlib only)
node tools/verify_pyodide.mjs        # optional: 7 checks inside Pyodide (Node.js 18+)
sha256sum -c MANIFEST.sha256         # optional: package integrity
```

## Limitations and Considerations

- **One funder, one country.** The data covers grants awarded by a single UK foundation. It does not represent all nonprofits, Saudi Arabia, or current (2026) conditions.
- **Awarded grants only.** Rejected applications are not included, so acceptance rates cannot be computed.
- **Commitments, not spending.** Amounts are nominal GBP commitments at award date and may cover several years; they are not annual spending and are not inflation-adjusted.
- **Grant count is not need.** The scenario uses grant counts as an explicit policy assumption. Measuring need or coverage requires population, service-demand, capacity and cost data.
- **Descriptive, not causal.** The analysis does not establish causality, discrimination, unfairness, savings or outcomes for individuals.
- **Disability scope follows the funder's classification.** Grants serving disabled people under other classifications are not captured.
- **Published values are kept as-is.** Awards above request amounts, missing request amounts and zero durations are flagged, not corrected.
- **Verification scope.** The "independent" verification is an independent calculation path, not an external human audit.
- **Language.** The dashboard, report and most documentation are in Arabic; this README provides an English overview.

## Data Source Attribution and License

**Data attribution:** Contains grants data published by **Henry Smith Foundation**, sourced through **360Giving GrantNav**, reused under the [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/) license as listed in the registry. Cleaning, subset selection, calculations, visualisations and policy simulations are independent work by Team Athar with AI assistance. No endorsement or partnership is implied. Details: [`files/athar_submission/docs/source_and_license.md`](files/athar_submission/docs/source_and_license.md).

**Changes to the data:** whitespace, date and type normalisation, one spelling unification, derived columns and review flags, and declared subsets. The original Excel file is included unchanged.

**Third-party components** (see [`docs/THIRD_PARTY_NOTICES.md`](docs/THIRD_PARTY_NOTICES.md)):

| Component | License | Notes |
|---|---|---|
| Pyodide 0.27.7 | MPL-2.0 (CPython: PSF License) | Unmodified, license files in `dashboard/vendor/pyodide/` |
| DejaVu Sans fonts | Bitstream Vera / DejaVu license | `dashboard/fonts/`, `files/athar_submission/assets/fonts/` |
| Noto Sans Arabic fonts | SIL Open Font License | `docs/presentation-fonts/` |
| Meta MMS TTS `facebook/mms-tts-ara` | CC BY-NC 4.0 | Used only to synthesise the demo video narration (non-commercial). Model weights are not included. See [`docs/narration/ATTRIBUTION.txt`](docs/narration/ATTRIBUTION.txt). |

**Project license:** no open-source license has been selected for the team's own code and documentation, so no `LICENSE` file is included and default copyright applies. The demo video's synthetic narration is subject to the non-commercial terms of the MMS model license.

## AI Usage Disclosure

AI assistance (ChatGPT / Codex) was used **substantially** throughout this project and is documented by the team:

- **Stage one** ([`files/athar_submission/ai_usage_log.md`](files/athar_submission/ai_usage_log.md)): AI helped interpret the competition brief, review public sources, choose the research question, and generate most of the Python code (including verification code), documentation, report text and social-post drafts. Team members did not write all of the code by hand.
- **Final stage** ([`docs/AI_DISCLOSURE_AR.md`](docs/AI_DISCLOSURE_AR.md)): AI built the dashboard engine, interface, filters, exports and verification scripts, and prepared the slides, executive brief, speaker guide and video. The narration voice is synthetic (Meta MMS), not a recording or clone of any person.
- **What AI did not do:** no grants, amounts or organisations were generated; all figures come from executing code on the published source file. No predictive or clinical model is used, and no automated decisions are made about any organisation or person.
- **Verification limits:** the automated checks (25 + 156 + 7) and the assistant's visual reviews reduce calculation errors, but they are not an independent human audit.

This README was also prepared with AI assistance from the project's own files, and its figures were checked against the project outputs.

## Team and Hackathon Achievement

- **Team:** Athar (أثر): **Ebdaa Btawi** ([@EbdaaBtawi](https://github.com/EbdaaBtawi)) and **Lama Alhefzi** ([@Lama-Alhefzi](https://github.com/Lama-Alhefzi)).
- **Achievement:** qualified for the **second stage** of a data analytics hackathon. The stage-one package (analysis, report, AI log) is in `files/athar_submission/`; the second-stage additions (dashboard, presentation, executive brief, demo video) are in `dashboard/`, `files/phase2/` and `docs/`.
- **Final-stage package date:** 20 November 2026.

---

*Independent study on open data. Findings describe a published grants portfolio and are intended to support, not replace, committee judgement.*
