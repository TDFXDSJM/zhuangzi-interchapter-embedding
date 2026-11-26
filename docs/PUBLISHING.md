# 发布流程备忘

> 状态（2026-11-26 16:27）：**v0.1.0 已上线** — `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding`
> （public、默认分支 `main`、50 文件、tag `v0.1.0`；远端 PNG 与本地 SHA-256 比对一致）。
> 论文已待刊、按编辑部要求做最后修改；许可 CC BY 4.0。
> **v1.0.0 准备中**：十二月初补论文信息与 embedding 数据，交接见 `docs/V1_HANDOFF.md`。

## 论文注释里的地址

| 形式 | 地址 | 状态 | 适合 |
|---|---|---|---|
| **GitHub 仓库 URL** | `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding` | 已可用 | 数据可用性声明，今天就能填 |
| **冻结版本** | `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v0.1.0` | 已可用 | 学术引用更稳，内容固定 |
| **Zenodo DOI** | `https://doi.org/10.5281/zenodo.XXXXXXX` | 待 `v1.0.0` 归档 | 期刊常要求的持久化标识、长期保存 |

**建议**：编辑部若没指定 DOI，先填 GitHub 仓库 URL；若要 DOI，用 GitHub 账号登录 Zenodo 授权该仓库 → 创建 release → 得到 DOI 回填注释。Zenodo 一旦发布即生成永久 DOI、记录不可删，只能出新版本修订，所以建议与 `v1.0.0` 一起做，只留一个正式 DOI。

## 版本

| 版本 | 内容 | 时机 |
|---|---|---|
| `v0.1.0` | `figures/`（5 PNG + 1 CSV）、`code/`（3 脚本 + 白文语料 + 3 切分 JSON + requirements）、`results/`（4×(1 JSON + 5 PDF)） | 已发布 2026-11-26 |
| `v1.0.0` | 论文定稿信息（期刊 / 年份 / DOI）、**完整 embedding 数据**、语料底本来源、模型权重版本标识、精简依赖、PNG 绘图脚本 | 十二月初 |

- `v0.1.0` 已推 GitHub 并打 tag；**Zenodo 归档随 `v1.0.0` 一起做**，正式 DOI 只留一个。

## v1.0.0 交接（十二月初）

完整清单见 [`docs/V1_HANDOFF.md`](V1_HANDOFF.md)。要点：

- 你只需：把论文与 embedding 文件放到 `incoming_v1/`（或直接给我）＋ 给一次性 PAT（勾 `repo`、7 天过期、用完撤销）。
- 我执行：`scripts/prepare_v1.py --dry-run` → 人工确认 → 实跑复制 → 写 `docs/EMBEDDINGS.md` 与更新字典 → 回填元数据 → `preflight.py` → commit → push → 打 `v1.0.0` tag → 抽查远端。
- 脚本按 `size + mtime + SHA-256` 缓存，可断点续跑；只落盘与出报告，**不 commit、不 push**。
- 上一个 PAT 已建议撤销；GitHub connector 只能读、文件接口不收二进制，故推送仍需临时 PAT。若想以后免 token，可配置 SSH deploy key（见交接清单）。

**两个必须先确认的点**：

1. **论文全文 PDF 不默认公开** —— 待刊论文版权通常已转出版社，多数期刊对见刊前公开全文、自存档版本与禁运期有规定。默认只放论文的引用信息与数据可用性声明链接；脚本默认把论文类文件标为「待确认、不复制」。
2. **embedding 体积与格式** —— GitHub 单文件硬限 100 MB、仓库建议 < 1 GB。优先 `.npy` / `.npz` / `.parquet` / `.safetensors`，**不要用 JSON 存大矩阵**（膨胀 3–5 倍）。超限按模型/篇分片或改存 Zenodo。须一并给出模型版本、维度、是否 L2 归一化、句/段/篇层级及与 `code/sentences.json` 的行序对应。

## 许可

已定 **CC BY 4.0**（自由复用、须署名）。全文取自
`https://creativecommons.org/licenses/by/4.0/legalcode.txt`（官方纯文本，18 657 字节），已写入 `LICENSE`；
`CITATION.cff` 的 `license` 与 `.zenodo.json` 的 `license.id` 已同步为 `CC-BY-4.0` / `cc-by-4.0`。
若要改 **CC0 1.0**，说一声，我换全文并同步三个位置。代码若需单独许可，可另加 MIT。

## 署名与个人信息

- 论文已待刊，`code/*.py` 里的 `# @Author : Qing` 保留。
- `code/vectorize.py:5` 的个人邮箱注释**已随 `v0.1.0` 公开、不可撤回**；如需移除，须出新版本（例如 `v0.1.1`）并说明。
- `results/` 的 20 张 PDF 元数据只有 Matplotlib 的 Creator / Producer，无署名；`wsl.docx`（WSL 速记，含本地用户名线索）未纳入；源目录为只读复制，未改动、未删除任何文件。
- **不要把 token 写进仓库或任何文档**；推送后已从本地 remote 清除凭据。

## 复现障碍（v1.0.0 补）

`/nfs/pretrains/...` 硬编码服务器模型路径、`requirements.txt` 为含 CUDA 的全量 `pip freeze`、语料底本未标注、`figures/` PNG 绘图脚本暂缺（`plot.py` 输出 16:9 横向 PDF）、模型权重版本标识未记录。详见 `code/README.md`。

## 入库前体检

```bash
python scripts/preflight.py --root . --out .
python scripts/prepare_v1.py --src ../incoming_v1 --dest . --dry-run   # v1 批次
```

`preflight.py` 产出 `MANIFEST.md`（含 SHA-256，入库）、`preflight-report.txt` 与 `.preflight-cache.json`（后两者已忽略）；`prepare_v1.py` 产出 `docs/V1_IMPORT_REPORT.md`（入库）与缓存。当前 `v0.1.0` 为 0 阻断项。

## 不可逆节点

| 动作 | 为什么不可逆 | 前置核对 |
|---|---|---|
| push 到 **public** 仓库 | 公开即被爬虫 / 镜像 / 存档抓取，撤回不等于没公开过 | `MANIFEST.md` + README 草稿 |
| GitHub release / tag | 触发 Zenodo 归档 | tag 内容须与论文版本一致 |
| **Zenodo 发布** | 生成永久 DOI，记录不可删除，只能出新版本 | 署名、许可、DOI 回填位 |

## 体积限制

GitHub 单文件硬上限 **100 MB**，仓库总量建议 < 1 GB。`v0.1.0` 为 9.85 MB；最大单文件 `results/Qwen3_Embedding_8B/analysis_chapter_weighted_mean.json`（约 3 MB）。`v1.0.0` 的 embedding 若超限，按上节策略分片或改存 Zenodo。
