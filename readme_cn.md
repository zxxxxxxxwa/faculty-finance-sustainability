# 加州社区学院的全职教师专项聘任、师资规模与课堂覆盖

[English](readme.md) · [中文](readme_cn.md)

## 1. 研究与交付范围

州专项支持的聘任与全职教师总人数、常规教学工资以及全职教师独立承担的修课量有多大对应关系？本研究连接 72 个公立社区学院学区的数据，按初始师资配额余量和事前招生增速比较聘任关联，分解独授份额变化，并检验人数和工资斜率是否等于 1。估计反映学区层面的统计关联，无法据此识别拨款的因果效应或追踪单个岗位。

**从第 4A 节开始，可用留存结果生成全部图表。** 第 4B 节可离线复算估计，第 4C 节增加原件提取和独立 PDF 核对。交付覆盖图 1–4、表 1、图 S1 和表 S1–S7。

## 2. 仓库与环境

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

- `data/districts.csv` 按三位 MIS 学区码连接筛选后的来源字段和出勤转换标记。将 `code`、`omit` 按文本读取以保留前导零。`data/state.csv` 保存等效界限用的四个州级输入。复算所需处理数据均已提供。
- `code/paths.py` 将输出、绘图缓存和临时文件限定在 `build/`。`code/records.py` 选择留存或复算结果行。重复执行会替换对应的生成文件，`data/` 和 `results/` 保持不变。
- `results/` 保存论文采用的估计、绘图输入、校正输入及 R 对照。第 6 节列出结果行的定位方式。交付不含已渲染图、制表导出副本或来源出版物。

在仓库根目录的 POSIX shell 中运行。测试环境为 Linux 和 Python 3.12.3。使用隔离环境，避免 NumPy 2 与旧二进制扩展混用。请保留断言检查。

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
```

Python 负责 CSV、估计、制表和绘图。原件提取需要 pdfplumber、pdfminer.six、xlrd 和 Poppler 的 `pdftotext`（24.02.0）。R 核对使用 `Rscript`（基础 R 4.3.3）。Debian/Ubuntu 中对应软件包为 `poppler-utils` 和 `r-base-core`。无需 TeX、GPU、模型权重或额外 R 包。

中文图注需安装 [Noto Sans SC](https://fonts.google.com/noto/specimen/Noto+Sans+SC) 常规和粗体系统或用户字体，优先使用 `NotoSansSC-Regular.ttf` 和 `NotoSansSC-Bold.ttf`。Linux 安装后运行 `fc-cache -f`，用 `fc-match "Noto Sans SC"` 确认。默认环境用 Matplotlib 3.11.2 绘图。原论文使用独立 Linux 绘图环境，含 Matplotlib 3.6.3、NumPy 1.26.4 和 SciPy 1.11.4。`code/requirements-figures.txt` 记录了这套版本，供能安装兼容包的独立解释器使用。两组依赖请分开安装。

## 3. 外部来源与字段

仅原件重建和独立 PDF 提取需要外部数据。请在仓库外另设目录，下文用 `../raw` 表示。[文件清单](code/sources.csv) 给出全部 153 个相对路径、记录的下载网址和 SHA-256 摘要。逐个打开下表 PDF 链接，按指定名称保存。财政门户的每份工作簿需分别选择。年度后缀表示学年或财年的**起始年**。PDF 页码从文件第一页算起。

| `../raw` 下的文件 | 来源、版本与用途 |
|---|---|
| `academic_2022_23.pdf` | [CCCCO 2022–23 学术聘任年报](https://www.cccco.edu/wp-content/uploads/2024/08/2022-23-academic-hiring-report-8-1-24-a11y.pdf)，2024 年 8 月无障碍版。基期 FTES、班次、累计支出和人数。 |
| `academic_2023_24.pdf` | [CCCCO 2023–24 v1.2](https://www.cccco.edu/wp-content/uploads/2025/07/2023-24-academic-hiring-report-1.2-a11y.pdf)。年度拨款与聘任、年末余额、首年 FTES 和人员。 |
| `academic_2024_25.pdf` | [CCCCO 2024–25 v1.2](https://www.cccco.edu/wp-content/uploads/2026/09/2024-25-academic-hiring-report-1.2-a11y.pdf)。末期授课、拨款、支出、聘任、离开和人员。 |
| `fon_2022.pdf` | [CCCCO 2022 年秋 FON，11 月 18 日版](https://www.cccco.edu/wp-content/uploads/2022/11/final-fall-2022-ftf-11.18.22-a11y.pdf)。最低要求 `a22` 和实报全职师资当量 `b22`。 |
| `mis_codes.pdf` | [CCCCO MIS 附录 A](https://www.cccco.edu/wp-content/uploads/2020/02/appadistrictcollcodes-tfa-ada.pdf)。学区代码，通过 `code/extract.py` 的 `ALIASES` 匹配规范化名称。 |
| `transition_roster.pdf` | [Ferguson 与 Servin，ACBO Institute I，2026 年 4 月](https://www.acbo.org/files/Institute/2026/4-10/ACBO_Institute_I_-_CCC_Chancellor%27s_Office_Panel.pdf)，第 97 页。仅 2024–25 P2 或 R1 记为 `sw24=1`。 |
| `deepening/fiscal2026.pdf` | [CCCCO 2026 年 FTES 报告 v1.3](https://www.cccco.edu/wp-content/uploads/2026/10/2026-full-time-equivalent-student-ftes-1.3-a11y.pdf)。招生变量使用财政实际 FTES 合计 `actual21` 至 `actual24`。 |
| `deepening/cft_ft23.pdf`, `deepening/cft_ft24.pdf` | CFT 全职教师薪级比较表，[2023–24](https://www.cft.org/sites/main/files/file-attachments/cft_full-time-cc-faculty-salaries-2023-24_final.pdf?1720022660) 和 [2024–25](https://www.cft.org/sites/main/files/file-attachments/cft_full-time-cc-faculty-salaries-2024-25_final.pdf?1755291975) 最终版，第 3–4 页。本区硕士起薪和第 6 档年薪 `step1`、`step6`，单位美元。 |
| `deepening/ccfs/ccfs_CCC_YYYY.xls` | [CCCCO 年度报表 CCFS-311](https://fiscalportal.cccco.edu/Reports/AnnualReports)。非限定一般基金 S11 实际常规教学工资 `s1100`、学术工资合计 `s1000`，总表 `act1000`、州收入 `act8600` 和地方收入 `act8800`，均为美元。 |

CCCCO 为加州社区学院系统总校长办公室，CFT 为加州教师联合会。FTES 指学生全时当量，用于衡量修课量。授课份额来自聘任年报，招生变化来自财政 FTES 报告。

在门户中按清单逐一选择学区 `CCC` 和实际财年 2023–24、2024–25。对学区主报表选择 **Download Excel**，将原导出文件按 `YYYY` = 2023 或 2024 重命名，例如 `deepening/ccfs/ccfs_020_2023.xls`。共 72 × 2 份，保持原二进制 XLS 格式。`code/accounts.py` 核查年度、学区和科目单元格。

2023–24 和 2024–25 年报相应表各占三页，依次始于第 10、13、19、22、43 页。2022–23 各加五页。`A` 为当年拨款，`A_total` 为累计到款，`used` 为累计支出，`H_prior` 为此前累计聘任，`H` 为当年聘任，`sep_total` 为累计离开，`H_end` 为列报净余额，`head` 为 6 月末全职总人数，`left` 为离开人数。`T/F/I` 分别为全部、全职独授及含合授的全职参与 FTES。`N/Q/K` 是对应班次数。合授通过公布的含合授合计纳入。

## 4. 复现路径

### A. 导出论文结果

```bash
python code/tables.py
python code/render_figures.py
```

两条命令均读取 `results/`。第一条只需 Python 标准库，按论文行序、简写行标识及原显示精度生成 `build/tables/1.csv`、`build/tables/S1.csv` 至 `build/tables/S7.csv`。第二条在 `build/figures/` 生成五个 PDF。使用 `--format svg` 导出可编辑 SVG，或用 `--format png --dpi 600` 导出 PNG。原论文绘图环境可独立运行同一绘图脚本。测试用 Linux 主机在虚拟环境外通过 `python3 -s code/render_figures.py` 使用系统包。

按论文顺序，五个文件依次为 `fig1_quota.pdf`、`fig2_decomposition.pdf`、`fig3_staff_pay.pdf`、`fig4_enrollment.pdf`、`figS1_support_influence.pdf`。

### B. 用所附数据复算

```bash
python code/analyze.py
python code/verify.py
python code/tables.py --fresh --skip-s7
python code/render_figures.py --fresh
python code/replicate.py
python code/verify.py --r matched
```

1. `code/analyze.py` 读取 `data/` 中的两份文件和 `results/family_inputs.csv`，写出 `build/metrics.csv`、`build/summary.csv`、`build/estimates.csv` 和 `build/holm.csv`。`code/verify.py` 按键与留存文件比较，并检查四组最不利删区。
2. `--fresh` 读取复算结果。`--skip-s7` 不写入 S7。留存 S7 可走 A，完整重新对照可走 C。最后两条可选命令需要 R。`code/replicate.py` 以匹配输入运行 `code/matched.R`，将 `build/r_matched.csv` 的 213 行 R 结果与 Python 估计比较，写出 `build/replication.csv`。

### C. 从原件重建和核对

```bash
RAW=../raw
python code/extract.py "$RAW"
python code/analyze.py --rebuilt
python code/replicate.py --rebuilt --raw "$RAW"
python code/verify.py --rebuilt --r full
python code/tables.py --fresh
python code/render_figures.py --fresh
```

`code/extract.py` 在解析前核验摘要，写出 `build/data/districts.csv` 和 `build/data/state.csv`。`--rebuilt` 选择重建输入。核查过来源修订后，可在提取命令加 `--allow-revised`，仅跳过摘要检查。修订版可能改变结果或无法通过结构检查。

`--raw` 增加 `code/quota_pdf.R`，用 Poppler 独立读取三份聘任年报、FON 和转换名单，比较 72 区来源及衍生记录，拟合原配额比较、ST 和 BM，并核对原比较的全部 60 次逐区剔除。新增 `build/r_pdf.csv` 和 `build/pdf_checks.csv`。完整 `build/replication.csv` 含 216 行。若另有对应的 `main.tex` 和 `supplementary_material.tex` 并置于 `../paper`，可用下列可选命令核对生成表的数值单元格。A–C 均无需这两份文件。

```bash
python code/verify.py --rebuilt --r full --tex ../paper
```

## 5. 样本、估计量和推断

`code/metrics.py` 构造变量，`code/estimation.py` 实现 QR 最小二乘、线性对比、HC3、结合 Bell–McCaffrey 自由度的 HC2、配对检验、TOST 和 Holm，`code/analyze.py` 定义模型。各区等权。72 区排除州合计和 Calbright。界限用的全州 FON 合计包含 Calbright。

- **RQ1。** `H23` 的 7 个短横线按缺报处理。65 个明报区按余量中位数 7.27% 分组（相等归低组），取两组 `X = H23 / (A23 / 10⁶)` 即每百万美元聘任数的取值交集。含端点区间 0.9125–20.1939 留下低组 33 区、高组 27 区（`overlap2`），共 925 项聘任、123,331,215 美元。计算用未舍入端点。`G = 10(b22−a22)/a22`，每单位为 10 个百分点。将 `Y = S24−S22`、`S = 100F/T` 中的 Y 对截距、X、G、X×G、S22、T22/10⁴、A23/10⁶ 回归（残差自由度 53）。两组余量中位数为 0.36% 和 18.95%。在这两个位置按 0、0.5、1 纳入合授 FTES，基期控制项固定。联合判断取两端较大的 TOST p。
- **RQ2。** 对 2022–23 至 2024–25 计算 `C = 100Q/N` 和 `R = (F/Q)/(T/N)`。各区按两期算术均值计算 `ΔS = mean(R)ΔC + mean(C)ΔR`。增速为自然对数比乘 100，单位为未年化对数点。分别将 `g(Q)−g(N) = g(C)` 与 `g(C)−g(R)` 同零比较。计入合授时以 K、I 替换 Q、F。
- **RQ3。** 按 2024–25 财年减 2023–24 财年计算。要求本区年度拨款相同，两期 `H_end` 和 `head` 完整且净余额均不超过总人数（`stock_ok`，70 区，残差自由度 68）。970 和 470 因缺年末余额排除。使用年报累计聘任减累计离开的净列报（`H_end`），分别将 6 月末人数和 `s1100 / step6` 的变化对净列报变化做含截距回归。人数斜率减一对应其余人员，值为 −0.927 [−1.640, −0.214]。
- **RQ4。** 使用 `S23−S22`。在 RQ1 模型中加入事前增速 `100 ln(actual22/actual21)` 按第 25 至第 75 百分位（0.83 至 9.24 对数点）标准化后的变量及其与 X 的交互项（残差自由度 51）。在 G=0 处计算斜率。逐区剔除前固定参照位置和入样范围。RQ3、RQ4 同期增速控制项使用对数比乘 10，相当于对数点增速的 1/10。

对称 TOST 界限为 `100 × 150 × (488246.94 / 18706.2) / 911307.78 = 0.42961569…` 个百分点。全州年度拨款 1.5 亿美元将每百万美元多 1 项聘任折算为 150 项。TOST 取两个单侧 p 中较大者。单项 90% 区间落在界内对应未校正的 5% 等效检验。与之同时列出的较宽区间是单项 95% 区间。双侧 t 检验使用残差自由度，配对时用 n−1。Holm 组 0–4 各有 170、3、17、4、40 个位置。校正 p ≤ 0.05 为显著，0.05 < p ≤ 0.10 为较弱证据。稳健性检查使用原始 p。

## 6. 图表与数值索引

下列路径相对于 `results/`。用 `id, setting, parameter, weight, omit` 筛选 `estimates.csv`。`beta` 是均值、斜率或差值，`se` 是标准误，`lo90/hi90`、`lo95/hi95` 是区间端点。`p` 检验零，`p_one` 检验一，`p_tost` 检验等效。空白表示不适用。`holm.csv` 给出 8 个报告的校正结果。`summary.csv` 保存样本数、合计、比较位置与界限。`metrics.csv` 保存逐区标记、变化、散点坐标和信息占比。`code/tables.py` 和 `code/render_figures.py` 经 `code/records.py` 读取这些数据。

| 论文位置 | 结果行、绘图函数与核查值 |
|---|---|
| 图 1a–b、表 S1A、S2A | `quota`，`O`。主设定 `low/high/difference` = −0.2068/−0.2054/+0.0015 个百分点，标准误 0.0638，TOST 6.54×10⁻⁹，Holm 1.06×10⁻⁶。`ST` 排除 13 个转换区，`BM` 用 HC2 和 4.69 有效自由度。 |
| 图 1c–d、表 S1B、S2B | `quota`，`D1c`。权重 0/0.5/1 的中位数比较差为 +0.0027/+0.0007/−0.0014 个百分点。联合 p 0.0003512，Holm 0.0007024。权重 1 最不利删区的 90% 区间 [−0.3323, 0.4236]，p 0.04741。 |
| 图 S1a–c | `support_influence` 使用 `complete, overlap2, sw24, xg_information`。交互项残差平方占比为 Lake Tahoe 28.5%、San Francisco 28.1%。`delete1` 包括 60 次 O 和 120 次 D1c 拟合。三组原始 TOST p 最大时均剔除 Lake Tahoe（220）。O 估计范围 −0.0167 至 +0.0470。 |
| 图 2a–e、表 S3–S4 | `decomposition`，`D2`。`main/ST/all/inclusive` 各 60/47/72/60 区。`pp_cover24, pp_load24, ppS24` 为 −11.85、+5.03、−6.82 个百分点（51.94% 至 45.12%）。`gain_loss`=48，`slower`=58。`gQ24/gN24` = 8.42/33.16。`cover24/cmp24` = −24.74/−35.38 对数点，Holm `D2a/D2b` = 8.64×10⁻¹⁴/4.87×10⁻¹⁵。 |
| 图 3a–b、表 1 | `staff_pay`，`D3b/D3d`，`main`。合计 `member_delta/stock_delta` = +747/+29 人。斜率为 +0.073 人、+0.338 份本区年薪。对 1 的 Holm 值分别为 0.02324 和 2.55×10⁻¹³。 |
| 图 3c–d、表 S5 | `staff_pay`。人数 `clean/fiscal`（50/70），工资 `start/reconciled`（70/54），两者 `same_use`（39）。`fiscal` 加入起初人数、以百万美元计的地方及州收入变化、同期 FTES 增速。`start` 使用起薪。六个 95% 区间上限均低于 1。 |
| 图 4a–c、表 S6 | `enrollment`，`D4l`。低位/高位 +0.0750/−0.1050 个百分点，差值 −0.1801 个百分点，TOST 0.002545（Holm 0.09926），对零 Holm 为 1。`half` 同步调整基期份额。`demand` 加同期增速（差值 −0.1361）。60 次 `delete1` 中最不利为剔除 Redwoods（160），p 0.03614。 |
| 表 S7 | `replication.csv` 和 `pdf_checks.csv`。`code/replicate.py` 的 `selection` 将 R 行匹配至 Python。`estimate_delta` 是显示舍入前 Python 减 R 的有符号差。S7 取其绝对值及对应未校正 p。`D2b` 的 `a/b` 行为班次和相对班均量贡献。 |

`g_hi` 按 G 计量，乘 10 得百分数。`gain_loss` 统计 F 上升且 S 下降的学区，`slower` 统计 Q 增速低于 N 的学区。图 2d 的 `load24` 为相对班均 FTES 增速。图 3 的拟合均值带使用 HC3，斜率为一的线经过样本均值。图 4 的 `half` 在两期各将一半合授 FTES 计给全职教师。招生增速比较的斜率差仅有较弱的等效证据，校正后方向未定。增速、百分点贡献和学区合计使用不同单位。

`clean` 要求两期净余额对账、此前聘任结转一致、累计离开增量与聘任及净变化勾稽，且介于零与全部离开人数之间。仅在此对账检查中，将 2023 年度的此前聘任、当年聘任和累计离开缺值按零计。`reconciled` 要求两年工资均为正，S11 和总表学术工资合计差异不超过总表数的 0.1%。`same_use` 用累计支出差计算当年支用，要求两年支用均非负且等于年度拨款，累计支出不超过累计到款。以上标记均需与 `stock_ok` 取交集。

## 7. 方法实现和沿用输入

本研究的贡献是第 5 节的实证比较、等效界限设定与逐区分解。论文没有单独的新预测方法、训练划分、权重、基线比较或消融实验。本次复算的统计程序均为确定性计算，未运行训练或方法比较任务。

`results/family_inputs.csv` 仅保留原检验登记中 Holm 所需另外 226 个位置的标识和 p 值。40 项组含两个 p=1 的 `D4r` 预留位置。170 项组含留存的 wild 与 pairs bootstrap 检验（原种子分别为 20261213 和 20261214，分别抽取 199999 和 99999 次）。本次直接使用这些 p 值，未收录或另行重跑相应探索分析。重建公开输入后，论文校正结果的复算**以留存的这些 p 值为条件**。

## 8. 复现检查与限制

- **已运行核对。** 用本地研究原件核验全部 153 个摘要，重建匹配输入并与原处理记录比较。运行两条分析路径，对照 72 个学区行、汇总、含 240 次逐区剔除的 303 条估计和 8 项校正。已执行两项 R 核对。PDF 字段及删区最大绝对差分别为 1.42×10⁻¹⁴、3.55×10⁻¹⁵。留存与完整复算结果生成的 8 张表共 483 个数值或横线单元格，均按显示精度与 TeX 一致。该检查不含行名和标题。
- **精度与排版。** 原扩展 CSV 使用 16 位有效数字。跳过中间转换曾使 S7 的四个绝对差在浮点末位发生变化。`csv_stage` 和导出步骤保留原精度。不同计算库可能造成末位差异。`verify.py` 对一般估计使用绝对/相对容差 2×10⁻¹⁰/10⁻¹⁰，对 p 值使用 10⁻²⁵/10⁻⁷。可选 TeX 检查按印刷精度严格比较。D4l 原始 p 为 0.0395349103，正文取 0.03953，S6 取 0.039535。
- **图形。** 在原绘图环境中，重绘的五个 PDF 经 Poppler 按长边 1800 像素栅格化后，均与论文对应图逐像素一致。默认环境也生成五图，有轻微文字位置差异。未要求 PDF 字节一致。
- **获取限制。** 链接和摘要来自研究下载记录。本轮未验证在线可用性、现行导出是否未变或再分发权利。请注明第 3 节的 CCCCO、CFT 和 ACBO 报告来源，复用前查阅来源条款。本仓库不推定许可。若无法取得对应版本，仍可运行 A 和 B。重新进行 PDF 核对需指定的五份 PDF，完整原件重建需全部 153 份文件。

