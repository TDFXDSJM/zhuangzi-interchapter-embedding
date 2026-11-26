# code/ —— 分析代码与语料切分

《庄子》篇间嵌入分析代码，对应 `figures/`（PNG 与汇总 CSV）与 `results/`（PDF 与完整结果 JSON）。源目录 `code/code/` 已扁平化；**文件内容保持原样**，含原文件头注释（见 `docs/PUBLISHING.md` 的待确认项）。

## 文件

| 文件 | 作用 |
|---|---|
| `zhuangzi.txt` | 《庄子》白文语料，33 篇；以《篇名》单独成行分章。**底本来源未标注**（待补） |
| `vectorize.py` | 文本切分 + 向量化：句子级为主，段 / 篇由聚合得到 |
| `analyze.py` | 聚合策略（mean / max / weighted_mean / sif）、层次聚类、t-SNE、距离热力图与平均距离 |
| `plot.py` | 从 `analysis_*.json` 重绘 16:9 横向 PDF 图 |
| `chapters.json` | 33 篇，`vector` / `encoding_model` 均为 `null` |
| `paragraphs.json` | 468 段，同上 |
| `sentences.json` | 4226 句，同上 |
| `requirements.txt` | `pip freeze` 全量环境快照（含 CUDA 13 / torch 2.11 / triton），非最小依赖 |

> 三个 `*.json` 是**文本切分结果**，不含向量；向量由 `vectorize.py` 运行时生成到模型结果目录。

## 方法（据代码可确认，v0.1.0）

- **切分**：`process_txt` 按《篇名》行分章、按 `。！？` 分句 → 33 篇 / 468 段 / 4226 句。
- **向量化**：BGE-M3、Qwen3-Embedding 走 `SentenceTransformer.encode(..., normalize_embeddings=True)`；SikuBERT 走 `BertVectorizer`，mean pooling 忽略 padding + L2 归一化；`max_seq_length=512`。
- **聚合**：`weighted_mean`——按句子文本长度加权（`WeightedMeanAggregation`）。`results/` 与 `figures/` 两批结果**均为此策略**。
- **距离**：篇章向量 L2 归一化后 `1 − cosine similarity` 得 33×33 距离矩阵；平均距离 = 每行和 ÷ 32，降序排名（`distance_heatmap`）。
- **聚类 / 降维**：ward 层次聚类（3 类）；t-SNE（perplexity 5 起、`random_state=42`、`init="pca"`）。

## 复现

```bash
pip install -r code/requirements.txt          # CPU 环境请去掉 nvidia-* / cuda-* / triton 行
python code/vectorize.py --model <模型名或路径> --levels sentence
python code/analyze.py --model-dir <模型结果目录> --agg weighted_mean --levels chapter
python code/plot.py --data results/sikubert/analysis_chapter_weighted_mean.json
```

## 已知复现障碍（待 v1.0.0 补，此处不臆造）

- `vectorize.py` 的 `MODELS` 硬编码服务器路径 `/nfs/pretrains/...`，外部无法直接运行；建议改为 Hugging Face 模型 ID 或命令行参数。
- 四个模型的**权重版本标识**未记录，切分 JSON 的 `encoding_model` 为 `null`。
- `zhuangzi.txt` 为白文，**底本来源（点校本 / 电子文本）未标注**；公开语料建议注明，便于他人核对异文。
- `figures/` 的 5 张 PNG（2130×2849 竖版）**不是** `plot.py` 生成的（该脚本输出 7.2×4.05 横向 PDF），其绘图脚本暂缺；`results/` 的 20 张 PDF 由 `plot.py` 从 analysis JSON 重绘。
- `requirements.txt` 是完整环境快照，含 GPU 专用包；精简依赖待补。
