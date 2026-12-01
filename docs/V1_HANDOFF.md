# v1.0.0 交接清单（论文定稿后）

> 结论：**数据部分已提前完成。** 四模型句向量与 S01–S15 附表已于 `v0.2.0`（2026-11-30 发布，2026-12-01 校正）上线，
> 不再需要走 `incoming_v1/` 导入批次。`v1.0.0` 只剩论文定稿信息与归档。

## 你只需要做两件事

1. **给定稿论文信息**：作者 / 单位 / ORCID、期刊、年份、论文 DOI；
   以及编辑部是否允许自存档 PDF（允许的话，明确放 accepted manuscript 还是 version of record）。
   > 题名已确认为《〈庄子〉篇际关系再考——基于多嵌入模型的篇章向量综合研究》，无需再给。
   > 作者 / 单位 / ORCID、期刊 / 年份 / DOI 按你的要求**暂不填写**，届时一并回填。
2. 若要 **Zenodo DOI**，在网页端用 GitHub 账号登录 Zenodo 并授权该仓库（这一步须由你操作）。

> **写权限已配置好，不用再给 token**（2026-12-01）：本机生成专用 ed25519 密钥
> `~/.ssh/zhuangzi_deploy`，公钥已加到仓库 Settings → Deploy keys（勾 Allow write access），
> `origin` 改走 SSH 别名 `github-zhuangzi`；`git ls-remote origin` 与 `git push --dry-run origin main`
> 均已实测通过（deploy key 认证回显 `Hi TDFXDSJM/zhuangzi-interchapter-embedding`）。
> 私钥只留本机、不入库、不外传；如需撤销，在 Settings → Deploy keys 删掉该条即可。
> 旧的 classic PAT 此前一直有效，请尽快 **Revoke**。
>
> 小坑：Git Bash 内直接 `ssh -T git@github-zhuangzi` 会因中文用户名 / config 读取问题失败，
> 这不代表通道异常；验证请用 `git ls-remote origin`，详见 `docs/PUBLISHING.md`「本地 SSH 通道验证」。

```
C:\Users\天隐龙泽\WorkBuddy\2026-11-21-13-46-17\
└── dh-data-repo\          # 仓库（已上线 v0.1.0 / v0.2.0）
```
（`incoming_v1/` 本轮未使用；若定稿时另有新数据文件，仍可放这里走 `prepare_v1.py`。）

## 我会按顺序做的

| 步 | 动作 | 产物 |
|---|---|---|
| 1 | 回填 `README.md` / `CITATION.cff` / `.zenodo.json` 的 `authors`、`preferred-citation`、`related_identifiers` | 元数据 |
| 2 | 视期刊政策决定是否加 `paper/`（默认**只放引用信息**，不放 PDF） | 可选 |
| 3 | `python scripts/preflight.py --root . --out .` → 0 阻断项 | `MANIFEST.md` |
| 4 | `git add` → commit → push → 打 `v1.0.0` tag → 抽查远端文件与二进制 SHA-256 | 新版本地址 |
| 5 | 在 Zenodo 创建 release 归档 → 得到 DOI → 回填注释与 `CITATION.cff` / `.zenodo.json` → 再 push 一次 | 正式 DOI |

> `scripts/prepare_v1.py` 仍保留为通用批次导入工具（按 `size + mtime + SHA-256` 缓存，可断点续跑），
> 只落盘与出报告，**不 commit、不 push**。完工必须抽查，不只报「完成」。

## 一个仍须先确认的点

**论文全文 PDF 不要默认公开。**
数据、代码、图表、句向量公开没问题；但**待刊论文的全文 PDF** 是另一回事——版权通常已转给出版社，
多数期刊对见刊前公开全文、以及见刊后的自存档版本（accepted manuscript vs. version of record）与禁运期
有明确规定。默认做法是：仓库里只放论文的**引用信息**与数据可用性声明链接，不放 PDF；
若编辑部允许自存档，再明确放哪个版本。脚本默认把论文类文件标为「待确认、不复制」，需 `--include-paper` 才纳入。

> 题名已确认并四处同步；作者 / 单位 / ORCID 与期刊信息暂不填写。这两项不再是待确认点。

## 已解决（v0.2.0，无需再做）

- **论文题名**：统一为《〈庄子〉篇际关系再考——基于多嵌入模型的篇章向量综合研究》，
  `README.md` / `CITATION.cff` / `.zenodo.json` / `figures/README.md` 已同步。
- **第五模型**：`bge_large_zh_v1.5` 经作者确认未使用，已从 `data/embeddings/` 移除；
  当前只保留四个正文模型，共 111.43 MB；`convert_embeddings.py` 已加排除集合，重跑不会把它带回来。
- **embedding 体积与格式**：原始 5 个 `sentence.json` 合计约 1.01 GB、单文件 112–520 MB，全部超过
  GitHub 100 MB 硬限；已流式转为 NPY 1.0 / float32，仓库保留四模型 111.43 MB，最大单文件 69,238,864 字节。
- **行序对齐**：四个模型逐条核对 `code/sentences.json` 的 `text` / `source` / `index`，不一致数均为 0。
- **复现**：`scripts/rebuild_sentence_json.py` 从 `.npy` 本地重建 `sentence.json`，供
  `supplementary/code/robustness.py` 使用；重建产物已由 `.gitignore` 排除，不入库。
- **底本、模型标识与参数**：`supplementary/README.md`「文本与预处理」「模型与参数」「正文方案」。
- **附表**：S01–S15 共 24 个 CSV 已入库，中文文件名按 `cp437 → utf-8` 修复。

## 完成后你会拿到

- 更新后的仓库地址（不变）：`https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding`
- 冻结版本：`https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v1.0.0`
- 当前可用：`https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v0.2.0`
- 正式 DOI（若做 Zenodo 归档）：回填进注释与 `CITATION.cff`

## 顺带可以一起补的（v1.0.0 待办）

`/nfs/pretrains/...` 硬编码路径改为可配置、精简 `requirements.txt`、`figures/` PNG 绘图脚本、
`code/vectorize.py:5` 的个人邮箱（已随 v0.1.0 公开，移除需出新版本）。
