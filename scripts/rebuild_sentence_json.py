#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 .npy + code/sentences.json 重建原始 sentence.json，供复现脚本使用。

supplementary/code/robustness.py 期望 <emb-dir>/<模型>/sentence.json，
而仓库为控制体积只收录 float32 的 .npy。本脚本按需在本地重建原始 JSON
（会生成约 100–500 MB 文本，不要提交进仓库）。

用法：
    python scripts/rebuild_sentence_json.py --model sikubert --out /tmp/emb/sikubert/sentence.json
    python scripts/rebuild_sentence_json.py --repo <仓库根> --model bge_m3 --out ...
"""
from __future__ import annotations

import argparse
import array
import json
import re
import struct
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def read_npy(path: Path):
    with path.open("rb") as f:
        f.read(8)                                    # magic + version
        hlen = struct.unpack("<H", f.read(2))[0]
        header = f.read(hlen).decode("ascii")
        m = re.search(r"'shape':\s*\((\d+),\s*(\d+)\)", header)
        if not m:
            raise ValueError("无法解析 .npy shape：" + header)
        rows, cols = int(m.group(1)), int(m.group(2))
        raw = f.read()
    a = array.array("f")
    a.frombytes(raw)
    if len(a) != rows * cols:
        raise ValueError(".npy 数据长度与 shape 不符")
    return rows, cols, a


def main() -> int:
    ap = argparse.ArgumentParser(description="从 .npy 重建 sentence.json")
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent),
                    help="仓库根目录")
    ap.add_argument("--model", required=True,
                    help="模型目录名，如 sikubert / bge_m3 / Qwen3_Embedding_8B")
    ap.add_argument("--out", required=True, help="输出 sentence.json 路径")
    args = ap.parse_args()

    repo = Path(args.repo).resolve()
    npy = repo / "data" / "embeddings" / args.model / "sentence_vectors.npy"
    ref_path = repo / "code" / "sentences.json"
    if not npy.is_file():
        print("[错误] 找不到", npy)
        return 2
    ref = json.loads(ref_path.read_text(encoding="utf-8"))
    rows, cols, a = read_npy(npy)
    if rows != len(ref):
        raise ValueError("句数不一致：%d vs %d" % (rows, len(ref)))

    out = []
    for i, r in enumerate(ref):
        out.append({
            "text": r["text"],
            "source": r["source"],
            "index": r["index"],
            "vector": [float(a[i * cols + j]) for j in range(cols)],
        })
    path = Path(args.out).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=4), encoding="utf-8")
    print("已重建 %s：%d 句 × %d 维，%.1f MB" % (path, rows, cols, path.stat().st_size / 1048576))
    print("提示：该文件体积很大，仅用于本地复现，请勿加入 git。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
