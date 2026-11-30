# 句向量数据（embedding）

> 本批新增。原始 `embeddings.zip` 中五个模型的 `sentence.json` 以 JSON **文本**存储浮点矩阵，
> 单文件 112–520 MB、合计约 1.01 GB，全部超过 GitHub **100 MB 单文件硬限**。
> 因此仓库只收录转换为 **NPY 1.0 / float32** 的二进制矩阵，合计 127.94 MB。
> 逐模型转换结果与核对数据见 [`EMBEDDING_CONVERSION_REPORT.md`](EMBEDDING_CONVERSION_REPORT.md)。

## 文件布局

```
data/embeddings/<模型>/
├── sentence_vectors.npy   # (4226, dim) float32 小端、C 序
└── meta.json              # 来源、shape、dtype、行序、核对结果、SHA-256
```

## 模型清单

| 目录名 | 权重标识 | 维度 | `.npy` 字节 | 在本文中的角色 |
|---|---|---:|---:|---|
| `sikubert` | `SIKU-BERT/sikubert` | 768 | 12,982,352 | 正文四模型之一 |
| `bge_m3` | `BAAI/bge-m3` | 1024 | 17,309,776 | 正文四模型之一 |
| `Qwen3_Embedding_0.6B` | `Qwen/Qwen3-Embedding-0.6B` | 1024 | 17,309,776 | 正文四模型之一 |
| `Qwen3_Embedding_8B` | `Qwen/Qwen3-Embedding-8B` | 4096 | 69,238,864 | 正文四模型之一 |
| `bge_large_zh_v1.5` | **未随材料提供** | 1024 | 17,309,776 | **附加句向量**：不进入正文方案，也不进入 S01–S15 附表 |

> 关于第五个模型：`embeddings.zip` 内含该目录，但 `supplementary/README.md` 的
> 模型参数表与 `supplementary/code/robustness.py` 的 `MODELS` 均只列上述四个模型。
> 其权重标识、生成参数与用途**待作者确认**，此处按目录名如实收录，不做推测性标注，
> 也不与 `results/` 中的结果对应（`results/` 无同名目录）。

## 规格与约定

- 格式：NumPy `.npy` **1.0**，`descr='<f4'`（float32、小端），`fortran_order=False`，
  `shape=(4226, dim)`，可直接 `np.load(...)`。
- **行序**：第 `i` 行对应 `code/sentences.json` 第 `i` 条句段。转换时逐条核对
  `text` / `source` / `index`，五个模型的不一致数均为 **0**。
- 句向量在原始数据中已作 **L2 归一化**；篇章向量按句字数（含标点）作 `weighted_mean`
  加权平均，且**不再归一化**。模型调用接口、句向量取法、最大长度与软件环境见
  [`supplementary/README.md`](../supplementary/README.md)「模型与参数」。
- 原始 `sentence.json` 中的数值本为 float32 精度经 JSON 序列化后的双精度表示，
  转回 float32 抽样比对无精度损失（`meta.json` 的 `lossless_float32: true`、
  `max_abs_error_on_samples: 0.0`）。
- 语料底本、句子切分规则与 4226 句段的构成（含 235 个仅含后引号的碎片）见
  `supplementary/README.md`「文本与预处理」。

## 为什么仓库里没有 `sentence.json`／如何复现

`supplementary/code/robustness.py` 期望 `<emb-dir>/<模型>/sentence.json`
（字段 `text` / `source` / `index` / `vector`）。仓库不收录该 JSON，请按需在本地重建：

```bash
# 在仓库根执行；四个正文模型各跑一次（只依赖 Python 标准库）
for m in sikubert bge_m3 Qwen3_Embedding_0.6B Qwen3_Embedding_8B; do
    python scripts/rebuild_sentence_json.py --model "$m" --out "/tmp/emb/$m/sentence.json"
done

python supplementary/code/robustness.py --emb-dir /tmp/emb --out /tmp/supp_out \
    --boot 1000 --seed 20261130
```

> 重建产物每个约 100–500 MB，仅用于本地复现，已由 `.gitignore` 排除，**请勿提交**。
> 若只需要矩阵而不需要 JSON，直接 `np.load('data/embeddings/<模型>/sentence_vectors.npy')` 即可。

## 与 `results/` 的关系

`results/<模型>/analysis_chapter_weighted_mean.json` 是同一批句向量经 `weighted_mean`
聚合得到的**篇级**结果（33×33 距离矩阵、Ward 聚类、t-SNE、平均距离）；
本目录提供的是其**句级输入**。`figures/avg_distance_full_table.csv` 与
`supplementary/tables/S01_各篇平均余弦距离.csv` 的数值由此链条导出，可交叉核对。

## 校验

- 每个 `.npy` 的 SHA-256 记于同目录 `meta.json`，全仓库清单见根目录 `MANIFEST.md`。
- 推送后按 `docs/PUBLISHING.md` 的抽查流程，对二进制文件比对远端
  `raw.githubusercontent.com` 与本地 SHA-256。
