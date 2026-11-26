# 发布流程备忘

> 状态（2026-11-26 16:06）：论文**已待刊**，按编辑部要求做最后修改 → 双盲与「提前公开结论」的顾虑解除，可公开。
> v0.1.0 内容已齐（48 个入库文件，约 9.85 MB）；本地 `git init -b main` 已完成；许可已定 **CC BY 4.0**（官方全文见 `LICENSE`）。
> **待 GitHub 授权 → 建 public 仓库 → push → 打 `v0.1.0` tag。**

## 你只需要做两件事

1. 连接 GitHub（或给我一个 fine-grained PAT，仅 `repo` 权限，用完即撤销）。
2. 确认仓库名，以及论文注释里要填哪种地址（见下）。

其余（git 身份、commit、建仓、push、tag、MANIFEST）我来做。

## 论文注释里的地址

| 形式 | 样子 | 何时能拿到 | 适合 |
|---|---|---|---|
| **GitHub 仓库 URL** | `https://github.com/TDFXDSJM/zhuangzi-interchapter-embedding` | **建仓后立刻** | 数据可用性声明先填这个，今天就能写进注释 |
| **Zenodo DOI** | `https://doi.org/10.5281/zenodo.XXXXXXX` | 需再用 GitHub 账号登录 Zenodo 点一次发布 | 期刊常要求的持久化标识；版本冻结、长期保存 |

**建议**：编辑部若没指定 DOI，先填 GitHub 仓库 URL；若要 DOI，我在建仓后给你 Zenodo 的三步操作，归档完把 DOI 替换进注释即可。注意 Zenodo 一旦发布即生成永久 DOI、记录不可删，只能出新版本修订。

## 版本

| 版本 | 内容 | 时机 |
|---|---|---|
| `v0.1.0` | `figures/`（5 PNG + 1 CSV）、`code/`（3 脚本 + 白文语料 + 3 切分 JSON + requirements）、`results/`（4×(1 JSON + 5 PDF)） | 现在 |
| `v1.0.0` | 论文定稿信息（期刊 / 年份 / DOI）、语料底本来源、模型权重版本标识、精简依赖、PNG 绘图脚本 | 编辑部要求的最后修改完成后 |

- `v0.1.0` 先推 GitHub 并打 tag；**Zenodo 归档建议随 `v1.0.0` 一起做**，正式 DOI 只留一个，引用不乱。
- 若编辑部现在就要 DOI，也可对 `v0.1.0` 归档（会出现版本 DOI 与概念 DOI 并存，引用时须注明版本）。

## 许可

已定 **CC BY 4.0**（自由复用、须署名，人文数据集常规选择）。全文取自
`https://creativecommons.org/licenses/by/4.0/legalcode.txt`（官方纯文本，18 657 字节），已写入 `LICENSE`；
`CITATION.cff` 的 `license` 与 `.zenodo.json` 的 `license.id` 已同步为 `CC-BY-4.0` / `cc-by-4.0`。
若要改 **CC0 1.0**（放弃署名要求，部分资助方要求），说一声，我换全文并同步三个位置。代码若需单独许可，可另加 MIT。

## 署名与个人信息

- 论文已待刊，`code/*.py` 里的 `# @Author : Qing` **保留**（不再有破盲问题）。
- `code/vectorize.py:5` 有一行个人邮箱注释，公开后会永久留在仓库；**建议删这一行**（不影响署名与代码）。要删我一次改好，要留也行。
- `results/` 的 20 张 PDF 元数据只有 Matplotlib 的 Creator / Producer，无署名；`wsl.docx`（WSL 速记，含本地用户名线索）未纳入；源目录为只读复制，未改动、未删除任何文件。

## 复现障碍（v1.0.0 补，不阻塞发布）

`/nfs/pretrains/...` 硬编码服务器模型路径、`requirements.txt` 为含 CUDA 的全量 `pip freeze`、语料底本未标注、`figures/` PNG 绘图脚本暂缺（`plot.py` 输出 16:9 横向 PDF）、模型权重版本标识未记录。详见 `code/README.md`。

## 入库前体检

```bash
python scripts/preflight.py --root . --out .
```

产出 `MANIFEST.md`（含 SHA-256，入库）、`preflight-report.txt` 与 `.preflight-cache.json`（后两者已忽略）。当前 **0 阻断项**；提醒项仅 `code/vectorize.py` 的个人邮箱与文档里的示例 noreply 邮箱。

## 发布命令（授权后执行）

```bash
git config --local user.name  "<GitHub 用户名>"
git config --local user.email "<注册邮箱或 ID+username@users.noreply.github.com>"
git add . && git status           # 逐项核对，确认没漏数据、也没混进缓存
git commit -m "Release v0.1.0: Zhuangzi interchapter embedding dataset"
git tag -a v0.1.0 -m "Dataset accompanying the forthcoming paper"
# 建 public 仓库并 push（GitHub connector / gh / REST API 三选一）
```

> 授权三选一：连接 GitHub connector；或给我 fine-grained PAT（仅 `repo` 权限，用完撤销）；或你在网页建一个空 public 仓库、把地址给我，我推上去。
> **不要把 token 写进仓库或任何文档。**

## 不可逆节点

| 动作 | 为什么不可逆 | 前置核对 |
|---|---|---|
| push 到 **public** 仓库 | 公开即被爬虫 / 镜像 / 存档抓取，撤回不等于没公开过 | `MANIFEST.md` + README 草稿 |
| GitHub release / tag | 触发 Zenodo 归档 | tag 内容须与论文版本一致 |
| **Zenodo 发布** | 生成永久 DOI，记录不可删除，只能出新版本 | 署名、许可、DOI 回填位 |

## 体积限制

GitHub 单文件硬上限 **100 MB**，仓库总量建议 < 1 GB。当前 9.85 MB，无问题；最大单文件为 `results/Qwen3_Embedding_8B/analysis_chapter_weighted_mean.json`（约 3 MB）。
