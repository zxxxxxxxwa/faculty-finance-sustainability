# Earmarked full-time hiring, staffing and classroom coverage in California community colleges

[English](readme.md) · [中文](readme_cn.md)

## 1. Research and scope

How closely does hiring supported by state appropriations track full-time faculty headcount, regular instructional pay and the student workload taught exclusively by full-time faculty? The study links 72 public community college districts. It compares hiring associations by initial faculty obligation slack and prior enrollment growth, decomposes the change in teaching share, and tests headcount and pay slopes against one. The estimates describe district-level associations. They cannot identify the causal effect of a grant or trace an individual job.

**Start with Section 4A to regenerate all tables and figures from archived results.** Section 4B recomputes the estimates offline. Section 4C adds extraction from original documents and the independent PDF check. This release covers Figures 1–4, Table 1, Figure S1 and Tables S1–S7.

## 2. Repository and environment

```text
.
├── readme.md, readme_cn.md, requirements.txt
├── data/
│   ├── districts.csv
│   └── state.csv
├── code/
│   ├── sources.csv, extract.py, accounts.py
│   ├── metrics.py, estimation.py, analyze.py
│   ├── replicate.py, matched.R, quota_pdf.R
│   ├── tables.py, render_figures.py, paperfig.mplstyle
│   └── paths.py, records.py, verify.py, requirements-figures.txt
└── results/
    ├── estimates.csv, metrics.csv, summary.csv
    ├── family_inputs.csv, holm.csv
    └── replication.csv, pdf_checks.csv
```

- `data/districts.csv` joins selected source fields and switching status by three-digit MIS district code. Read `code` and `omit` as text to preserve leading zeros. `data/state.csv` contains the four statewide inputs to the equivalence margin. All required processed inputs are included.
- `code/paths.py` confines outputs, plotting caches and temporary files to `build/`. `code/records.py` selects archived or recomputed rows. Running the commands again replaces the corresponding generated files. `data/` and `results/` remain unchanged.
- `results/` holds selected published estimates, plot inputs, adjustment inputs and R comparisons. Section 6 gives the row keys. Generated figures, table exports and source publications are excluded.

Run from the repository root in a POSIX shell. Tested on Linux with Python 3.12.3. Use an isolated environment to avoid mixing NumPy 2 with older binary extensions. Leave assertions enabled.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
```

Python handles CSVs, estimation, tables and graphics. Raw extraction uses pdfplumber, pdfminer.six, xlrd and Poppler `pdftotext` (24.02.0). R checks use `Rscript` (base R 4.3.3). For Debian/Ubuntu, the corresponding tools are in `poppler-utils` and `r-base-core`. No TeX installation, GPU, model weights or extra R packages are required.

For the Chinese figure labels, install [Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC) Regular and Bold as system or user fonts, preferably `NotoSansSC-Regular.ttf` and `NotoSansSC-Bold.ttf`. On Linux run `fc-cache -f` after installation and check `fc-match "Noto Sans SC"`. The default environment renders with Matplotlib 3.11.2. The publication used a separate Linux plotting environment with Matplotlib 3.6.3, NumPy 1.26.4 and SciPy 1.11.4. `code/requirements-figures.txt` records those versions for a separate interpreter with compatible packages. Do not install both sets into one environment.

## 3. External sources and fields

Only the source rebuild and independent PDF extraction need external data. Choose a directory outside the repository, shown as `../raw`. [The file manifest](code/sources.csv) gives all 153 relative paths, recorded download URLs and SHA-256 digests. Save each PDF from the links below under the indicated name. The portal requires a separate selection for each workbook. Year suffixes denote the **starting year** of the academic or fiscal year. PDF page numbers count from the first physical page.

| File under `../raw` | Source, edition and use |
|---|---|
| `academic_2022_23.pdf` | [CCCCO Academic Hiring Report 2022–23](https://www.cccco.edu/wp-content/uploads/2024/08/2022-23-academic-hiring-report-8-1-24-a11y.pdf), accessible edition, August 2024. Baseline FTES, sections, cumulative spending and headcount. |
| `academic_2023_24.pdf` | [CCCCO 2023–24 v1.2](https://www.cccco.edu/wp-content/uploads/2025/07/2023-24-academic-hiring-report-1.2-a11y.pdf). Annual support and hires, year-end balances, first-year FTES and staffing. |
| `academic_2024_25.pdf` | [CCCCO 2024–25 v1.2](https://www.cccco.edu/wp-content/uploads/2026/09/2024-25-academic-hiring-report-1.2-a11y.pdf). Endline teaching, appropriations, spending, hires, departures and staffing. |
| `fon_2022.pdf` | [CCCCO Fall 2022 FON, 18 Nov](https://www.cccco.edu/wp-content/uploads/2022/11/final-fall-2022-ftf-11.18.22-a11y.pdf). Minimum `a22` and reported `b22` full-time faculty equivalents. |
| `mis_codes.pdf` | [CCCCO MIS Appendix A](https://www.cccco.edu/wp-content/uploads/2020/02/appadistrictcollcodes-tfa-ada.pdf). District codes, matched to normalized names using `ALIASES` in `code/extract.py`. |
| `transition_roster.pdf` | [Ferguson & Servin, ACBO Institute I, April 2026](https://www.acbo.org/files/Institute/2026/4-10/ACBO_Institute_I_-_CCC_Chancellor%27s_Office_Panel.pdf), p. 97. `sw24=1` for 2024–25 P2 or R1 only. |
| `deepening/fiscal2026.pdf` | [CCCCO FTES Report 2026 v1.3](https://www.cccco.edu/wp-content/uploads/2026/10/2026-full-time-equivalent-student-ftes-1.3-a11y.pdf). Actual Reported FTES totals `actual21` through `actual24` for enrollment controls. |
| `deepening/cft_ft23.pdf`, `deepening/cft_ft24.pdf` | CFT Full-Time Faculty Salary Comparisons, final [2023–24](https://www.cft.org/sites/main/files/file-attachments/cft_full-time-cc-faculty-salaries-2023-24_final.pdf?1720022660) and [2024–25](https://www.cft.org/sites/main/files/file-attachments/cft_full-time-cc-faculty-salaries-2024-25_final.pdf?1755291975), pp. 3–4. Local annual master's starting and step 6 salaries, `step1` and `step6`, in USD. |
| `deepening/ccfs/ccfs_CCC_YYYY.xls` | [CCCCO Annual Reports, CCFS-311](https://fiscalportal.cccco.edu/Reports/AnnualReports). Actual unrestricted General Fund S11 `s1100` and academic salary total `s1000`, main schedule `act1000`, state `act8600` and local `act8800` revenue, all USD. |

CCCCO is the California Community Colleges Chancellor’s Office. CFT is the California Federation of Teachers. FTES measures course-taking volume in full-time equivalent students. The hiring reports supply teaching shares and the fiscal FTES report supplies enrollment changes.

In the portal choose each district `CCC` from the manifest and each actual fiscal year 2023–24 and 2024–25. Select **Download Excel** for the district master report, then rename the original Excel export using `YYYY` = 2023 or 2024, e.g. `deepening/ccfs/ccfs_020_2023.xls`. Expect 72 × 2 files. Keep the original binary XLS format. `code/accounts.py` checks the year, district and account cells.

The 2023–24 and 2024–25 hiring reports begin the relevant three-page tables on pp. 10, 13, 19, 22 and 43. Add five pages for 2022–23. `A` is the annual allocation, `A_total` cumulative receipts, `used` cumulative expenditure, `H_prior` prior hires, `H` current hires, `sep_total` cumulative exits, `H_end` reported net balance, `head` end-June full-time headcount and `left` departures. `T/F/I` are total, exclusively full-time and full-time-inclusive FTES. `N/Q/K` are the corresponding section counts. Joint teaching enters through the published inclusive totals.

## 4. Reproduction paths

### A. Export the published results

```bash
python code/tables.py
python code/render_figures.py
```

Both commands read `results/`. The first uses only the Python standard library and creates `build/tables/1.csv` and `build/tables/S1.csv` through `build/tables/S7.csv`, in paper order with compact row identifiers and the paper's numeric precision. The second writes five PDFs under `build/figures/`. Use `--format svg` for editable SVG or `--format png --dpi 600` for PNG. The optional publication environment can run the same plotting script independently. On the tested Linux host the system packages were accessible with `python3 -s code/render_figures.py` outside the virtual environment.

The five filenames in paper order are `fig1_quota.pdf`, `fig2_decomposition.pdf`, `fig3_staff_pay.pdf`, `fig4_enrollment.pdf`, `figS1_support_influence.pdf`.

### B. Recompute from included inputs

```bash
python code/analyze.py
python code/verify.py
python code/tables.py --fresh --skip-s7
python code/render_figures.py --fresh
python code/replicate.py
python code/verify.py --r matched
```

1. `code/analyze.py` reads both files under `data/` and `results/family_inputs.csv`. It writes `build/metrics.csv`, `build/summary.csv`, `build/estimates.csv` and `build/holm.csv`. `code/verify.py` compares them to their archived counterparts by key and checks the four worst deletions.
2. `--fresh` reads recomputed results. `--skip-s7` leaves S7 untouched. Use A for archived S7 or C for a full new comparison. The final two commands are optional and require R. `code/replicate.py` runs `code/matched.R` on the matched inputs, compares 213 R rows in `build/r_matched.csv` to the Python estimates and writes `build/replication.csv`.

### C. Rebuild and check against the source documents

```bash
RAW=../raw
python code/extract.py "$RAW"
python code/analyze.py --rebuilt
python code/replicate.py --rebuilt --raw "$RAW"
python code/verify.py --rebuilt --r full
python code/tables.py --fresh
python code/render_figures.py --fresh
```

`code/extract.py` verifies hashes before parsing and writes `build/data/districts.csv` and `build/data/state.csv`. `--rebuilt` selects those inputs. For reviewed revisions, `--allow-revised` on extraction skips hash verification only. Revised sources can change the output or fail structural checks.

`--raw` adds `code/quota_pdf.R`. It independently reads the three hiring PDFs, FON and transition roster via Poppler, compares 72 source and derived records, fits the original quota contrast, ST and BM, and checks all 60 original single deletions. It adds `build/r_pdf.csv` and `build/pdf_checks.csv`. Full `build/replication.csv` has 216 rows. The optional command below checks the numeric cells of the generated tables if you have the corresponding `main.tex` and `supplementary_material.tex` side by side in `../paper`. Neither file is needed for A–C.

```bash
python code/verify.py --rebuilt --r full --tex ../paper
```

## 5. Samples, estimands and inference

`code/metrics.py` constructs the variables, `code/estimation.py` implements QR least squares, contrasts, HC3, HC2 with Bell–McCaffrey degrees of freedom, paired tests, TOST and Holm, and `code/analyze.py` defines the models. Districts have equal weight. State totals and Calbright are excluded from the 72. The statewide FON total used for the margin includes Calbright.

- **RQ1.** Seven `H23` dashes are missing. Split the 65 reporting districts at median slack 7.27% (ties low). Intersect the two observed ranges of `X = H23 / (A23 / 10⁶)`, hires per million dollars. The inclusive range 0.9125–20.1939 leaves 33 low and 27 high (`overlap2`), with 925 hires and $123,331,215. Use unrounded endpoints. `G = 10(b22−a22)/a22`, so one unit is 10 percentage points (pp). Regress `Y = S24−S22`, `S = 100F/T`, on an intercept, X, G, X×G, S22, T22/10⁴ and A23/10⁶ (53 residual df). The two group medians are 0.36% and 18.95%. For those positions, weight joint FTES by 0, 0.5 and 1 while fixing the baseline control. Use the larger endpoint TOST p.
- **RQ2.** For 2022–23 to 2024–25 compute `C = 100Q/N` and `R = (F/Q)/(T/N)`. For each district, `ΔS = mean(R)ΔC + mean(C)ΔR` with two-date arithmetic means. Growth is 100 times the natural log ratio in nonannualized log points. Compare `g(Q)−g(N) = g(C)` and `g(C)−g(R)` to zero. The inclusive variant substitutes K and I for Q and F.
- **RQ3.** Compare FY 2024–25 minus 2023–24. Require equal annual allocations within district and complete `H_end` and `head` with net balance no larger than headcount in either year (`stock_ok`, 70 districts, 68 residual df). Missing balances exclude 970 and 470. Use reported cumulative supported hires less cumulative exits (`H_end`), and regress changes in June headcount and `s1100 / step6` on the change in this balance with an intercept. The headcount slope minus one is −0.927 [−1.640, −0.214] for the remaining staff.
- **RQ4.** Use `S23−S22`. Add prior growth `100 ln(actual22/actual21)` rescaled from its 25th to 75th percentile (0.83 to 9.24 log points) and its interaction with X to RQ1 (51 residual df). Evaluate slopes at G=0. Hold reference positions and membership fixed before each deletion. Concurrent growth controls in RQ3 and RQ4 use 10 times the log ratio, a rescaling of growth by 1/10.

The symmetric TOST margin in pp is `100 × 150 × (488246.94 / 18706.2) / 911307.78 = 0.42961569…`. The annual statewide $150 million scales one additional hire per million to 150 hires. TOST uses the larger one-sided p. A pointwise 90% interval inside the bounds corresponds to an unadjusted 5% equivalence test. The wider intervals shown alongside them are pointwise 95% intervals. Two-sided t tests use residual df or n−1 for pairs. Holm families 0–4 have 170, 3, 17, 4 and 40 places. Adjusted p ≤ 0.05 is significant and 0.05 < p ≤ 0.10 is weaker evidence. Robustness checks use raw p.

## 6. Finding a figure, table or value

Paths below are relative to `results/`. Filter `estimates.csv` by `id, setting, parameter, weight, omit`. `beta` is the mean, slope or contrast, `se` its standard error, `lo90/hi90` and `lo95/hi95` the interval endpoints. `p` tests zero, `p_one` tests one and `p_tost` tests equivalence. Empty fields are inapplicable. `holm.csv` gives the eight reported adjustments. `summary.csv` contains sample counts, totals, comparison positions and the margin. `metrics.csv` contains district-level flags, changes, scatter coordinates and information shares. `code/tables.py` and `code/render_figures.py` read these data through `code/records.py`.

| Paper | Result rows, plot function and checks |
|---|---|
| Fig. 1a–b, S1A, S2A | `quota`, `O`. Main `low/high/difference` = −0.2068/−0.2054/+0.0015 pp, SE 0.0638, TOST 6.54×10⁻⁹, Holm 1.06×10⁻⁶. `ST` drops 13 switchers, `BM` uses HC2 and 4.69 effective df. |
| Fig. 1c–d, S1B, S2B | `quota`, `D1c`. Median gaps at weights 0/0.5/1 = +0.0027/+0.0007/−0.0014 pp. Joint p 0.0003512, Holm 0.0007024. Worst endpoint omission at weight 1 gives 90% CI [−0.3323, 0.4236], p 0.04741. |
| Fig. S1a–c | `support_influence` uses `complete, overlap2, sw24, xg_information`. Squared residualized interaction shares are 28.5% for Lake Tahoe and 28.1% for San Francisco. `delete1` gives 60 O and 120 D1c fits. The largest raw TOST p in each series omits Lake Tahoe (220). O estimates span −0.0167 to +0.0470. |
| Fig. 2a–e, S3–S4 | `decomposition`, `D2`. `main/ST/all/inclusive` n=60/47/72/60. `pp_cover24, pp_load24, ppS24` give −11.85, +5.03, −6.82 pp (51.94% to 45.12%). `gain_loss`=48, `slower`=58. `gQ24/gN24` = 8.42/33.16. `cover24/cmp24` = −24.74/−35.38 log points, Holm `D2a/D2b` = 8.64×10⁻¹⁴/4.87×10⁻¹⁵. |
| Fig. 3a–b, Table 1 | `staff_pay`, `D3b/D3d`, `main`. Totals `member_delta/stock_delta` = +747/+29 people. Slopes +0.073 persons and +0.338 local salaries. Holm against one = 0.02324 and 2.55×10⁻¹³. |
| Fig. 3c–d, S5 | `staff_pay`. Headcount `clean/fiscal` (50/70), pay `start/reconciled` (70/54), both `same_use` (39). `fiscal` adds initial headcount, local and state revenue changes in millions and concurrent FTES growth. `start` uses step 1. All six 95% upper limits are below one. |
| Fig. 4a–c, S6 | `enrollment`, `D4l`. Low/high +0.0750/−0.1050 pp, difference −0.1801 pp, TOST 0.002545 (Holm 0.09926), Holm against zero 1. `half` updates the baseline share too. `demand` adds concurrent growth (difference −0.1361). Worst of 60 `delete1` fits omits Redwoods (160), p 0.03614. |
| Table S7 | `replication.csv` and `pdf_checks.csv`. `code/replicate.py` maps R rows to Python using `selection`. `estimate_delta` is signed Python minus R before display rounding. S7 uses its absolute value and the relevant unadjusted p. `D2b` rows `a/b` are section and relative-load contributions. |

Read `g_hi` in G units (multiply by 10 for percent). `gain_loss` counts districts with rising F and falling S. `slower` counts those where Q grew more slowly than N. Figure 2d shows `load24`, growth of relative FTES per section. In Figure 3 the fitted mean bands use HC3 and the unit-slope line passes through the sample mean. Figure 4's `half` assigns half of joint FTES to full-time faculty at both dates. The enrollment gap has only weak evidence for equivalence and no clear direction after correction. Rates of change, pp contributions and district totals use different units.

For `clean`, both net balances must reconcile, prior hires must carry forward, and the change in cumulative separations must reconcile to hires and the net change and lie between zero and total departures. Missing 2023 prior hires, current hires and cumulative separations are treated as zero only for this ledger test. `reconciled` requires positive pay both years and discrepancies between S11 and main academic salaries ≤ 0.1% of the latter. `same_use` takes differences in cumulative spending, requires nonnegative spending equal to the annual allocation each year and cumulative spending within cumulative receipts. Intersect these flags with `stock_ok`.

## 7. Method implementation and retained inputs

The contribution is the empirical comparison, calibrated equivalence bound and district decomposition in Section 5. The paper has no separate new prediction method, training split, weights, baseline competition or ablation experiment to rerun. All reported statistical procedures are deterministic. No training or method-comparison jobs were run.

`results/family_inputs.csv` retains only the identifiers and p values for the 226 other positions needed by Holm, from the original test registers. The 40-place family includes two reserved `D4r` entries at p=1. The 170-place family includes archived wild and pairs bootstrap tests (original seeds 20261213 and 20261214, 199999 and 99999 draws). Their p values were reused. The underlying exploratory analyses were excluded and were not independently rerun. Rebuilding the public inputs reproduces the reported adjustments **conditional on those archived p values**.

## 8. Verification and limits

- **Run and checked.** Verified all 153 source hashes against the local research copies, rebuilt the matched inputs and compared them to the original processed records. Ran both analysis paths, compared 72 district rows, the summary, 303 estimate rows including 240 deletions, and 8 adjustments. Ran both R checks. The PDF field and deletion maxima were 1.42×10⁻¹⁴ and 3.55×10⁻¹⁵. All 483 numeric or dash cells across the eight tables matched the TeX at display precision using archived and fully recomputed results. The check omits row labels and captions.
- **Precision and layout.** The original extension CSVs used 16 significant digits. Bypassing those intermediate conversions shifted four S7 absolute differences at floating-point scale. `csv_stage` and the export step retain the documented precision. Results can vary in the last digits across libraries. `verify.py` uses absolute/relative tolerances 2×10⁻¹⁰/10⁻¹⁰ for ordinary estimates and 10⁻²⁵/10⁻⁷ for p values. The optional TeX check is stricter at printed precision. The raw D4l p of 0.0395349103 rounds to 0.03953 in the text and 0.039535 in S6.
- **Figures.** All five regenerated PDFs matched the corresponding paper figures pixel for pixel after Poppler rasterization at 1800 pixels on the long edge in the publication environment. The default environment also generated all five, with small text placement differences. No PDF byte identity is assumed.
- **Access.** The links and hashes describe the research downloads. Live access, unchanged exports and redistribution rights were not verified. Credit CCCCO, CFT and the ACBO panel listed in Section 3 and consult their terms before reuse. No license is inferred here. If the exact files are unavailable, A and B remain usable. A fresh PDF check requires the five specified PDFs and a full source rebuild requires all 153 files.

