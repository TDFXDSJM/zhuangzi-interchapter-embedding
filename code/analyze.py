# -*- coding: utf-8 -*-
# @File    :   analyze.py
# @Time    :   2025/04/16
# @Author  :   Qing
"""
《庄子》篇目分析：层次聚类、t-SNE 降维、距离热力图
支持多种向量聚合策略（句子 -> 段落 -> 篇章）
"""

import os
import json
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Dict, Tuple, Optional
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster
from scipy.spatial.distance import pdist, squareform
from sklearn.manifold import TSNE
from loguru import logger
import zhplot

# ==================== 中文字体配置 ====================

def setup_chinese_font():
    """配置 matplotlib 中文字体"""
    from zhplot import matplotlib_chineseize
    matplotlib_chineseize()
    plt.rcParams["axes.unicode_minus"] = False
    logger.info(f"Using font: {plt.rcParams['font.family']}")


# ==================== 向量聚合策略 ====================

class AggregationStrategy(ABC):
    """向量聚合策略基类：将多个向量聚合为一个"""

    @abstractmethod
    def aggregate(self, vectors: np.ndarray) -> np.ndarray:
        """将 shape (n, d) 的向量矩阵聚合为 shape (d,)"""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        ...


class MeanAggregation(AggregationStrategy):
    """算术平均"""
    def aggregate(self, vectors: np.ndarray) -> np.ndarray:
        return np.mean(vectors, axis=0)

    @property
    def name(self) -> str:
        return "mean"


class MaxAggregation(AggregationStrategy):
    """逐维取最大值"""
    def aggregate(self, vectors: np.ndarray) -> np.ndarray:
        return np.max(vectors, axis=0)

    @property
    def name(self) -> str:
        return "max"


class WeightedMeanAggregation(AggregationStrategy):
    """加权平均（按句子长度加权）"""

    def __init__(self, weights: np.ndarray = None):
        self.weights = weights  # shape (n,), 聚合时按需设置

    def aggregate(self, vectors: np.ndarray) -> np.ndarray:
        w = self.weights / self.weights.sum()
        return np.average(vectors, axis=0, weights=w)

    @property
    def name(self) -> str:
        return "weighted_mean"


class SIFAggregation(AggregationStrategy):
    """Smooth Inverse Frequency 加权平均
    参考: Arora et al., "A Simple but Tough-to-Beat Baseline for Sentence Embeddings"
    """

    def __init__(self, a: float = 1e-3):
        self.a = a

    def aggregate(self, vectors: np.ndarray) -> np.ndarray:
        n = vectors.shape[0]
        # 简化版：用均匀权重作为 SIF 权重（完整版需要预训练词频）
        weights = np.ones(n) / n
        vec = np.average(vectors, axis=0, weights=weights)
        # 移除第一主成分
        if n > 1:
            vecs_centered = vectors - vec
            u, s, vt = np.linalg.svd(vecs_centered, full_matrices=False)
            pc = vt[0]  # 第一主成分
            vec = vec - np.dot(vec, pc) * pc
        return vec

    @property
    def name(self) -> str:
        return "sif"


# ==================== 注册表 ====================

AGGREGATION_REGISTRY: Dict[str, type] = {
    "mean": MeanAggregation,
    "max": MaxAggregation,
    "weighted_mean": WeightedMeanAggregation,
    "sif": SIFAggregation,
}


def get_aggregation(name: str, **kwargs) -> AggregationStrategy:
    """根据名称获取聚合策略"""
    if name not in AGGREGATION_REGISTRY:
        raise ValueError(f"Unknown aggregation strategy: {name}. "
                         f"Available: {list(AGGREGATION_REGISTRY.keys())}")
    return AGGREGATION_REGISTRY[name](**kwargs)


# ==================== 数据加载与聚合 ====================

def load_vectors(model_dir: str, level: str) -> Tuple[List[dict], np.ndarray, List[str]]:
    """加载向量化数据

    Args:
        model_dir: 模型结果目录
        level: "sentence" / "paragraph" / "chapter"

    Returns:
        data: 原始数据列表
        vectors: shape (n, d) 向量矩阵
        labels: 对应标签（篇章名）
    """
    filepath = os.path.join(model_dir, f"{level}.json")
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    vectors = np.array([d["vector"] for d in data])
    if level == "chapter":
        labels = [d["title"] for d in data]
    else:
        labels = [d["source"] for d in data]

    return data, vectors, labels


def aggregate_to_chapter(sentences_data: List[dict], sentences_vectors: np.ndarray,
                         strategy: AggregationStrategy) -> Tuple[np.ndarray, List[str]]:
    """将句子向量聚合为篇章向量

    Args:
        sentences_data: 句子数据列表
        sentences_vectors: 句子向量矩阵 (n_sents, d)
        strategy: 聚合策略

    Returns:
        chapter_vectors: (n_chapters, d)
        chapter_names: 篇名列表
    """
    chapter_indices = defaultdict(list)
    for i, s in enumerate(sentences_data):
        chapter_indices[s["source"]].append(i)

    chapter_vectors = []
    chapter_names = []
    for name in sorted(chapter_indices.keys()):
        idxs = chapter_indices[name]
        vecs = sentences_vectors[idxs]
        agg_vec = _aggregate(vecs, sentences_data, idxs, strategy)
        chapter_vectors.append(agg_vec)
        chapter_names.append(name)

    return np.array(chapter_vectors), chapter_names


def aggregate_to_paragraph(sentences_data: List[dict], sentences_vectors: np.ndarray,
                           strategy: AggregationStrategy) -> Tuple[np.ndarray, List[str]]:
    """将句子向量聚合为段落向量

    Returns:
        paragraph_vectors: (n_paragraphs, d)
        paragraph_labels: 所属篇章名列表
    """
    # 用 (source, index) 作为段落的唯一标识
    paragraph_indices = defaultdict(list)
    for i, s in enumerate(sentences_data):
        key = (s["source"], s["index"])
        paragraph_indices[key].append(i)

    paragraph_vectors = []
    paragraph_labels = []
    for (source, _), idxs in sorted(paragraph_indices.items()):
        vecs = sentences_vectors[idxs]
        agg_vec = _aggregate(vecs, sentences_data, idxs, strategy)
        paragraph_vectors.append(agg_vec)
        paragraph_labels.append(source)

    return np.array(paragraph_vectors), paragraph_labels


def _aggregate(vectors: np.ndarray, sentences_data: List[dict],
               idxs: List[int], strategy: AggregationStrategy) -> np.ndarray:
    """聚合向量，自动为需要权重的策略构造长度权重"""
    if isinstance(strategy, WeightedMeanAggregation):
        weights = np.array([len(sentences_data[i]["text"]) for i in idxs], dtype=float)
        agg = WeightedMeanAggregation(weights)
        return agg.aggregate(vectors)
    return strategy.aggregate(vectors)


# ==================== 分析与可视化 ====================

def hierarchical_clustering(vectors: np.ndarray, labels: List[str],
                            model_name: str, agg_name: str,
                            output_dir: str,
                            method: str = "ward",
                            metric: str = "euclidean"):
    """层次聚类并绘制树状图

    Args:
        vectors: (n, d) 向量矩阵
        labels: 标签列表
        model_name: 模型名称（用于标题）
        agg_name: 聚合策略名称
        output_dir: 输出目录
        method: linkage 方法 (ward, complete, average, single)
        metric: 距离度量
    """
    if method == "ward":
        # ward 只支持 euclidean
        Z = linkage(vectors, method=method, metric="euclidean")
    else:
        Z = linkage(vectors, method=method, metric=metric)

    # 短标签（去掉书名号）
    short_labels = [l.replace("《", "").replace("》", "") for l in labels]

    fig, ax = plt.subplots(figsize=(7.2, 8.5))
    dendrogram(Z, labels=short_labels, leaf_rotation=60, leaf_font_size=9, ax=ax)
    ax.set_title(f"层次聚类 - {model_name} ({agg_name})", fontsize=14)
    ax.set_ylabel("距离", fontsize=12)
    plt.tight_layout()

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, f"dendrogram_{model_name}_{agg_name}_{method}.pdf")
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Dendrogram saved: {out_path}")

    # 输出聚类结果（3类）
    if method == "ward":
        clusters = fcluster(Z, t=3, criterion="maxclust")
    else:
        dists = Z[:, 2]
        # 找到形成3类的切割点
        from scipy.cluster.hierarchy import cut_tree
        clusters = cut_tree(Z, n_clusters=3).flatten()

    logger.info(f"\n=== 聚类结果 ({model_name}, {agg_name}, {method}, 3类) ===")
    for c in sorted(set(clusters)):
        items = [short_labels[i] for i in range(len(clusters)) if clusters[i] == c]
        logger.info(f"  类{c}: {', '.join(items)}")

    return Z, clusters


def tsne_visualization(vectors: np.ndarray, labels: List[str],
                       model_name: str, agg_name: str,
                       output_dir: str,
                       perplexity: float = 5,
                       random_state: int = 42):
    """t-SNE 降维可视化

    Args:
        vectors: (n, d) 向量矩阵
        labels: 标签列表
        model_name: 模型名称
        agg_name: 聚合策略名称
        output_dir: 输出目录
        perplexity: t-SNE perplexity
        random_state: 随机种子
    """
    short_labels = [l.replace("《", "").replace("》", "") for l in labels]

    tsne = TSNE(n_components=2, perplexity=perplexity, random_state=random_state,
                init="pca", learning_rate="auto")
    coords = tsne.fit_transform(vectors)

    fig, ax = plt.subplots(figsize=(6.8, 6))
    ax.scatter(coords[:, 0], coords[:, 1], s=50, c="steelblue", alpha=0.7, edgecolors="white", linewidths=0.5)

    for i, label in enumerate(short_labels):
        ax.annotate(label, (coords[i, 0], coords[i, 1]),
                    fontsize=8, ha="center", va="bottom",
                    xytext=(0, 5), textcoords="offset points")

    ax.set_title(f"t-SNE 降维分布 - {model_name} ({agg_name})", fontsize=14)
    ax.set_xlabel("t-SNE 1", fontsize=12)
    ax.set_ylabel("t-SNE 2", fontsize=12)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, f"tsne_{model_name}_{agg_name}.pdf")
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"t-SNE plot saved: {out_path}")
    return coords


def distance_heatmap(vectors: np.ndarray, labels: List[str],
                     model_name: str, agg_name: str,
                     output_dir: str):
    """距离热力图 + 平均距离排名

    Args:
        vectors: (n, d) 向量矩阵
        labels: 标签列表
        model_name: 模型名称
        agg_name: 聚合策略名称
        output_dir: 输出目录
    """
    short_labels = [l.replace("《", "").replace("》", "") for l in labels]

    # 归一化后计算余弦距离
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    normalized = vectors / norms

    # 余弦距离 = 1 - 余弦相似度
    dist_matrix = 1 - normalized @ normalized.T
    np.fill_diagonal(dist_matrix, 0)

    # 平均距离排名
    avg_dists = dist_matrix.sum(axis=1) / (len(labels) - 1)
    rank_idx = np.argsort(avg_dists)[::-1]
    logger.info(f"\n=== 平均距离排名 ({model_name}, {agg_name}) ===")
    for i, idx in enumerate(rank_idx):
        logger.info(f"  {i+1}. {short_labels[idx]}: {avg_dists[idx]:.4f}")

    # 热力图（上下布局，适配双栏通栏）
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.2, 10),
                                   gridspec_kw={"height_ratios": [3, 1.2]})

    im = ax1.imshow(dist_matrix, cmap="YlOrRd", aspect="auto")
    ax1.set_xticks(range(len(short_labels)))
    ax1.set_yticks(range(len(short_labels)))
    ax1.set_xticklabels(short_labels, rotation=60, ha="right", fontsize=8)
    ax1.set_yticklabels(short_labels, fontsize=8)
    ax1.set_title(f"篇目距离热力图 - {model_name} ({agg_name})", fontsize=14)
    fig.colorbar(im, ax=ax1, shrink=0.6, label="余弦距离")

    # 平均距离柱状图（按排名排序）
    sorted_idx = np.argsort(avg_dists)
    ax2.barh(range(len(short_labels)), avg_dists[sorted_idx], color="steelblue", alpha=0.7)
    ax2.set_yticks(range(len(short_labels)))
    ax2.set_yticklabels([short_labels[i] for i in sorted_idx], fontsize=7)
    ax2.set_xlabel("平均距离", fontsize=12)
    ax2.set_title("平均距离排名", fontsize=12)

    plt.tight_layout()
    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, f"heatmap_{model_name}_{agg_name}.pdf")
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Heatmap saved: {out_path}")

    return dist_matrix, avg_dists


# ==================== 主流程 ====================

def run_analysis(model_dir: str, agg_strategy: str = "mean",
                 levels: List[str] = None, output_dir: str = None):
    """对指定模型结果运行完整分析流程

    Args:
        model_dir: 模型结果目录（如 "BAAI_bge_large_zh_v1.5"）
        agg_strategy: 聚合策略名称
        levels: 分析级别列表，默认 ["chapter"]
        output_dir: 图片输出目录
    """
    if levels is None:
        levels = ["chapter"]
    if output_dir is None:
        output_dir = os.path.join("figures", model_dir)

    model_name = model_dir
    strategy = get_aggregation(agg_strategy)

    logger.info(f"=== 开始分析: {model_name}, 聚合策略: {agg_strategy} ===")

    for level in levels:
        logger.info(f"\n--- Level: {level} ---")

        if level == "chapter":
            # 尝试直接加载篇章向量
            chapter_file = os.path.join(model_dir, "chapter.json")
            if os.path.exists(chapter_file):
                data, vectors, labels = load_vectors(model_dir, "chapter")
                labels = [d.get("title", d.get("source", "")) for d in data]
            else:
                # 从句子向量聚合
                s_data, s_vectors, _ = load_vectors(model_dir, "sentence")
                vectors, labels = aggregate_to_chapter(s_data, s_vectors, strategy)

        elif level == "paragraph":
            para_file = os.path.join(model_dir, "paragraph.json")
            if os.path.exists(para_file):
                data, vectors, labels = load_vectors(model_dir, "paragraph")
            else:
                s_data, s_vectors, _ = load_vectors(model_dir, "sentence")
                vectors, labels = aggregate_to_paragraph(s_data, s_vectors, strategy)

        elif level == "sentence":
            data, vectors, labels = load_vectors(model_dir, "sentence")

        else:
            raise ValueError(f"Unknown level: {level}")

        logger.info(f"Loaded {len(labels)} items, dim={vectors.shape[1]}")

        os.makedirs(output_dir, exist_ok=True)

        # 层次聚类
        Z, clusters = hierarchical_clustering(vectors, labels, model_name, agg_strategy, output_dir)

        # t-SNE
        n = len(labels)
        perplexity = min(5, max(n // 4, 2))
        coords = tsne_visualization(vectors, labels, model_name, agg_strategy, output_dir,
                                    perplexity=perplexity)

        # 距离热力图
        dist_matrix, avg_dists = distance_heatmap(vectors, labels, model_name, agg_strategy, output_dir)

        # 保存分析数据
        short_labels = [l.replace("《", "").replace("》", "") for l in labels]
        analysis_data = {
            "model_name": model_name,
            "agg_strategy": agg_strategy,
            "level": level,
            "labels": short_labels,
            "vectors": vectors.tolist(),
            "linkage": Z.tolist(),
            "clusters_3": clusters.tolist(),
            "tsne_coords": coords.tolist(),
            "distance_matrix": dist_matrix.tolist(),
            "avg_distances": avg_dists.tolist(),
        }
        data_path = os.path.join(output_dir, f"analysis_{level}_{agg_strategy}.json")
        with open(data_path, "w", encoding="utf-8") as f:
            json.dump(analysis_data, f, ensure_ascii=False)
        logger.info(f"Analysis data saved: {data_path}")

    logger.info(f"\n=== 分析完成，结果保存在: {output_dir}/ ===")


def run_all_models(model_dirs: List[str], agg_strategy: str = "mean",
                   output_base: str = "figures"):
    """对多个模型运行分析"""
    for model_dir in model_dirs:
        try:
            run_analysis(model_dir, agg_strategy=agg_strategy,
                        output_dir=os.path.join(output_base, model_dir))
        except Exception as e:
            logger.error(f"Failed for {model_dir}: {e}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="《庄子》篇目聚类与降维分析")
    parser.add_argument("--model-dir", type=str, help="模型结果目录")
    parser.add_argument("--all", action="store_true", help="分析所有已有模型结果")
    parser.add_argument("--agg", type=str, default="mean",
                        choices=list(AGGREGATION_REGISTRY.keys()),
                        help="向量聚合策略 (default: mean)")
    parser.add_argument("--levels", type=str, nargs="+", default=["chapter"],
                        choices=["sentence", "paragraph", "chapter"],
                        help="分析级别")
    parser.add_argument("--output-dir", type=str, default=None,
                        help="图片输出根目录 (default: figures/<model_dir>)")
    args = parser.parse_args()

    setup_chinese_font()

    if args.all:
        # 自动检测所有含 chapter.json 的目录
        model_dirs = []
        for d in os.listdir("."):
            if os.path.isdir(d) and os.path.exists(os.path.join(d, "chapter.json")):
                model_dirs.append(d)
        if not model_dirs:
            logger.warning("No model results found. Run vectorize.py first.")
        else:
            logger.info(f"Found model dirs: {model_dirs}")
            base = args.output_dir or "figures"
            run_all_models(model_dirs, agg_strategy=args.agg, output_base=base)
    elif args.model_dir:
        run_analysis(args.model_dir, agg_strategy=args.agg, levels=args.levels,
                     output_dir=args.output_dir)
    else:
        parser.print_help()
