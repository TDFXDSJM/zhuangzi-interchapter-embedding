# -*- coding: utf-8 -*-
# @File    :   vectorize.py
# @Time    :   2024/08/05 21:01:09
# @Author  :   Qing
# @Email   :   aqsz2526@outlook.com
"""
处理庄子文本，将文本转化为向量表示
- 句子级别（主要）
- 段落/篇章级别通过聚合得到（见 analyze.py）
"""

import re
import json
import os
import torch
import numpy as np
from loguru import logger
from dataclasses import dataclass
from typing import List, Optional
from tqdm import tqdm
from sentence_transformers import SentenceTransformer


# ==================== Data Classes ====================

@dataclass
class BaseData:
    def todict(self):
        return self.__dict__


@dataclass
class Sentence(BaseData):
    text: str
    source: str
    index: int
    vector: Optional[List[float]] = None
    encoding_model: Optional[str] = None


@dataclass
class Paragraph(BaseData):
    text: str
    source: str
    index: int
    vector: Optional[List[float]] = None
    encoding_model: Optional[str] = None


@dataclass
class Chapter(BaseData):
    title: str
    text: str
    vector: Optional[List[float]] = None
    encoding_model: Optional[str] = None


# ==================== Utilities ====================

def save_json(data, filename):
    with open(filename, 'w', encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def process_txt(txt_path="./zhuangzi.txt"):
    """读取txt文本，按《》分割章节

    Returns:
        sentences: List[Sentence]
        paragraphs: List[Paragraph]
        chapters: List[Chapter]
    """
    lines = [line.strip() for line in open(txt_path, "r", encoding="utf-8").readlines() if line.strip()]
    sentences, paragraphs, chapters = [], [], []

    chapter_name, sentence_index, paragraph_index = None, 0, 0
    chapter_paragraphs = []

    for line in lines:
        if line.startswith("《"):
            # 跳过分卷标题（如"《外篇》　骈拇　马蹄　..."）
            if line.count("《") > 1 or "篇" in line.replace("《", "").replace("》", "")[:6]:
                continue
            if chapter_name is None:
                chapter_name = line
                chapter_paragraphs, paragraph_index = [], 0
            else:
                chapter = Chapter(chapter_name, "\n".join(p.text for p in chapter_paragraphs))
                chapters.append(chapter)
                paragraphs.extend(chapter_paragraphs)

                chapter_name = line
                chapter_paragraphs = []
                paragraph_index = 0
            continue
        if chapter_name is not None:
            chapter_paragraphs.append(
                Paragraph(line, chapter_name, paragraph_index)
            )
            paragraph_index += 1

    # 处理最后一个章节
    if chapter_name is not None and chapter_paragraphs:
        chapter = Chapter(chapter_name, "\n".join(p.text for p in chapter_paragraphs))
        chapters.append(chapter)
        paragraphs.extend(chapter_paragraphs)

    # 句子切分：以句号、感叹号、问号分割
    cur_chapter = None
    for p in paragraphs:
        if sentence_index == 0:
            cur_chapter = p.source
        if p.source != cur_chapter:
            sentence_index = 0
            cur_chapter = p.source

        for s in re.split(r'(?<=[。！？])', p.text):
            s = s.strip()
            if s:
                sentences.append(Sentence(s, p.source, sentence_index))
                sentence_index += 1

    logger.info(f"Total {len(sentences)} sentences, {len(paragraphs)} paragraphs, {len(chapters)} chapters")

    save_json([s.todict() for s in sentences], "sentences.json")
    save_json([p.todict() for p in paragraphs], "paragraphs.json")
    save_json([c.todict() for c in chapters], "chapters.json")
    return sentences, paragraphs, chapters


# ==================== Vectorizer ====================

def _get_device(device: str = None) -> str:
    if device:
        return device
    if os.environ.get("CUDA_VISIBLE_DEVICES", "") == "":
        return "cpu"
    try:
        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


class Vectorizer:
    """Sentence-Transformers 模型向量化器"""

    def __init__(self, model_name: str, batch_size: int = 64,
                 max_seq_length: int = 512, device: str = None):
        self.model_name = model_name
        self.batch_size = batch_size
        self.max_seq_length = max_seq_length
        self.device = _get_device(device)
        self.model = SentenceTransformer(model_name, device=self.device)
        self.model.max_seq_length = max_seq_length
        self.encoding_model = os.path.basename(model_name)

    def _load_data(self, data_cls, data_path):
        with open(data_path, 'r', encoding="utf-8") as f:
            data = json.load(f)
        return [data_cls(**d) for d in data]

    def vectorize(self, data_cls, data_path, result_dir):
        data = self._load_data(data_cls, data_path)
        texts = [d.text for d in data]
        logger.info(f"Vectorizing {len(texts)} {data_cls.__name__}s "
                    f"with {self.encoding_model} on {self.device} "
                    f"(max_seq_length={self.max_seq_length})")

        vectors = self.model.encode(texts, batch_size=self.batch_size,
                                    show_progress_bar=True, normalize_embeddings=True)

        for d, vec in zip(data, vectors):
            d.vector = vec.tolist()
            d.encoding_model = self.encoding_model

        os.makedirs(result_dir, exist_ok=True)
        save_json([d.todict() for d in data], os.path.join(result_dir, f"{data_cls.__name__.lower()}.json"))


class BertVectorizer:
    """原生 BERT 模型向量化器（用于 SikuBERT 等非 sentence-transformers 模型）
    使用 mean pooling 获取句子向量
    """

    def __init__(self, model_name: str, batch_size: int = 64,
                 max_seq_length: int = 512, device: str = None):
        from transformers import AutoTokenizer, AutoModel
        self.model_name = model_name
        self.batch_size = batch_size
        self.max_seq_length = max_seq_length
        self.device = _get_device(device)
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModel.from_pretrained(model_name).to(self.device)
        self.model.eval()
        self.encoding_model = os.path.basename(model_name)

    def _load_data(self, data_cls, data_path):
        with open(data_path, 'r', encoding="utf-8") as f:
            data = json.load(f)
        return [data_cls(**d) for d in data]

    @torch.no_grad()
    def encode(self, texts: List[str]) -> np.ndarray:
        """批量编码，mean pooling + L2 归一化"""
        all_vecs = []
        for i in tqdm(range(0, len(texts), self.batch_size), desc="Encoding"):
            batch_texts = texts[i:i + self.batch_size]
            encoded = self.tokenizer(batch_texts, padding=True, truncation=True,
                                     max_length=self.max_seq_length, return_tensors="pt")
            encoded = {k: v.to(self.device) for k, v in encoded.items()}
            outputs = self.model(**encoded)
            # mean pooling: 忽略 padding token
            attention_mask = encoded["attention_mask"].unsqueeze(-1)  # (B, L, 1)
            hidden = outputs.last_hidden_state  # (B, L, D)
            pooled = (hidden * attention_mask).sum(dim=1) / attention_mask.sum(dim=1)
            # L2 归一化
            pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)
            all_vecs.append(pooled.cpu().numpy())
        return np.vstack(all_vecs)

    def vectorize(self, data_cls, data_path, result_dir):
        data = self._load_data(data_cls, data_path)
        texts = [d.text for d in data]
        logger.info(f"Vectorizing {len(texts)} {data_cls.__name__}s "
                    f"with {self.encoding_model} (BertVectorizer) on {self.device} "
                    f"(max_seq_length={self.max_seq_length})")

        vectors = self.encode(texts)

        for d, vec in zip(data, vectors):
            d.vector = vec.tolist()
            d.encoding_model = self.encoding_model

        os.makedirs(result_dir, exist_ok=True)
        save_json([d.todict() for d in data], os.path.join(result_dir, f"{data_cls.__name__.lower()}.json"))


def is_sentence_transformers_model(model_path: str) -> bool:
    """判断模型是否为 sentence-transformers 兼容格式"""
    return os.path.exists(os.path.join(model_path, "modules.json"))


def vectorize_data(model_name: str, batch_size: int = 64,
                   max_seq_length: int = 512, levels: List[str] = None):
    """对指定级别进行向量化

    Args:
        model_name: 模型路径
        batch_size: 批量大小
        max_seq_length: 最大序列长度（截断）
        levels: 要向量化的级别，默认只向量化句子（段落和篇章通过聚合得到）
    """
    if levels is None:
        levels = ["sentence"]

    if is_sentence_transformers_model(model_name):
        vectorizer = Vectorizer(model_name, batch_size=batch_size,
                               max_seq_length=max_seq_length)
    else:
        vectorizer = BertVectorizer(model_name, batch_size=batch_size,
                                    max_seq_length=max_seq_length)
    result_dir = os.path.basename(model_name.rstrip("/")).replace("-", "_")

    level_map = {"sentence": Sentence, "paragraph": Paragraph, "chapter": Chapter}
    for level in levels:
        data_cls = level_map[level]
        data_path = f"{level}s.json"
        vectorizer.vectorize(data_cls, data_path, result_dir)

    logger.info(f"Done. Results saved to {result_dir}/")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description="Vectorize Zhuangzi text")
    parser.add_argument("--model", type=str, help="Model path or name")
    parser.add_argument("--all", action="store_true", help="Run all models")
    parser.add_argument("--batch-size", type=int, default=64, help="Batch size")
    parser.add_argument("--max-seq-length", type=int, default=512, help="Max sequence length")
    parser.add_argument("--levels", type=str, nargs="+", default=["sentence"],
                        choices=["sentence", "paragraph", "chapter"],
                        help="Levels to vectorize (default: sentence only)")
    args = parser.parse_args()

    MODELS = [
        "/nfs/pretrains/Qwen/Qwen3-Embedding-0.6B",
        "/nfs/pretrains/Qwen/Qwen3-Embedding-8B",
        "/nfs/pretrains/BAAI/bge-m3",
    ]

    if args.all:
        for model in MODELS:
            vectorize_data(model, args.batch_size, args.max_seq_length, args.levels)
    elif args.model:
        vectorize_data(args.model, args.batch_size, args.max_seq_length, args.levels)
    else:
        parser.print_help()
