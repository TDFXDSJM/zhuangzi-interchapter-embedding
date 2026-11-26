# 数据字典（模板）

> `{{ }}` 为待填字段。每个数据文件一张表；宁可多写一行「缺失值含义」，也不要让复用者猜。

## 通用约定

| 项目 | 约定 |
|---|---|
| 字符编码 | UTF-8（{{是否带 BOM：建议不带}}） |
| 换行 | LF；CSV 中的换行字段须加引号 |
| 日期 | ISO 8601（`YYYY-MM-DD`）；不确定到日的写 `YYYY` 或 `YYYY-MM` 并在备注说明 |
| 缺失值 | 统一用 {{空 / NA / NULL}}，**不要混用** 0、空串、 `-` |
| 数值单位 | {{条 / 次 / 字 / 千字 / 百分比}} |
| 版本 | 与 `v1.0.0` tag 对应；修改另出版本，不静默覆盖 |

---

## 文件 1：`figures/avg_distance_full_table.csv`（v0.1.0 已入库）

| 字段 | 类型 | 含义 | 取值 / 编码 | 缺失值 | 示例 |
|---|---|---|---|---|---|
| `chapter` | string | 《庄子》篇名（简体，不带书名号） | 33 篇篇名 | 不可缺失 | `说剑` |
| `SikuBERT_avg_distance` | float | SikuBERT 下该篇与参照集的平均余弦距离 | 0—1，越小越近 | 不可缺失 | `0.04025944776823766` |
| `SikuBERT_rank` | int | 按距离**降序**的名次（1 = 距离最大） | 1—33 | 不可缺失 | `1` |
| `BGE-M3_avg_distance` / `_rank` | float / int | 同上，BGE-M3 模型 | 同上 | 不可缺失 | `0.1137…` / `1` |
| `Qwen3-Embedding-0.6B_avg_distance` / `_rank` | float / int | 同上，Qwen3-Embedding-0.6B | 同上 | 不可缺失 | `0.1744…` / `1` |
| `Qwen3-Embedding-8B_avg_distance` / `_rank` | float / int | 同上，Qwen3-Embedding-8B | 同上 | 不可缺失 | `0.1649…` / `1` |

- 记录数：33 行数据 + 1 行表头
- 编码：UTF-8 **with BOM**（Excel 直接打开不乱码）；换行 LF
- 校验：四模型下《说剑》均为 rank 1；`rank` 与 `*_avg_distance` 降序一一对应（已核）
- 「参照集构成、句向量提取方式、平均的聚合层级」的定义与复现命令：**待论文定稿后填入（不臆造）**
- 对应论文：figures/ 下五张平均距离排名图

---

## 文件 2：`data/{{文件名}}`

（同上，复制表格）

---

## 页码换算表（有扫描件 / PDF 时必填）

> 引文页码用**书页**，而文件里的 `【第 N 页】` 往往只是 **PDF 页序**。不写换算公式，别人核一条引文就要重做一遍校准；插页导致偏移变化时须分段列出。

| 文献（版本） | 换算公式 | 适用页序范围 | 校准依据 | 目视复核 |
|---|---|---|---|---|
| {{书名，版本年}} | 书页 = PDF 页序 − {{k}} | {{前置 / 正文 1—N}} | {{每页页首/页末独立数字行众数 + 「页序+1 ↔ 页码+1」连续性验证}} | {{已核 / 待核}} |
| {{书名}} | {{分段偏移，插页处另起一行}} | {{...}} | {{...}} | {{...}} |

注意事项（按既往经验）：

- 扫描本页码**不一定在页脚**：有的印在页眉（连排如「日记（1910—1923）107」），有的印在切口中部；只查页眉页脚会漏。
- 同一书不同版本（分册 / 合订 / z-library 版）版式可能不同，**偏移必须对该实际使用的文件单独校准**。
- 抽印本、epub、双语对照本可能完全无页码或不成线性，此时标「待核」，按篇名 / 书信日期定位，**不要臆造 k**。

---

## OCR / 转录质量分层

用户既有工作流接受 OCR 错字，但要求明确标注；公开数据时同样分层，别让复用者把「仅供检索」的文本当善本引用。

| 等级 | 含义 | 可否直接引作书证 |
|---|---|---|
| 好 | 逐字校对过，可直接使用 | 可（仍建议核原书） |
| 一般 | 有少量错字，检索与统计可用 | 引文须核原书 |
| 仅供检索 | 错字较多，仅用于定位 | 不可 |

在数据表中用 `quality` 字段标注，并在此处说明各等级的判定标准。

---

## 附：v0.1.0 新增数据文件

### `code/chapters.json` / `paragraphs.json` / `sentences.json`

| 文件 | 条数 | 字段 | 说明 |
|---|---|---|---|
| `chapters.json` | 33 | `title`, `text`, `vector`, `encoding_model` | 篇章文本；`vector` 与 `encoding_model` 全为 `null` |
| `paragraphs.json` | 468 | `text`, `source`, `index`, `vector`, `encoding_model` | 段落；`source` 为《篇名》 |
| `sentences.json` | 4226 | 同上 | 句子；`index` 为句在篇内序号 |

- UTF-8，`json.dump(..., ensure_ascii=False, indent=4)`
- **不含向量**，是文本切分结果；向量由 `code/vectorize.py` 运行时生成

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

| 日期 | 版本 | 变更 | 影响字段 |
|---|---|---|---|
| {{YYYY-MM-DD}} | v1.0.0 | 首次发布 | — |
