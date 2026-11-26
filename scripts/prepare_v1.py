#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.0.0 批次入库准备：分类 / 体积检查 / 断点续跑复制 / 生成报告。

用法：
    python scripts/prepare_v1.py --src ../incoming_v1 --dest . --dry-run
    python scripts/prepare_v1.py --src ../incoming_v1 --dest .
    python scripts/prepare_v1.py --src ../incoming_v1 --dest . --include-paper

只做本地落盘与报告，**不 commit、不 push**。
论文类文件默认不复制（需确认期刊自存档政策），加 --include-paper 才纳入。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HARD = 100 * 1024 * 1024      # GitHub 单文件硬限
WARN = 50 * 1024 * 1024      # 建议阈值
TEXT_BLOAT_EXT = {".json", ".jsonl", ".csv", ".tsv", ".txt"}
PAPER_EXT = {".pdf", ".docx", ".doc", ".tex"}
DATA_EXT = {".npy", ".npz", ".parquet", ".safetensors", ".h5", ".hdf5",
            ".pkl", ".csv", ".tsv", ".json", ".jsonl", ".txt", ".md", ".yaml", ".yml"}
SKIP_DIR = {".git", "__pycache__", ".venv", "venv", "node_modules", ".idea", ".vscode"}
SECRET_HARD = re.compile(
    r"(^\.env|^.*\.(pem|key|p12|pfx|htpasswd)$|credential|secret|私钥|密码|口令)",
    re.IGNORECASE,
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def classify(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in PAPER_EXT:
        return "paper"
    if ext in DATA_EXT:
        return "data"
    return "misc"


def target_rel(cat: str, rel: str) -> Path:
    if cat == "paper":
        return Path("paper") / rel
    if cat == "data":
        return Path("data/embeddings") / rel
    return Path("data/misc") / rel


def main() -> int:
    ap = argparse.ArgumentParser(description="v1.0.0 批次入库准备")
    ap.add_argument("--src", required=True, help="新数据所在目录")
    ap.add_argument("--dest", default=str(Path(__file__).resolve().parent.parent),
                    help="仓库根目录（默认脚本所在仓库）")
    ap.add_argument("--dry-run", action="store_true", help="只出报告，不复制文件")
    ap.add_argument("--include-paper", action="store_true",
                    help="纳入论文类文件（默认跳过，须先确认期刊自存档政策）")
    args = ap.parse_args()

    src, dest = Path(args.src).resolve(), Path(args.dest).resolve()
    if not src.is_dir():
        print("[错误] 源目录不存在：", src)
        print("       十二月初把新文件放进来后重跑即可。")
        return 2
    dest.mkdir(parents=True, exist_ok=True)

    cache_path = dest / ".v1_import_cache.json"
    cache: dict = {}
    if cache_path.is_file():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    rows, blockers, warnings = [], [], []
    copied = skipped = 0

    for dirpath, dirnames, filenames in os.walk(src):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR]
        for name in filenames:
            p = Path(dirpath) / name
            if not p.is_file() or p.is_symlink():
                continue
            rel = str(p.relative_to(src)).replace(os.sep, "/")
            size = p.stat().st_size
            cat = classify(p)
            flags, blocked = [], False
            drel = target_rel(cat, rel)
            status = ""

            if size >= HARD:
                flags.append("超过 100MB 硬限")
                blockers.append(f"{rel}\t{size / 1048576:.1f} MB\tGitHub 单文件硬限，需分片或改存 Zenodo")
                blocked = True
            elif size >= WARN:
                flags.append("超过 50MB")
                warnings.append(f"{rel}\t{size / 1048576:.1f} MB\t建议拆分或压缩")
            if p.suffix.lower() in TEXT_BLOAT_EXT and size >= WARN:
                warnings.append(f"{rel}\t文本格式存大矩阵易膨胀，建议转 .npy/.npz/.parquet")
            if SECRET_HARD.search(name):
                flags.append("疑似凭证文件")
                blockers.append(f"{rel}\t文件名疑似凭证/密钥，确认后排除")
                blocked = True

            if cat == "paper" and not args.include_paper:
                status = "待确认（论文类，未复制）"
                rows.append((rel, cat, size, str(drel), status))
                continue
            if blocked:
                status = "阻断（未复制）"
                rows.append((rel, cat, size, str(drel), status))
                continue

            target = dest / drel
            sig = f"{size}:{int(p.stat().st_mtime)}"
            hit = cache.get(rel)
            if isinstance(hit, dict) and hit.get("sig") == sig and target.is_file():
                skipped += 1
                status = "已入库（缓存命中，跳过）"
                rows.append((rel, cat, size, str(drel), status))
            elif args.dry_run:
                status = "dry-run 未复制"
                rows.append((rel, cat, size, str(drel), status))
            else:
                digest = sha256(p)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, target)
                cache[rel] = {"sig": sig, "sha256": digest, "dest": str(drel)}
                copied += 1
                status = "；".join(flags) if flags else "已复制"
                rows.append((rel, cat, size, str(drel), status))

            done = copied + skipped
            if done and done % 10 == 0:
                print(f"进度：已处理 {done} 个文件…")

    if not args.dry_run:
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    head = [
        "# v1.0.0 批次入库报告（自动生成，请勿手改）", "",
        f"- 生成时间：{stamp}",
        f"- 源目录：`{src}`",
        f"- 目标仓库：`{dest}`",
        f"- 模式：{'dry-run（未复制）' if args.dry_run else '实跑'}",
        f"- 复制 {copied} / 跳过 {skipped} / 阻断 {len(blockers)} / 提醒 {len(warnings)}",
        "",
        "| 源相对路径 | 类别 | 大小 (字节) | 目标路径 | 状态 |",
        "|---|---|---:|---|---|",
    ]
    for rel, cat, size, drel, status in sorted(rows):
        head.append(f"| `{rel}` | {cat} | {size} | `{drel}` | {status} |")
    if not rows:
        head.append("| _(空目录)_ | — | — | — | — |")
    head += ["", "## 阻断项", ""] + ([f"- {x}" for x in blockers] or ["- 无"])
    head += ["", "## 提醒项", ""] + ([f"- {x}" for x in warnings] or ["- 无"])
    head += ["", "> 论文类文件默认不复制；确认期刊自存档政策后加 `--include-paper` 重跑。",
             "> 本脚本不 commit、不 push；后续由人工确认后执行。"]
    report = "\n".join(head) + "\n"
    docs = dest / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "V1_IMPORT_REPORT.md").write_text(report, encoding="utf-8")
    (dest / "v1_import_report.txt").write_text(report, encoding="utf-8")

    print(report)
    print(f"报告：{docs / 'V1_IMPORT_REPORT.md'}")
    return 1 if blockers else 0


if __name__ == "__main__":
    sys.exit(main())
