#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 embeddings.zip 内的 sentence.json 无损转为 .npy（流式、断点续跑）。

原始 JSON 共约 1.01 GB、单文件最大 496 MB，均超过 GitHub 100 MB 单文件硬限；
本脚本直接从 zip 流式读取，不解压 1 GB 文本，只输出紧凑的 float32 矩阵。

用法：
    python scripts/convert_embeddings.py --zip <embeddings.zip 路径>
    python scripts/convert_embeddings.py --zip ... --dest <仓库根> --force

输出：data/embeddings/<模型>/sentence_vectors.npy + meta.json、docs/EMBEDDING_CONVERSION_REPORT.md
仅本地落盘与出报告，不 commit、不 push。
"""
from __future__ import annotations

import argparse
import array
import hashlib
import io
import json
import re
import struct
import sys
import zipfile
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SAMPLE_IDS = {0, 1, 2113, 4224, 4225}
TEXT_RE = re.compile(r'^"text":\s*(".*"),?\s*$')
SOURCE_RE = re.compile(r'^"source":\s*(".*"),?\s*$')
INDEX_RE = re.compile(r'^"index":\s*(-?\d+),?\s*$')
NUM_RE = re.compile(r'^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$')


def write_npy(path: Path, arr: array.array, rows: int, cols: int) -> None:
    """写 NPY 1.0（小端 float32），不依赖 numpy。"""
    header = "{'descr': '<f4', 'fortran_order': False, 'shape': (%d, %d), }" % (rows, cols)
    pad = (16 - ((10 + len(header) + 1) % 16)) % 16
    header = header + " " * pad + "\n"
    assert (10 + len(header)) % 16 == 0
    with path.open("wb") as f:
        f.write(b"\x93NUMPY\x01\x00")
        f.write(struct.pack("<H", len(header)))
        f.write(header.encode("ascii"))
        if sys.byteorder != "little":
            a = array.array("f", arr)
            a.byteswap()
            f.write(a.tobytes())
        else:
            f.write(arr.tobytes())


def read_npy_data(path: Path) -> array.array:
    with path.open("rb") as f:
        f.read(8)                                   # magic + version
        hlen = struct.unpack("<H", f.read(2))[0]
        f.read(hlen)
        raw = f.read()
    a = array.array("f")
    a.frombytes(raw)
    return a


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_member(fp):
    """逐行解析 pretty-printed JSON 数组，yield (index, source, text, vals[float64])。"""
    buf, in_vec = [], False
    cur_idx = cur_src = cur_text = None
    for raw in fp:
        s = raw.strip()
        if not s:
            continue
        if s.startswith('"vector"'):
            in_vec, buf = True, []
            continue
        if in_vec:
            if s.startswith(']'):
                yield cur_idx, cur_src, cur_text, [float(x) for x in buf]
                in_vec, buf = False, []
                cur_idx = cur_src = cur_text = None
            elif NUM_RE.match(s.rstrip(',')):
                buf.append(s.rstrip(','))
            continue
        m = TEXT_RE.match(s)
        if m:
            cur_text = json.loads(m.group(1))
            continue
        m = SOURCE_RE.match(s)
        if m:
            cur_src = json.loads(m.group(1))
            continue
        m = INDEX_RE.match(s)
        if m:
            cur_idx = int(m.group(1))


def main() -> int:
    ap = argparse.ArgumentParser(description="embedding JSON → .npy（流式无损转换）")
    ap.add_argument("--zip", required=True, help="embeddings.zip 路径")
    ap.add_argument("--dest", default=str(Path(__file__).resolve().parent.parent),
                    help="仓库根目录")
    ap.add_argument("--force", action="store_true", help="忽略缓存强制重算")
    args = ap.parse_args()

    zpath, dest = Path(args.zip).resolve(), Path(args.dest).resolve()
    if not zpath.is_file():
        print("[错误] 找不到压缩包：", zpath)
        return 2
    ref_path = dest / "code" / "sentences.json"
    if not ref_path.is_file():
        print("[错误] 找不到参照文本：", ref_path)
        return 2
    ref = json.loads(ref_path.read_text(encoding="utf-8"))

    cache_path = dest / ".emb_convert_cache.json"
    cache = {}
    if cache_path.is_file() and not args.force:
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            cache = {}

    z = zipfile.ZipFile(zpath)
    # 作者确认 bge_large_zh_v1.5 未用于本研究，不纳入仓库（2026-12-01）；
    # 加排除集合可保证将来重跑本脚本不会把它重新生成出来。
    EXCLUDE_MODELS = {"bge_large_zh_v1.5"}
    members = [i for i in z.infolist()
               if i.filename.endswith("/sentence.json")
               and i.filename.split("/")[0] not in EXCLUDE_MODELS]
    rows = []

    for info in members:
        model = info.filename.split("/")[0]
        key = "%s|%d|%d" % (info.filename, info.file_size, info.CRC)
        outdir = dest / "data" / "embeddings" / model
        npy = outdir / "sentence_vectors.npy"
        if not args.force and cache.get(key) and npy.is_file():
            rows.append((model, info.file_size, npy.stat().st_size, "跳过（缓存命中）",
                         None, None, None, None))
            print("模型 %s：缓存命中，跳过" % model, flush=True)
            continue

        print("处理模型 %s（源 %.1f MB）…" % (model, info.file_size / 1048576), flush=True)
        arr = array.array("f")
        samples, mism = {}, []
        n, dim = 0, None
        with io.TextIOWrapper(z.open(info.filename), encoding="utf-8") as fp:
            for idx, src, text, vals in parse_member(fp):
                if dim is None:
                    dim = len(vals)
                if len(vals) != dim:
                    raise ValueError("%s 第 %d 条维度不一致：%d vs %d" % (model, n, len(vals), dim))
                if n in SAMPLE_IDS:
                    samples[n] = vals
                arr.extend(vals)                 # C 层转 float32
                if n < len(ref):
                    r = ref[n]
                    if (r.get("text") != text or r.get("source") != src
                            or r.get("index") != idx):
                        mism.append(n)
                n += 1
                if n % 1000 == 0:
                    print("  %s：已解析 %d 句…" % (model, n), flush=True)

        if n != len(ref):
            raise ValueError("%s 句数 %d 与 code/sentences.json 的 %d 不一致" % (model, n, len(ref)))
        if len(arr) != n * dim:
            raise ValueError("%s 写出长度异常" % model)

        outdir.mkdir(parents=True, exist_ok=True)
        write_npy(npy, arr, n, dim)
        back = read_npy_data(npy)
        max_err = 0.0
        for pos, vals in samples.items():
            for j, v in enumerate(vals):
                max_err = max(max_err, abs(float(back[pos * dim + j]) - v))
        lossless = (max_err == 0.0)
        digest = sha256(npy)
        meta = {
            "model": model,
            "source_archive": zpath.name,
            "source_member": info.filename,
            "source_bytes": info.file_size,
            "n_sentences": n,
            "dim": dim,
            "shape": [n, dim],
            "dtype": "<f4 (float32, little-endian)",
            "row_order": "与 code/sentences.json 行序一致，逐条核对",
            "text_check_mismatches": len(mism),
            "lossless_float32": lossless,
            "max_abs_error_on_samples": max_err,
            "sha256": digest,
            "note": "原始 sentence.json 超过 GitHub 100MB 单文件限制，未入库；"
                     "可用 scripts/rebuild_sentence_json.py 重建供 code/robustness.py 使用",
        }
        (outdir / "meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cache[key] = {"npy": str(npy.relative_to(dest).as_posix()), "sha256": digest}
        rows.append((model, info.file_size, npy.stat().st_size, "已转换", n, dim,
                     len(mism), lossless))
        print("  %s 完成：%d 句 × %d 维，%.1f MB，核对不一致 %d，无损 %s"
              % (model, n, dim, npy.stat().st_size / 1048576, len(mism), lossless),
              flush=True)

    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    total = sum(r[2] for r in rows)
    lines = [
        "# embedding 转换报告（自动生成）", "",
        "- 生成时间：" + datetime.now().astimezone().isoformat(timespec="seconds"),
        "- 源压缩包：`%s`" % zpath,
        "- 输出总量：%.2f MB（原始约 1.01 GB）" % (total / 1048576),
        "",
        "| 模型 | 原始大小 (字节) | .npy 大小 (字节) | 状态 | 句数 | 维度 | 文本核对不一致 | float32 无损 |",
        "|---|---:|---:|---|---:|---:|---:|---|",
    ]
    for model, src, out, status, n, dim, mism, lossless in rows:
        lines.append("| `%s` | %d | %d | %s | %s | %s | %s | %s |" % (
            model, src, out, status,
            n if n is not None else "—", dim if dim is not None else "—",
            mism if mism is not None else "—",
            ("是" if lossless else "否") if lossless is not None else "—"))
    lines += [
        "", "> 转换方式为逐行流式解析 → `array('f')`（float32 小端）→ NPY 1.0。",
        "> 抽样回读与原始 float64 值比对；`lossless_float32` 为真表示无精度损失。",
        "> 行序、text / source / index 已与 `code/sentences.json` 逐条核对。",
        "> 原始 `sentence.json` 未入库；复现脚本见 `scripts/rebuild_sentence_json.py`。",
    ]
    report = "\n".join(lines) + "\n"
    (dest / "docs").mkdir(parents=True, exist_ok=True)
    (dest / "docs" / "EMBEDDING_CONVERSION_REPORT.md").write_text(report, encoding="utf-8")
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
