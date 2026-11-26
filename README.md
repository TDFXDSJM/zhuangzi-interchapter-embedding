# 《庄子》篇目嵌入距离数据集（SikuBERT / BGE-M3 / Qwen3-Embedding）

《庄子》33 篇在四个文本嵌入模型下与参照集的平均余弦距离及排名，配套论文
**《说剑》篇的文本归属与《庄子》文献系统再考——基于SikuBERT的《庄子》篇目研究**（已待刊，按编辑部要求做最后修改中）。

> **分批发布**：当前为 `v0.1.0`（图表 + 分析代码 + 白文语料切分 + 四模型加权平均结果），已上线。论文已待刊；期刊 / 年份 / DOI 等待刊信息、**完整 embedding 数据**、模型版本标识与 PNG 绘图脚本将随 `v1.0.0`（十二月初）发布，交接见 [`docs/V1_HANDOFF.md`](docs/V1_HANDOFF.md)。

- 关联论文：《说剑》篇的文本归属与《庄子》文献系统再考——基于SikuBERT的《庄子》篇目研究（已待刊；期刊 / 年份待编辑部确认后填）
- 数据集版本：`v0.1.0`（图表先行批）
- Zenodo DOI：待 `v1.0.0` 归档后回填
- 许可：CC BY 4.0（官方全文见 `LICENSE`）

## 目录结构

```
.
├── figures/                 # 论文插图：5 张 PNG + 汇总 CSV
│   └── README.md            # 图表说明与核验记录
├── code/                     # 分析代码 + 《庄子》白文语料 + 文本切分
│   └── README.md            # 方法、复现命令与已知障碍
├── results/                  # 四模型加权平均结果：4 × (1 JSON + 5 PDF)
│   └── README.md
├── data/                     # v1.0.0：完整 embedding 数据（待十二月初）
├── paper/                   # 论文引用信息（全文 PDF 需先确认期刊自存档政策）
├── docs/
│   ├── DATA_DICTIONARY.md   # 数据字典与页码换算表
│   ├── PUBLISHING.md        # 发布流程与许可决策
│   └── V1_HANDOFF.md        # 十二月初交接清单
├── scripts/
│   ├── preflight.py         # 入库前体检（清单 / 体积 / 凭证 / 隐私疑似）
│   └── prepare_v1.py        # v1 批次分类、体积检查、断点续跑入库
├── MANIFEST.md              # 自动生成的文件清单 + SHA-256
├── CITATION.cff             # 引用元数据
├── .zenodo.json             # Zenodo 归档元数据
└── LICENSE                  # 选定许可后写入
```

## 本批内容（v0.1.0）

| 文件 | 内容 | 规格 |
|---|---|---|
| `figures/avg_distance_full_table.csv` | 底层数值表：篇名 + 4 模型 × (平均余弦距离, 排名) | 9 列 × 33 行，UTF-8 with BOM，LF |
| `figures/fig_mean_distance_sikubert.png` | SikuBERT 单模型排名图 | 2130 × 2849 |
| `figures/fig_mean_distance_bge_m3.png` | BGE-M3 单模型排名图 | 2130 × 2849 |
| `figures/fig_mean_distance_qwen3_0_6b.png` | Qwen3-Embedding-0.6B 排名图 | 2130 × 2849 |
| `figures/fig_mean_distance_qwen3_8b.png` | Qwen3-Embedding-8B 排名图 | 2130 × 2849 |
| `figures/fig_mean_distance_four_models_overview.png` | 四模型 2 × 2 总览图 | 3569 × 3543 |
| `code/` | 3 个 Python 脚本 + 《庄子》白文 `zhuangzi.txt` + 3 份切分 JSON + `requirements.txt` | 9 文件 |
| `results/` | 四模型加权平均结果：4 份 `analysis_*.json`（含距离矩阵 / 聚类 / t-SNE）+ 20 张 PDF | 24 文件 + 1 说明 |

字段说明与核验记录见 [`figures/README.md`](figures/README.md) 与 [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md)；方法、复现命令与结果结构见 [`code/README.md`](code/README.md)、[`results/README.md`](results/README.md)；完整清单（含每个文件的 SHA-256）见 `MANIFEST.md`。

## 数据说明

- 四个模型：SikuBERT、BGE-M3、Qwen3-Embedding-0.6B、Qwen3-Embedding-8B
- 指标：篇章向量 L2 归一化后 `1 − cosine similarity` 得 33×33 篇间距离矩阵，按行取均值得平均余弦距离（`rank` 降序，1 = 距离最大）
- 聚合策略：`weighted_mean`（按句长加权）；`figures/` 与 `results/` 两批数值已核对同源
- 主要观察：四个模型下《说剑》的平均余弦距离均列 33 篇之首（rank 1）
- 完整方法、复现命令与已知复现障碍见 [`code/README.md`](code/README.md)；结果文件结构见 [`results/README.md`](results/README.md)
- 文件导出时间：2026-04-27（源压缩包时间戳，待与生成日志核对）
- 仍待补：语料底本来源、四模型权重版本标识、精简依赖清单、PNG 绘图脚本

> 若后续批次涉及扫描件或 PDF，「PDF 页序 ↔ 书页」的换算公式必须写进
> `docs/DATA_DICTIONARY.md`；没有换算公式，复用者无法核对引文页码。

## 引用方式

本仓库 `CITATION.cff` 可被 GitHub 的 "Cite this repository" 读取。论文注释 / 数据可用性声明里可用两种地址：

| 地址 | 何时可得 | 说明 |
|---|---|---|
| `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding` | **已可用** | 数据可用性声明填这个；可解析、可继续更新 |
| `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v0.1.0` | **已可用** | 冻结版本，学术引用更稳 |
| `https://doi.org/{{10.5281/zenodo.XXXXXXX}}` | 用 GitHub 账号登录 Zenodo 发布归档后 | 版本冻结、永久有效，期刊常要求的正式引用形式；`v1.0.0` 时归档并回填 |

抉择与操作步骤见 `docs/PUBLISHING.md` 的「论文注释里的地址」。

## 许可

**CC BY 4.0**（Attribution 4.0 International）：可自由复用、再发布、商用，须署名。全文取自 Creative Commons 官方纯文本，见 `LICENSE`；`CITATION.cff` 与 `.zenodo.json` 已同步。若要改 CC0 1.0，说一声即可。

## 更新记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v0.1.0 | 2026-11-26 | 图表、分析代码、白文语料切分与四模型加权平均结果（49 文件，约 10 MB） |
| v1.0.0 | 十二月初（计划） | 论文定稿信息、完整 embedding 数据、模型版本标识、精简依赖与绘图脚本 |

## 联系

{{作者 / 邮箱 / ORCID；如审稿期需匿名，发布前替换为通用联系方式}}
