# 《庄子》篇目嵌入距离数据集（SikuBERT / BGE-M3 / Qwen3-Embedding）

《庄子》33 篇在四个文本嵌入模型下与参照集的平均余弦距离及排名，配套论文
**《〈庄子〉篇际关系再考——基于多嵌入模型的篇章向量综合研究》**（已待刊，按编辑部要求做最后修改中）。

> **分批发布**：当前为 `v0.2.0` —— 在 `v0.1.0`（图表 + 分析代码 + 白文语料切分 + 四模型加权平均结果）基础上，
> 补齐**四个模型的句向量**与**S01–S15 附表、稳健性检验代码**。论文已待刊；期刊 / 年份 / DOI 等
> 待刊信息、作者 / 单位 / ORCID、PNG 绘图脚本与精简依赖将随 `v1.0.0` 发布，交接见 [`docs/V1_HANDOFF.md`](docs/V1_HANDOFF.md)。

- 关联论文：《〈庄子〉篇际关系再考——基于多嵌入模型的篇章向量综合研究》（已待刊；期刊 / 年份待编辑部确认后填）
- 数据集版本：`v0.2.0`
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
├── data/embeddings/          # 四模型句向量：<模型>/{sentence_vectors.npy, meta.json}
├── supplementary/            # S01–S15 附表 + robustness.py + 说明
│   ├── README.md            # 底本、模型参数、附表清单、复现须知
│   ├── code/robustness.py
│   └── tables/*.csv         # 24 个 CSV
├── paper/                    # 论文引用信息（全文 PDF 需先确认期刊自存档政策）
├── docs/
│   ├── DATA_DICTIONARY.md   # 数据字典（含页码换算 / 质量分层的适用性说明）
│   ├── EMBEDDINGS.md        # 句向量规格、行序、归一化与复现
│   ├── EMBEDDING_CONVERSION_REPORT.md  # JSON→NPY 转换报告（自动生成）
│   ├── PUBLISHING.md        # 发布流程与许可决策
│   └── V1_HANDOFF.md        # 论文定稿后交接清单
├── scripts/
│   ├── preflight.py         # 入库前体检（清单 / 体积 / 凭证 / 隐私疑似）
│   ├── prepare_v1.py        # v1 批次分类、体积检查、断点续跑入库
│   ├── convert_embeddings.py      # embeddings.zip 流式转 NPY（生成本批 data/）
│   └── rebuild_sentence_json.py   # .npy→sentence.json 本地重建（供 robustness.py）
├── MANIFEST.md              # 自动生成的文件清单 + SHA-256
├── CITATION.cff             # 引用元数据
├── .zenodo.json             # Zenodo 归档元数据
├── .gitattributes           # 强制 LF，保证 MANIFEST 哈希与远端一致
└── LICENSE                  # CC BY 4.0 官方全文
```

## 本批内容

| 批次 | 文件 | 内容 | 规格 |
|---|---|---|---|
| v0.1.0 | `figures/avg_distance_full_table.csv` | 底层数值表：篇名 + 4 模型 × (平均余弦距离, 排名) | 9 列 × 33 行，UTF-8 with BOM，LF |
| v0.1.0 | `figures/*.png` | 四张单模型排名图 + 一张 2×2 总览图 | 2130×2849 / 3569×3543 |
| v0.1.0 | `code/` | 3 个 Python 脚本 + 《庄子》白文 `zhuangzi.txt` + 3 份切分 JSON + `requirements.txt` | 9 文件 |
| v0.1.0 | `results/` | 四模型加权平均结果：4 份 `analysis_*.json`（含距离矩阵 / 聚类 / t-SNE）+ 20 张 PDF | 24 文件 + 1 说明 |
| **v0.2.0** | `data/embeddings/` | **四个模型的句级向量**：`sentence_vectors.npy` + `meta.json` | 4226 句 × (768 / 1024 / 4096) 维，float32，合计 111.43 MB |
| **v0.2.0** | `supplementary/tables/` | **S01–S15 附表**（含按模型拆分的 S04 / S05 / S09） | 24 个 CSV，UTF-8 with BOM |
| **v0.2.0** | `supplementary/` | 稳健性检验脚本、底本与模型参数说明、复现须知 | 3 文件 |
| **v0.2.0** | `docs/EMBEDDINGS.md`、`docs/EMBEDDING_CONVERSION_REPORT.md` | 向量规格与转换报告 | 2 文件 |

字段说明与核验记录见 [`figures/README.md`](figures/README.md) 与 [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md)；
方法、复现命令与结果结构见 [`code/README.md`](code/README.md)、[`results/README.md`](results/README.md)；
句向量的格式、行序与本地重建见 [`docs/EMBEDDINGS.md`](docs/EMBEDDINGS.md)；
底本、切分规则、模型参数与附表定义见 [`supplementary/README.md`](supplementary/README.md)；
完整清单（含每个文件的 SHA-256）见 `MANIFEST.md`。

## 数据说明

- 四个模型：SikuBERT、BGE-M3、Qwen3-Embedding-0.6B、Qwen3-Embedding-8B
- 指标：句向量 L2 归一化后按句字数加权平均得篇章向量，再以 `1 − cosine similarity` 得 33×33 篇间距离矩阵，按行取均值得平均余弦距离（`rank` 降序，1 = 距离最大）
- 聚合策略：`weighted_mean`；`figures/` 与 `results/` 两批数值已核对同源
- 主要观察：四个模型下《说剑》的平均余弦距离均列 33 篇之首（rank 1）
- **语料底本**：海源阁旧藏南宋湖北刻本《庄子》，据《中华再造善本》影印本逐字录入正文；4226 个句段，正文 65207 字（不计标点）
- **模型标识与参数**：`SIKU-BERT/sikubert`(768)、`BAAI/bge-m3`(1024)、`Qwen/Qwen3-Embedding-0.6B`(1024)、`Qwen/Qwen3-Embedding-8B`(4096)；最大长度 512、批大小 64、句向量 L2 归一化、无查询指令。详见 `supplementary/README.md`
- 文件导出时间：2026-04-27（源压缩包时间戳，待与生成日志核对）
- 仍待补（v1.0.0）：`/nfs/pretrains/...` 硬编码路径改为可配置、精简 `requirements.txt`、`figures/` PNG 绘图脚本、论文定稿信息

> 若后续批次涉及扫描件或 PDF，「PDF 页序 ↔ 书页」的换算公式必须写进
> `docs/DATA_DICTIONARY.md`；本批为结构化数据，无换算需求。

## 已确认（2026-12-01）

- 论文题名统一为**《〈庄子〉篇际关系再考——基于多嵌入模型的篇章向量综合研究》**，README / `CITATION.cff` / `.zenodo.json` / `figures/README.md` 已同步。
- `embeddings.zip` 中的 `bge_large_zh_v1.5` **未用于本研究**，已从仓库移除；当前只保留四个正文模型（`data/embeddings/` 共 111.43 MB）。
- 作者 / 单位 / ORCID、期刊 / 年份 / DOI **暂不填写**，待定稿后回填；论文全文 PDF 默认不公开。

## 引用方式

本仓库 `CITATION.cff` 可被 GitHub 的 "Cite this repository" 读取。论文注释 / 数据可用性声明里可用几种地址：

| 地址 | 何时可得 | 说明 |
|---|---|---|
| `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding` | **已可用** | 数据可用性声明填这个；可解析、可继续更新 |
| `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v0.2.0` | **已可用** | 冻结版本，学术引用更稳（含本批全部数据） |
| `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v0.1.0` | 已可用 | 上一冻结版本（仅图表 / 代码 / 结果，不含 embedding） |
| `https://doi.org/{{10.5281/zenodo.XXXXXXX}}` | 用 GitHub 账号登录 Zenodo 发布归档后 | 版本冻结、永久有效；`v1.0.0` 时归档并回填 |

抉择与操作步骤见 `docs/PUBLISHING.md` 的「论文注释里的地址」。

## 许可

**CC BY 4.0**（Attribution 4.0 International）：可自由复用、再发布、商用，须署名。全文取自 Creative Commons 官方纯文本，见 `LICENSE`；`CITATION.cff` 与 `.zenodo.json` 已同步。若要改 CC0 1.0，说一声即可。

## 更新记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v0.1.0 | 2026-11-26 | 图表、分析代码、白文语料切分与四模型加权平均结果（49 文件，约 10 MB） |
| v0.2.0 | 2026-11-30 | 四模型句向量（`.npy` + `meta.json`，111.43 MB）、S01–S15 附表与稳健性脚本、底本与模型参数说明、转换与重建脚本 |
| v0.2.0 校正 | 2026-12-01 | 统一论文题名；移除未使用的 `bge_large_zh_v1.5`；`v0.2.0` tag 重建到校正后提交（未被外部引用、未触发 Zenodo 归档） |
| v1.0.0 | 待定（论文定稿后） | 作者 / 单位 / ORCID、期刊 / 年份 / DOI、Zenodo DOI、精简依赖与绘图脚本 |

## 联系

{{作者 / 邮箱 / ORCID；待论文定稿后填入}}
