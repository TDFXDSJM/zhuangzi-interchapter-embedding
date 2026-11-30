# 数据字典

> 逐文件说明字段、编码与缺失值约定。原则：宁可多写一行「缺失值含义」，也不让复用者猜。
> 与版本 `v0.2.0` 对应；数据改动另出版本，不静默覆盖。全仓库文件清单与 SHA-256 见 `MANIFEST.md`。

## 通用约定

| 项目 | 约定 |
|---|---|
| 字符编码 | CSV / JSON / Markdown 均为 UTF-8；**CSV 带 BOM**（便于 Excel 直接打开），JSON 不带 BOM |
| 换行 | LF（仓库根 `.gitattributes` 强制 `* text=auto eol=lf`）；CSV 中字段内换行须加引号。`MANIFEST.md` 的 SHA-256 与仓库内 LF 内容一致，可直接校验 `raw.githubusercontent.com` 下载件 |
| 日期 | ISO 8601（`YYYY-MM-DD`）；不确定到日的写 `YYYY` 或 `YYYY-MM` 并在备注说明 |
| 缺失值 | 空单元格（CSV）／`null`（JSON）；**不混用** `0`、空串、`-`、`NA` |
| 数值单位 | 距离为无量纲余弦距离；句数 / 字数 / 次数为整数；比例为 0–1 小数（非百分数） |
| 篇名 | 简体、不带书名号，与 `code/chapters.json` 的 `title` 一致（后者带书名号） |
| 版本 | 与 git tag 对应；见 `MANIFEST.md` 的 SHA-256 |

---

## 文件 1：`figures/avg_distance_full_table.csv`（v0.1.0）

| 字段 | 类型 | 含义 | 取值 / 编码 | 缺失值 | 示例 |
|---|---|---|---|---|---|
| `chapter` | string | 《庄子》篇名（简体，不带书名号） | 33 篇篇名 | 不可缺失 | `说剑` |
| `SikuBERT_avg_distance` | float | SikuBERT 下该篇与参照集的平均余弦距离 | 0—1，越小越近 | 不可缺失 | `0.04025944776823766` |
| `SikuBERT_rank` | int | 按距离**降序**的名次（1 = 距离最大） | 1—33 | 不可缺失 | `1` |
| `BGE-M3_avg_distance` / `_rank` | float / int | 同上，BGE-M3 模型 | 同上 | 不可缺失 | `0.1137…` / `1` |
| `Qwen3-Embedding-0.6B_avg_distance` / `_rank` | float / int | 同上，Qwen3-Embedding-0.6B | 同上 | 不可缺失 | `0.1744…` / `1` |
| `Qwen3-Embedding-8B_avg_distance` / `_rank` | float / int | 同上，Qwen3-Embedding-8B | 同上 | 不可缺失 | `0.1649…` / `1` |

- 记录数：33 行数据 + 1 行表头；9 列
- 编码：UTF-8 **with BOM**；换行 LF
- 校验：四模型下《说剑》均为 rank 1；`rank` 与 `*_avg_distance` 降序一一对应（已核）
- **「参照集」= 该篇以外的其余 32 篇**；平均距离 = 33×33 距离矩阵该行除对角外 32 个值的均值（见 `supplementary/README.md`「正文方案」第 2 条）
- **句向量提取方式与聚合层级**：见 `supplementary/README.md`「模型与参数」「正文方案」及 `code/README.md`（`weighted_mean`，按句字数加权，篇章向量不再归一化）
- 对应论文：`figures/` 下五张平均距离排名图；同数值亦见 `supplementary/tables/S01_各篇平均余弦距离.csv`

---

## 文件 2：`data/embeddings/<模型>/sentence_vectors.npy`（v0.2.0 新增）

| 项目 | 说明 |
|---|---|
| 格式 | NumPy `.npy` **1.0**，`descr='<f4'`（float32、小端），`fortran_order=False`，C 序 |
| shape | `(4226, dim)`；`dim` ∈ {768, 1024, 4096}，随模型 |
| 值域 | float32；句向量已作 L2 归一化 |
| 行 `i` | 对应 `code/sentences.json` 第 `i` 条句段（0 起）；转换时逐条核对 `text` / `source` / `index`，四个模型不一致数均为 **0** |
| 缺失值 | 无；不存在 padding 或空行 |
| 模型目录 | 四个（均参与正文方案与 S 系列附表），见 [`docs/EMBEDDINGS.md`](EMBEDDINGS.md)「模型清单」；`bge_large_zh_v1.5` 未用于本研究，已移除 |
| 原始文件 | `embeddings.zip` 内同名模型的 `sentence.json` 超过 GitHub 100 MB 单文件限制，未入库；本地重建见下 |

### 同目录 `meta.json`

| 键 | 类型 | 含义 |
|---|---|---|
| `model` | string | 模型目录名 |
| `source_archive` / `source_member` | string | 原始 zip 及成员路径 |
| `source_bytes` | int | 原始 `sentence.json` 字节数 |
| `n_sentences` / `dim` / `shape` | int / int / int[2] | 4226 / 维度 / `[4226, dim]` |
| `dtype` | string | `<f4 (float32, little-endian)` |
| `row_order` | string | 与 `code/sentences.json` 行序一致，逐条核对 |
| `text_check_mismatches` | int | 文本核对不一致数，均为 0 |
| `lossless_float32` / `max_abs_error_on_samples` | bool / float | 抽样回读与原始值比对结果（无损 / 0.0） |
| `sha256` | string | 该 `.npy` 文件的 SHA-256 |
| `note` | string | 原始 JSON 未入库的原因与重建方式 |

---

## 文件 3：`supplementary/tables/S01–S15*.csv`（v0.2.0 新增）

共 24 个 CSV（S04 / S05 / S09 按模型各 4 份）。均 UTF-8 **with BOM**、LF、首行为表头。
逐表内容定义见 `supplementary/README.md`「附表」。

| 组 | 文件 | 主要字段 | 缺失值含义 |
|---|---|---|---|
| 基础数值 | `S01_各篇平均余弦距离.csv` | `篇次, 篇名, 部类, 句数, 字数（含标点）, <模型> 平均距离, <模型> 排序` × 4 | 无 |
| IQR 检验 | `S02_IQR检验.csv` | 篇名、Q1、Q3、IQR、IQR 上界、是否超界、超出幅度 | 未超界者的「超出幅度」留空，**不写 0** |
| 跨模型相关 | `S03_跨模型Spearman相关.csv` | 模型对、Spearman ρ、p、Bonferroni 校正后 p | 无 |
| 距离矩阵 | `S04_距离矩阵_<模型>.csv` | 首列篇名，其余 33 列同名篇名；值为余弦距离，对角为 0 | 无 |
| 聚类过程 | `S05_聚类合并过程_<模型>.csv` | 合并步、被合并的两支、合并距离、簇大小 | 无 |
| 敏感性 | `S06` `S07` `S08` | 阈值 / 链接方式与距离度量 / 重采样次数及其下划分与稳定性指标 | 见各表表头 |
| 重采样 | `S09_重采样同支频率_<模型>.csv` | 篇对、70% 阈值下同支频率 | 无 |
| 稳健性 | `S10`–`S13` | 留一法 / 等量抽取 / 主题词与文体控制后的排名与划分 | 无 |
| 文本统计 | `S14_文本统计与截断.csv` | 句段数、仅含引号碎片数、字数、最长句、截断检查 | 无 |
| 合成方式 | `S15_篇章向量合成方式.csv` | 加权 / 不加权 × 剔除碎片与否，四种组合下的划分 | 无 |

- 「句」「句数」均指 `code/sentences.json` 的**句段**（含 235 个仅含后引号的碎片），不是自然语言句子。
- 术语（直接相并 / 自成一支 / 含内七篇的最小分支 / 外围六篇 / 述庄十二篇）定义见 `supplementary/README.md`「术语」。
- 复现命令与所需 `sentence.json` 的本地重建见 `supplementary/README.md`「复现」。

---

## 页码换算表

**本批不适用**：仓库收录的是结构化数据（CSV / JSON / NPY）与程序生成的 PDF 图，
没有扫描书影，也没有按「PDF 页序 ↔ 书页」引用的转录文本，故无换算公式。
语料正文为据影印本逐字录入并校改的电子文本，引文定位请用 `code/sentences.json` 的
`source`（篇名）+ `index`（篇内句序号），而非书页。

> 若后续批次加入扫描件 / PDF 转录，**必须**按下表补写换算公式；插页导致偏移变化时须分段列出。
> 校准依据取「每页页首/页末独立数字行众数 + 页序+1 ↔ 页码+1 连续性验证」，关键件渲染页眉目视复核；
> 扫描本页码可能在页眉、页脚或切口中部；抽印本 / epub / 双语对照本可能无页码或不成线性，
> 此时标「待核」并按篇名定位，**不要臆造 k**。

| 文献（版本） | 换算公式 | 适用页序范围 | 校准依据 | 目视复核 |
|---|---|---|---|---|
| — | 本批不适用 | — | — | — |

---

## OCR / 转录质量分层

**本批不适用 OCR 分层**：`code/zhuangzi.txt` 及三份切分 JSON 是据《中华再造善本》影印
南宋湖北刻本《庄子》**逐字录入并校改**的电子文本（异体字依《古籍印刷通用字规范字形表》
统一；古今字、通假字、避讳缺笔字校改；句读由作者审定），不是 OCR 产物，故不设 `quality` 字段。

> 后续若引入扫描件转录，须逐件标注下列等级，别让复用者把「仅供检索」的文本当善本引用：

| 等级 | 含义 | 可否直接引作书证 |
|---|---|---|
| 好 | 逐字校对过，可直接使用 | 可（仍建议核原书） |
| 一般 | 有少量错字，检索与统计可用 | 引文须核原书 |
| 仅供检索 | 错字较多，仅用于定位 | 不可 |

---

## 附：v0.1.0 数据文件

### `code/chapters.json` / `paragraphs.json` / `sentences.json`

| 文件 | 条数 | 字段 | 说明 |
|---|---|---|---|
| `chapters.json` | 33 | `title`, `text`, `vector`, `encoding_model` | 篇章文本；`vector` 与 `encoding_model` 全为 `null` |
| `paragraphs.json` | 468 | `text`, `source`, `index`, `vector`, `encoding_model` | 段落；`source` 为《篇名》 |
| `sentences.json` | 4226 | 同上 | 句子；`index` 为句在篇内序号 |

- UTF-8，`json.dump(..., ensure_ascii=False, indent=4)`
- **不含向量**，是文本切分结果；向量由 `code/vectorize.py` 运行时生成，或取自 `data/embeddings/`

### `results/<模型>/analysis_chapter_weighted_mean.json`

| 键 | 类型 | 含义 |
|---|---|---|
| `model_name` / `agg_strategy` / `level` | string | 模型名、聚合策略（`weighted_mean`）、分析层级（`chapter`） |
| `labels` | string[33] | 篇名（已去书名号） |
| `vectors` | float[33][d] | 篇章向量（维数随模型） |
| `distance_matrix` | float[33][33] | 篇间余弦距离矩阵（对角为 0） |
| `avg_distances` | float[33] | 每行均值，与 `figures/avg_distance_full_table.csv` 对应 |
| `linkage` / `clusters_3` | — | ward 层次聚类连接矩阵 / 3 类标签 |
| `tsne_coords` | float[33][2] | t-SNE 坐标（perplexity 5、`random_state=42`） |

- 单文件 597 KB – 3 MB，单行无缩进；`Qwen3_Embedding_8B` 最大
- 与 `figures/` 汇总表同源（已核：SikuBERT「说剑」= 0.0402594478）

## 变更记录

| 日期 | 版本 | 变更 | 影响文件 |
|---|---|---|---|
| 2026-11-26 | v0.1.0 | 图表、分析代码、白文语料切分与四模型加权平均结果 | 文件 1、附录两节 |
| 2026-11-30 | v0.2.0 | 新增句向量（初始五个模型，现存四个）、S01–S15 附表与稳健性脚本；补入底本、模型参数与「参照集」定义 | 文件 2、文件 3；页码换算与质量分层改为「不适用」说明 |
| 2026-12-01 | v0.2.0 补丁 | 加 `.gitattributes` 统一 LF，重新生成 `MANIFEST.md`，校准 10 个文本文件的哈希；数据文件未变 | `MANIFEST.md`、通用约定「换行」 |
| 2026-12-01 | v0.2.0 校正 | 统一论文题名；移除未使用的 `bge_large_zh_v1.5`（`data/embeddings/` 由 127.94 MB 降至 111.43 MB）；作者 / 单位 / ORCID 与期刊信息仍为占位 | 文件 2「模型目录」、变更记录 |
