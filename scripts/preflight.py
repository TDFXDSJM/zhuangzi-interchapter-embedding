#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""数据入库前体检：清单 / 体积 / 大文件 / 凭证文件 / 隐私疑似 / SHA-256 缓存。

用法：
    python scripts/preflight.py                      # 默认扫描 ./data
    python scripts/preflight.py --root ./data --out .
    python scripts/preflight.py --root . --no-cache # 全量重算哈希

退出码：0 = 无阻断项；1 = 存在阻断项；2 = 目录不存在 / 参数错误。
产物：MANIFEST.md（入库）、preflight-report.txt、.preflight-cache.json（后两者已忽略）。
仅用标准库，Windows / macOS / Linux 通用。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BIG_HARD = 100 * 1024 * 1024       # GitHub 单文件硬限
BIG_WARN = 50 * 1024 * 1024       # 建议阈值
TEXT_SCAN_LIMIT = 2 * 1024 * 1024
TEXT_SCAN_LINES = 200
TEXT_EXT = {".txt", ".csv", ".tsv", ".md", ".json", ".xml", ".yml", ".yaml", ".py"}
SKIP_DIR = {".git", "__pycache__", ".venv", "venv", "node_modules", ".idea", ".vscode", "incoming_v1"}
# 脚本自身产物与 .gitignore 忽略的缓存不入清单：
# MANIFEST.md 若被列出会自指，哈希随之无限变化；新增 ignored 缓存须同步此集合。
SKIP_FILE = {
    ".preflight-cache.json", "preflight-report.txt", "MANIFEST.md",
    ".emb_convert_cache.json", ".v1_import_cache.json", "v1_import_report.txt",
}

# 强阻断：几乎不可能是正常数据文件
SECRET_HARD = re.compile(
    r"(^\.env|^.*\.(pem|key|p12|pfx|htpasswd)$|credential|secret|私钥|密码|口令)",
    re.IGNORECASE,
)
# 提醒：token / password 在语料语言学里是常见词（如 token_freq.csv），只提示人工确认
SECRET_SOFT = re.compile(r"(token|passwd|password|api[_-]?key)", re.IGNORECASE)

PRIVACY = {
    "电子邮箱": re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    "手机号(疑似)": re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
    # 身份证正则两侧排除 . 与数字：避免把 17 位小数的浮点值（如 0.04025944776823766）误报为证件号
    "身份证号(疑似)": re.compile(r"(?<![\d.])\d{17}[\dXx](?![.\d])"),
}


def sha256_cached(path: Path, cache: dict, rel: str) -> str:
    """按 size+mtime 复用缓存，大文件不必每次重算；可用 --no-cache 强制重算。"""
    st = path.stat()
    sig = f"{st.st_size}:{int(st.st_mtime)}"
    hit = cache.get(rel)
    if isinstance(hit, dict) and hit.get("sig") == sig:
        return hit["sha256"]
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    digest = h.hexdigest()
    cache[rel] = {"sig": sig, "sha256": digest}
    return digest


def scan_privacy(path: Path) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return []
    # 每行截断：结果 JSON 常为单行数 MB，整行正则既慢又易误报
    head = "\n".join(line[:2000] for line in text.splitlines()[:TEXT_SCAN_LINES])
    return [f"{label}×{len(rx.findall(head))}"
            for label, rx in PRIVACY.items() if rx.search(head)]


def main() -> int:
    ap = argparse.ArgumentParser(description="数据入库前体检")
    ap.add_argument("--root", default="data", help="要扫描的目录（默认 ./data）")
    ap.add_argument("--out", default=".", help="报告与 MANIFEST 输出目录（默认当前目录）")
    ap.add_argument("--no-cache", action="store_true", help="忽略哈希缓存，全量重算")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out = Path(args.out).resolve()
    if not root.is_dir():
        print(f"[错误] 目录不存在：{root}")
        print("       数据未到位时属正常；到位后重新运行即可。")
        return 2
    out.mkdir(parents=True, exist_ok=True)

    cache_path = out / ".preflight-cache.json"
    cache: dict = {}
    if cache_path.is_file() and not args.no_cache:
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    rows: list[tuple] = []
    blockers: list[str] = []
    warnings: list[str] = []
    ext_stat: dict[str, list[int]] = {}
    total = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR]
        for name in filenames:
            if name in SKIP_FILE:
                continue
            p = Path(dirpath) / name
            if not p.is_file() or p.is_symlink():
                continue
            rel = str(p.relative_to(root)).replace(os.sep, "/")
            size = p.stat().st_size
            total += size
            ext = p.suffix.lower() or "(无扩展名)"
            e = ext_stat.setdefault(ext, [0, 0])
            e[0] += 1
            e[1] += size

            flags: list[str] = []
            if size >= BIG_HARD:
                flags.append("超过 100MB 硬限")
                blockers.append(f"{rel}\t{size / 1048576:.1f} MB\tGitHub 单文件硬限 100MB")
            elif size >= BIG_WARN:
                flags.append("超过 50MB 建议阈值")
                warnings.append(f"{rel}\t{size / 1048576:.1f} MB\t建议拆分或改存 Zenodo / Git LFS")
            if SECRET_HARD.search(name):
                flags.append("疑似凭证文件")
                blockers.append(f"{rel}\t文件名疑似凭证/密钥，确认后加入 .gitignore")
            elif SECRET_SOFT.search(name):
                flags.append("文件名含 token/password 等词（需人工确认）")
                warnings.append(f"{rel}\t文件名含 token/password 等词；语料学中可能是正常数据，人工确认即可")
            if p.suffix.lower() in TEXT_EXT and size <= TEXT_SCAN_LIMIT:
                hits = scan_privacy(p)
                if hits:
                    flags.append("疑似个人信息：" + "、".join(hits))
                    warnings.append(f"{rel}\t疑似个人信息 {'、'.join(hits)}（仅提示，需人工确认）")

            rows.append((rel, size, ext, sha256_cached(p, cache, rel), "；".join(flags)))

    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")

    md = [
        "# 数据清单（由 scripts/preflight.py 自动生成，请勿手改）",
        "",
        f"- 生成时间：{stamp}",
        f"- 扫描根目录：`{root}`",
        f"- 文件数：{len(rows)}",
        f"- 总体积：{total / 1048576:.2f} MB",
        "",
        "| 相对路径 | 大小 (字节) | 类型 | SHA-256 | 标记 |",
        "|---|---:|---|---|---|",
    ]
    for rel, size, ext, digest, flags in sorted(rows):
        md.append(f"| `{rel}` | {size} | `{ext}` | `{digest}` | {flags or '—'} |")
    if not rows:
        md.append("| _(空目录)_ | — | — | — | — |")
    # 以字节写并强制 LF：Windows 文本模式会把 \n 转成 CRLF，
    # 使 MANIFEST 自身换行与仓库内其他文件不一致。
    (out / "MANIFEST.md").write_bytes(("\n".join(md) + "\n").encode("utf-8"))

    rep = [
        "数据入库前体检报告",
        "=" * 40,
        f"时间：{stamp}",
        f"目录：{root}",
        f"文件数：{len(rows)}    总体积：{total / 1048576:.2f} MB",
        "",
        "[按扩展名统计]",
    ]
    for ext, (n, s) in sorted(ext_stat.items(), key=lambda x: -x[1][1]):
        rep.append(f"  {ext:<16} {n:>6} 个   {s / 1048576:>10.2f} MB")
    rep += ["", f"[阻断项] {len(blockers)} 条（必须处理后再 push）"]
    rep += ["  " + x for x in blockers] or ["  无"]
    rep += ["", f"[提醒项] {len(warnings)} 条（需人工确认）"]
    rep += ["  " + x for x in warnings] or ["  无"]
    rep += ["", "产物：MANIFEST.md（入库）、preflight-report.txt、.preflight-cache.json（后两者已忽略）"]
    text = "\n".join(rep) + "\n"
    (out / "preflight-report.txt").write_text(text, encoding="utf-8")
    print(text)
    return 1 if blockers else 0


if __name__ == "__main__":
    sys.exit(main())
