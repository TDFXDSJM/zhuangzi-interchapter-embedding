# v1.0.0 交接清单（十二月初）

> 结论：**能，直接把文件给我，我按下面这套流程跑完就推。** 流程、脚本、缓存都已提前备好，届时不需要重新设计。

## 你只需要做两件事

1. **把文件放到 `incoming_v1/`**（仓库同级目录即可，路径见下；也可以直接在对话里拖给我，我代为归位）
2. **给一次性的写权限** —— 一个 classic PAT（勾 `repo`、7 天过期），用完即撤销

```
C:\Users\天隐龙泽\WorkBuddy\2026-11-21-13-46-17\
├── dh-data-repo\          # 仓库（已上线）
└── incoming_v1\            # 十二月初把新文件放这里（可任意子目录结构）
```

> 上一轮那个 PAT 建议你已撤销；GitHub connector 只能读、且文件接口不收二进制，所以推送仍需一次临时 PAT。
> 若想以后**彻底不用给 token**，说一声：我生成一对 SSH deploy key，你把公钥加到仓库 Settings → Deploy keys（勾 Allow write access），之后我走 SSH 推送即可。

## 我会按顺序做的

| 步 | 动作 | 产物 |
|---|---|---|
| 1 | `python scripts/prepare_v1.py --src ../incoming_v1 --dest . --dry-run` | 先看清单，不动文件 |
| 2 | 去掉 `--dry-run` 实跑：分类、体积检查、断点续跑复制 | `docs/V1_IMPORT_REPORT.md`、`.v1_import_cache.json` |
| 3 | 按报告逐项确认，尤其是**两个必须先拍板的点**（下） | 你的确认 |
| 4 | 写 `docs/EMBEDDINGS.md`（维度、模型版本、归一化方式、文件格式）与更新数据字典 | 文档 |
| 5 | 回填 `README.md` / `CITATION.cff` / `.zenodo.json` 的论文定稿信息 | 元数据 |
| 6 | `python scripts/preflight.py --root . --out .` → 0 阻断项 | `MANIFEST.md` |
| 7 | `git add` → commit → push → 打 `v1.0.0` tag → 抽查远端文件与二进制 SHA-256 | 新版本地址 |

断点续跑：脚本按 `size + mtime + SHA-256` 缓存，已复制且未变的文件自动跳过；中途断了直接重跑即可。完工必须抽查，不只报"完成"。

## 两个必须先确认的点

**① 论文全文 PDF 不要默认公开。**
数据、代码、图表公开没问题；但**待刊论文的全文 PDF** 是另一回事——版权通常已转给出版社，多数期刊对见刊前公开全文、以及见刊后的自存档版本（accepted manuscript vs. version of record）与禁运期有明确规定。默认做法是：仓库里只放论文的**引用信息**（题目、作者、期刊、年份、DOI）与数据可用性声明链接，不放 PDF；若编辑部允许自存档，再明确放哪个版本。脚本默认把论文类文件标为「待确认、不复制」，需 `--include-paper` 才纳入。

**② embedding 数据的格式与体积。**
GitHub 单文件硬限 **100 MB**、仓库建议 < 1 GB。句级向量很容易超限：4226 句 × 1024 维 float32 ≈ 17 MB/模型，四个模型约 70 MB；但**存成 JSON 文本会膨胀 3–5 倍**，几百 MB 很常见。

- 优先二进制/列式格式：`.npy` / `.npz` / `.parquet` / `.safetensors`，不要用 JSON 存大矩阵
- 超过 50 MB 的文本格式，脚本会提醒转格式；超过 100 MB 直接阻断
- 单文件超限：按模型或按篇分片，或改存 Zenodo 并在 README 注明
- 务必一并给出：模型名与权重版本、维度、是否 L2 归一化、句/段/篇层级、与 `code/sentences.json` 的行序对应关系（没有这个，别人无法把向量对齐回文本）

## 完成后你会拿到

- 更新后的仓库地址（不变）：`https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding`
- 冻结版本：`https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v1.0.0`
- 若同时做 Zenodo 归档：一个正式 DOI，回填进注释与 `CITATION.cff`

## 顺带可以一起补的（v1.0.0 待办）

语料底本来源、`/nfs/pretrains/...` 硬编码路径改为可配置、精简 `requirements.txt`、`figures/` PNG 绘图脚本、模型权重版本标识、`code/vectorize.py:5` 的个人邮箱（已随 v0.1.0 公开，移除需出新版本）。
