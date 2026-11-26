# figures/ —— v0.1.0 图表先行批

本目录是 v0.1.0 的论文插图部分：《庄子》33 篇在四个文本嵌入模型下的平均余弦距离排名图，及其底层数值表。配套论文《说剑》篇的文本归属与《庄子》文献系统再考——基于SikuBERT的《庄子》篇目研究（已待刊，按编辑部要求做最后修改中）。

## 文件清单

| 文件 | 内容 | 像素尺寸 |
|---|---|---|
| `avg_distance_full_table.csv` | 数值表：篇名 + 4 模型 × (平均余弦距离, 排名) | 9 列 × 33 行数据 |
| `fig_mean_distance_sikubert.png` | SikuBERT 单模型排名图（标题 *SikuBERT: Average Distance Ranking of 33 Zhuangzi Chapters*） | 2130 × 2849 |
| `fig_mean_distance_bge_m3.png` | BGE-M3 单模型排名图 | 2130 × 2849 |
| `fig_mean_distance_qwen3_0_6b.png` | Qwen3-Embedding-0.6B 单模型排名图 | 2130 × 2849 |
| `fig_mean_distance_qwen3_8b.png` | Qwen3-Embedding-8B 单模型排名图 | 2130 × 2849 |
| `fig_mean_distance_four_models_overview.png` | 四模型 2 × 2 总览图 | 3569 × 3543 |

## CSV 字段

`chapter`（篇名，简体、不带书名号）＋ 四组 `{模型}_avg_distance`（平均余弦距离，float）与 `{模型}_rank`（按距离降序的名次，1 = 距离最大）。完整字段表见 [`docs/DATA_DICTIONARY.md`](../docs/DATA_DICTIONARY.md)。

编码 UTF-8 **with BOM**（Excel 直接打开不乱码），换行 LF。

## 已核验（2026-11-26）

- **图与表交叉核对一致**：SikuBERT 图上标注值 0.0214 / 0.0225 / 0.0234 / 0.0267 / 0.0364 / 0.0403，与 CSV 中骈拇 / 马蹄 / 胠箧 / 缮性 / 刻意 / 说剑 的数值一一吻合（四舍五入至 4 位小数）；单模型图与总览图呈现同源数据。
- 五张图均**无**作者、单位、期刊、水印等署名信息；中文篇名渲染正常，无方框乱码。
- 四模型下《说剑》均为 rank 1；`rank` 与 `*_avg_distance` 降序一一对应。

## 方法（已由 code/ 补齐）

分析代码已随 v0.1.0 公开在 [`code/`](../code/README.md)，可确认：句子级向量化 → **按句长加权的 `weighted_mean` 聚合** → L2 归一化后以 `1 − cosine similarity` 得 33×33 篇间距离矩阵 → 每行均值即平均余弦距离（见 `code/analyze.py::distance_heatmap`）。

- 与 `results/` 同源：`results/sikubert/analysis_chapter_weighted_mean.json` 中「说剑」= 0.0402594478（rank 1），与本表 SikuBERT 列一致。
- 复现命令见 `code/README.md`；本批 PNG 的绘图脚本暂缺（`code/plot.py` 输出的是 16:9 横向 PDF，见 `results/`）。
- 文件导出时间：2026-04-27（源压缩包时间戳，待与生成日志核对）。
- 仍待补：语料底本来源、四模型权重版本标识、精简依赖清单。

## 版本对应

对应论文修改稿（2026-11 状态）。本批不含未定稿的检验结论与论证文字；论文信息（期刊、年份、DOI）待定稿后在 `CITATION.cff` 的 `preferred-citation` 中补齐。
