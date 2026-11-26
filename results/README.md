# results/ —— 四模型加权平均分析结果

由 `code/analyze.py --agg weighted_mean` 产出。每个模型目录含 1 份 analysis JSON + 5 张 PDF，共 4 模型 / 24 文件。

| 目录 | 模型 |
|---|---|
| `sikubert/` | SikuBERT（`BertVectorizer` + mean pooling） |
| `bge_m3/` | BGE-M3 |
| `Qwen3_Embedding_0.6B/` | Qwen3-Embedding-0.6B |
| `Qwen3_Embedding_8B/` | Qwen3-Embedding-8B |

## 每个目录的文件

- `analysis_chapter_weighted_mean.json`（597 KB – 3 MB）：`model_name`、`agg_strategy`、`level`、`labels`(33)、`vectors`(33×d)、`linkage`、`clusters_3`、`tsne_coords`、`distance_matrix`(33×33)、`avg_distances`(33)
- `avg_distance_*_weighted_mean.pdf`：平均余弦距离排名
- `dendrogram_*_weighted_mean.pdf` / `dendrogram_*_weighted_mean_ward.pdf`：层次聚类树状图
- `heatmap_*_weighted_mean.pdf`：篇间距离热力图
- `tsne_*_weighted_mean.pdf`：t-SNE 散点（按 3 类着色）

PDF 由 `code/plot.py` 从 analysis JSON 重绘（16:9 横向）；元数据仅含 Matplotlib 的 Creator / Producer，**无作者署名**（2026-11-26 核）。

## 与 figures/ 的关系

两批**同源同策略**（weighted_mean）：`results/sikubert/analysis_chapter_weighted_mean.json` 中「说剑」的 `avg_distances` = 0.0402594478（rank 1），与 `figures/avg_distance_full_table.csv` 的 SikuBERT 列完全一致。

| | `figures/` | `results/` |
|---|---|---|
| 图 | 5 张 PNG，竖版 2130×2849 / 3569×3543 | 20 张 PDF，横向 16:9 |
| 数据 | 汇总 CSV（9 列 × 33 行） | 完整矩阵、聚类、t-SNE 坐标与篇向量 |
| 用途 | 论文插图 | 复核与再分析 |

`figures/` 的 PNG 绘图脚本暂缺（见 `code/README.md` 的复现障碍清单）。
