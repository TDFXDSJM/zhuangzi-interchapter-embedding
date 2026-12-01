# 发布流程备忘

> 状态（2026-12-01）：**v0.2.0 已上线** — `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding`
> （public、默认分支 `main`、tag `v0.1.0` 与 `v0.2.0`）。
> v0.2.0 收录四模型句向量（111.43 MB）与 S01–S15 附表、稳健性检验脚本；
> 推送后按 SHA-256 抽查远端二进制。论文题名已统一为
> **《〈庄子〉篇际关系再考——基于多嵌入模型的篇章向量综合研究》**；论文已待刊、按编辑部要求做最后修改；许可 CC BY 4.0。
> **v1.0.0 待论文定稿**：作者 / 单位 / ORCID、期刊 / 年份 / DOI、Zenodo 归档，交接见 `docs/V1_HANDOFF.md`。
>
> 补丁记录一（2026-12-01）：`v0.2.0` 发布后约 30 分钟内，发现 Windows `core.autocrlf` 把 10 个文本文件的
> 工作副本转成 CRLF，使 `MANIFEST.md` 记录的 SHA-256 与远端 raw（LF）不一致。已加 `.gitattributes`
> 强制 `eol=lf`、重新生成 `MANIFEST.md`，并把 `v0.2.0` tag 重建到修正后的提交。该 tag 当时**尚未被外部
> 引用、未触发 Zenodo 归档**，故冻结地址不变；二进制 `.npy`、CSV、PNG、PDF 均不受影响，抽查一致。
>
> 补丁记录二（2026-12-01）：作者确认论文题名统一为《〈庄子〉篇际关系再考——基于多嵌入模型的篇章向量综合研究》，
> 第五模型 `bge_large_zh_v1.5` 未使用并移除；作者 / 单位 / ORCID 与期刊 / 年份 / DOI 按作者要求**暂不填写**。
> `v0.2.0` tag 再次重建到校正后提交；该 tag 发布不足一小时、**未被外部引用、未触发 Zenodo 归档**，冻结地址不变。
>
> 通道变更（2026-12-01）：已配置 SSH deploy key（专用 ed25519 密钥、Allow write access），
> `origin` 改走 SSH 别名 `github-zhuangzi`，此后推送不再需要 PAT；旧的 classic PAT 建议撤销。

### 本地 SSH 通道验证（2026-12-01 复核）

实际推送由 `git` 发起，已实测 `git ls-remote origin` 与 `git push --dry-run origin main` 均成功
（`Everything up-to-date`），deploy key 认证回显
`Hi TDFXDSJM/zhuangzi-interchapter-embedding! You've successfully authenticated`。
因此 `v1.0.0` 直接 `git push` 即可，无需 PAT。

注意：Git Bash 自带的 `/usr/bin/ssh` 在这台**中文用户名**机器上不自动读取
`C:\Users\天隐龙泽\.ssh\config`，且内部 `~` 展开会按 GBK 处理中文路径，
所以直接执行 `ssh -T git@github-zhuangzi` 会报 `Could not resolve hostname github-zhuangzi`
或 `no such identity`。**这不代表推送通道坏了**——`git` 走的是另一套 ssh，已实测正常。
需要手动验证时用以下任一方式（推荐前两个）：

```bash
git ls-remote origin                    # 只读，最快
git push --dry-run origin main          # 含认证与写权限协商
ssh -F /dev/null -i 'C:/Users/天隐龙泽/.ssh/zhuangzi_deploy' \
    -o IdentitiesOnly=yes -o StrictHostKeyChecking=no \
    -o UserKnownHostsFile=/dev/null -l git -T github.com
```

第三条用绝对路径绕开 config 与 `~` 展开，`-F /dev/null` / `UserKnownHostsFile=/dev/null`
只用于一次性诊断，不写入本机配置。不要为此改动 `origin` 或 `~/.ssh/config`。

## 论文注释里的地址

| 形式 | 地址 | 状态 | 适合 |
|---|---|---|---|
| **GitHub 仓库 URL** | `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding` | 已可用 | 数据可用性声明，今天就能填 |
| **冻结版本 v0.2.0** | `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v0.2.0` | 已可用 | 学术引用更稳，含本批全部数据 |
| 冻结版本 v0.1.0 | `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding/tree/v0.1.0` | 已可用 | 上一版，不含 embedding 与附表 |
| **Zenodo DOI** | `https://doi.org/10.5281/zenodo.XXXXXXX` | 待 `v1.0.0` 归档 | 期刊常要求的持久化标识、长期保存 |

**建议**：编辑部若没指定 DOI，先填 GitHub 仓库 URL 或 `tree/v0.2.0`；若要 DOI，用 GitHub 账号登录 Zenodo 授权该仓库 → 创建 release → 得到 DOI 回填注释。Zenodo 一旦发布即生成永久 DOI、记录不可删，只能出新版本修订，所以建议与 `v1.0.0` 一起做，只留一个正式 DOI。

## 版本

| 版本 | 内容 | 时机 |
|---|---|---|
| `v0.1.0` | `figures/`（5 PNG + 1 CSV）、`code/`（3 脚本 + 白文语料 + 3 切分 JSON + requirements）、`results/`（4×(1 JSON + 5 PDF)） | 已发布 2026-11-26 |
| `v0.2.0` | `data/embeddings/`（4 模型 `.npy` + `meta.json`，111.43 MB）、`supplementary/`（S01–S15 共 24 CSV + `robustness.py` + README）、`docs/EMBEDDINGS.md` 与转换报告、两个转换/重建脚本 | 已发布 2026-11-30，2026-12-01 校正 |
| `v1.0.0` | 定稿论文信息（作者 / 单位 / ORCID、期刊 / 年份 / DOI）、Zenodo 归档与正式 DOI、精简依赖、PNG 绘图脚本 | 论文定稿后 |

- **为什么不是 `v1.0.0`**：原定 `v1.0.0` 需含论文定稿信息，而本批只到数据与补充材料，期刊 / 年份 / DOI 与作者信息均未定（题名已定），故先发 `v0.2.0`，把 `v1.0.0` 留给正式定稿。
- `v0.1.0` / `v0.2.0` 已推 GitHub 并打 tag；**Zenodo 归档随 `v1.0.0` 一起做**，正式 DOI 只留一个。

## v1.0.0 交接（论文定稿后）

完整清单见 [`docs/V1_HANDOFF.md`](V1_HANDOFF.md)。要点：

- 数据部分已提前完成，不再需要走 `incoming_v1/` 导入批次。
- 你只需：给定稿论文信息（作者 / 单位 / ORCID、期刊、年份、DOI）；若要 Zenodo DOI，另在网页端授权。题名已确认，写权限已由 SSH deploy key 配好，**无需再给 PAT**。
- 我执行：回填元数据 → 可选补 `paper/` → `preflight.py` → commit → push → 打 `v1.0.0` tag → Zenodo 归档 → DOI 回填 → 抽查远端。
- `scripts/prepare_v1.py` 保留为通用批次导入工具（分类、体积检查、断点续跑），只落盘与出报告，**不 commit、不 push**。

**仍须先确认的点**：

1. **论文全文 PDF 不默认公开** —— 待刊论文版权通常已转出版社，多数期刊对见刊前公开全文、自存档版本与禁运期有规定。默认只放论文的引用信息与数据可用性声明链接；`prepare_v1.py` 默认把论文类文件标为「待确认、不复制」，需 `--include-paper` 才纳入。
2. 题名**已确认**，作者 / 单位 / ORCID 与期刊信息按作者要求暂不填写，届时一并回填。

**已解决（v0.2.0）**：embedding 体积与格式 —— 原始 5 个 `sentence.json` 合计约 1.01 GB、单文件 112–520 MB，全部超过 GitHub 100 MB 硬限；已流式转为 NPY 1.0 / float32，仓库保留四模型 111.43 MB，最大单文件 69,238,864 字节。行序与 `code/sentences.json` 逐条核对（不一致 0），维度、归一化、模型标识与复现方式见 `docs/EMBEDDINGS.md`。

## 许可

已定 **CC BY 4.0**（自由复用、须署名）。全文取自
`https://creativecommons.org/licenses/by/4.0/legalcode.txt`（官方纯文本，18 657 字节），已写入 `LICENSE`；
`CITATION.cff` 的 `license` 与 `.zenodo.json` 的 `license.id` 已同步为 `CC-BY-4.0` / `cc-by-4.0`；
`supplementary/README.md` 亦标注 CC BY 4.0。若要改 **CC0 1.0**，说一声，我换全文并同步三处。代码若需单独许可，可另加 MIT。

## 署名与个人信息

- 论文已待刊，`code/*.py` 里的 `# @Author : Qing` 保留。
- `code/vectorize.py:5` 的个人邮箱注释**已随 `v0.1.0` 公开、不可撤回**；如需移除，须出新版本并说明。
- `results/` 的 20 张 PDF 元数据只有 Matplotlib 的 Creator / Producer，无署名；`wsl.docx`（含本地用户名线索）未纳入；源目录为只读复制，未改动、未删除任何文件。
- `supplementary/` 的 CSV 中文文件名在解压时按 `cp437 → utf-8` 修复（源 zip 未设 UTF-8 flag），未改动内容。
- **不要把 token 写进仓库或任何文档**；本地 `origin` 已改走 SSH，不含任何凭据。

## 复现障碍（v1.0.0 补）

已由 `supplementary/README.md` 补齐：语料底本、句子切分规则、四模型权重标识与调用参数、正文方案与附表定义。
仍待补：`/nfs/pretrains/...` 硬编码服务器模型路径改为可配置、`requirements.txt` 为含 CUDA 的全量 `pip freeze`（非最小依赖）、
`figures/` 竖版 PNG 绘图脚本暂缺（`plot.py` 输出 16:9 横向 PDF）。详见 `code/README.md`。

## 入库前体检

```bash
python scripts/preflight.py --root . --out .
python scripts/convert_embeddings.py --zip <embeddings.zip>      # 生成 data/embeddings/（已跑）
python scripts/rebuild_sentence_json.py --model sikubert --out /tmp/emb/sikubert/sentence.json  # 本地复现用
python scripts/prepare_v1.py --src ../incoming_v1 --dest . --dry-run   # 通用批次导入
```

`preflight.py` 产出 `MANIFEST.md`（含 SHA-256，入库）、`preflight-report.txt` 与 `.preflight-cache.json`（后两者已忽略）；
`convert_embeddings.py` 产出 `.emb_convert_cache.json`（已忽略）与 `docs/EMBEDDING_CONVERSION_REPORT.md`；
`prepare_v1.py` 产出 `docs/V1_IMPORT_REPORT.md`（入库）与缓存。

## 不可逆节点

| 动作 | 为什么不可逆 | 前置核对 |
|---|---|---|
| push 到 **public** 仓库 | 公开即被爬虫 / 镜像 / 存档抓取，撤回不等于没公开过 | `MANIFEST.md` + README |
| GitHub release / tag | 触发 Zenodo 归档 | tag 内容须与论文版本一致 |
| **Zenodo 发布** | 生成永久 DOI，记录不可删除，只能出新版本 | 署名、许可、题名、DOI 回填位 |

## 体积限制

GitHub 单文件硬上限 **100 MB**，仓库总量建议 < 1 GB。
`v0.1.0` 为 9.85 MB；`v0.2.0` 收录 111.43 MB，累计约 121 MB。
当前最大单文件为 `data/embeddings/Qwen3_Embedding_8B/sentence_vectors.npy`（69,238,864 字节）。
原始 `sentence.json` 未入库，本地重建产物已由 `.gitignore` 排除。
