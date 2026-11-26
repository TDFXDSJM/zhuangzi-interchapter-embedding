# -*- coding: utf-8 -*-
# @File    :   plot.py
# @Time    :   2025/04/17
# @Author  :   Qing
"""
读取分析数据，绘制图片
宽高比约 16:9，适配 A4 双栏通栏
"""

import os
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import dendrogram
from loguru import logger
import zhplot


def setup_font():
    from zhplot import matplotlib_chineseize
    matplotlib_chineseize()
    plt.rcParams["axes.unicode_minus"] = False


def load_data(data_path):
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


def plot_dendrogram(data, output_path):
    """树状图，16:9"""
    Z = np.array(data["linkage"])
    labels = data["labels"]
    model_name = data["model_name"]
    agg_name = data["agg_strategy"]

    fig, ax = plt.subplots(figsize=(7.2, 4.05))
    dendrogram(Z, labels=labels, leaf_rotation=60, leaf_font_size=7, ax=ax)
    ax.set_title(f"层次聚类 - {model_name} ({agg_name})", fontsize=12)
    ax.set_ylabel("距离", fontsize=10)
    plt.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Saved: {output_path}")


def plot_tsne(data, output_path):
    """t-SNE 散点图，16:9"""
    coords = np.array(data["tsne_coords"])
    labels = data["labels"]
    clusters = data["clusters_3"]
    model_name = data["model_name"]
    agg_name = data["agg_strategy"]

    # 用聚类结果着色
    unique_clusters = sorted(set(clusters))
    colors = plt.cm.Set2(np.linspace(0, 1, len(unique_clusters)))

    fig, ax = plt.subplots(figsize=(7.2, 4.05))
    for c, color in zip(unique_clusters, colors):
        mask = [i for i in range(len(clusters)) if clusters[i] == c]
        ax.scatter(coords[mask, 0], coords[mask, 1], s=40, c=[color],
                   alpha=0.7, edgecolors="white", linewidths=0.5, label=f"类{c}")

    for i, label in enumerate(labels):
        ax.annotate(label, (coords[i, 0], coords[i, 1]),
                    fontsize=6, ha="center", va="bottom",
                    xytext=(0, 4), textcoords="offset points")

    ax.set_title(f"t-SNE 降维分布 - {model_name} ({agg_name})", fontsize=12)
    ax.set_xlabel("t-SNE 1", fontsize=10)
    ax.set_ylabel("t-SNE 2", fontsize=10)
    ax.legend(fontsize=8, loc="best")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Saved: {output_path}")


def plot_heatmap(data, output_path):
    """距离热力图，16:9"""
    dist_matrix = np.array(data["distance_matrix"])
    avg_dists = np.array(data["avg_distances"])
    labels = data["labels"]
    model_name = data["model_name"]
    agg_name = data["agg_strategy"]

    fig, ax = plt.subplots(figsize=(7.2, 4.05))

    im = ax.imshow(dist_matrix, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=60, ha="right", fontsize=6)
    ax.set_yticklabels(labels, fontsize=6)
    ax.set_title(f"篇目距离热力图 - {model_name} ({agg_name})", fontsize=12)
    fig.colorbar(im, ax=ax, shrink=0.7, label="余弦距离", pad=0.02)

    plt.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Saved: {output_path}")


def plot_avg_distance(data, output_path):
    """平均距离柱状图，16:9"""
    avg_dists = np.array(data["avg_distances"])
    labels = data["labels"]
    model_name = data["model_name"]
    agg_name = data["agg_strategy"]

    sorted_idx = np.argsort(avg_dists)[::-1]

    fig, ax = plt.subplots(figsize=(7.2, 4.05))
    bars = ax.bar(range(len(labels)), avg_dists[sorted_idx], color="steelblue", alpha=0.7)

    # 高亮前3名
    top_colors = ["#e74c3c", "#e67e22", "#f39c12"]
    for i in range(min(3, len(sorted_idx))):
        bars[i].set_color(top_colors[i])

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels([labels[i] for i in sorted_idx], rotation=60, ha="right", fontsize=6)
    ax.set_ylabel("平均余弦距离", fontsize=10)
    ax.set_title(f"平均距离排名 - {model_name} ({agg_name})", fontsize=12)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    fig.savefig(output_path, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Saved: {output_path}")


def plot_all(data_path, output_dir=None):
    """从分析数据生成所有图片"""
    data = load_data(data_path)
    model_name = data["model_name"]
    agg_name = data["agg_strategy"]

    if output_dir is None:
        output_dir = os.path.dirname(data_path)

    os.makedirs(output_dir, exist_ok=True)

    plot_dendrogram(data, os.path.join(output_dir, f"dendrogram_{model_name}_{agg_name}.pdf"))
    plot_tsne(data, os.path.join(output_dir, f"tsne_{model_name}_{agg_name}.pdf"))
    plot_heatmap(data, os.path.join(output_dir, f"heatmap_{model_name}_{agg_name}.pdf"))
    plot_avg_distance(data, os.path.join(output_dir, f"avg_distance_{model_name}_{agg_name}.pdf"))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="绘制分析图片")
    parser.add_argument("--data", type=str, help="analysis JSON 文件路径")
    parser.add_argument("--data-dir", type=str, help="包含 analysis JSON 的目录（自动扫描）")
    parser.add_argument("--output-dir", type=str, default=None, help="输出目录")
    args = parser.parse_args()

    setup_font()

    if args.data:
        plot_all(args.data, args.output_dir)
    elif args.data_dir:
        for fname in os.listdir(args.data_dir):
            if fname.startswith("analysis_") and fname.endswith(".json"):
                data_path = os.path.join(args.data_dir, fname)
                out = args.output_dir or args.data_dir
                plot_all(data_path, out)
    else:
        parser.print_help()
