#!/usr/bin/env python3
"""
《〈庄子〉篇际关系再考》数据附表与稳健性检验 / Supplementary tables and robustness checks

用法 / usage:
    python robustness.py --emb-dir <含各模型子目录的目录> --out <输出目录> [--boot 1000] [--seed 20261130]

<emb-dir> 下每个模型一个子目录，内含 vectorize.py 输出的 sentence.json
(字段 text / source / index / vector)：sikubert, bge_m3, Qwen3_Embedding_0.6B, Qwen3_Embedding_8B。

正文方案 / baseline (与论文一致):
    句向量 L2 归一化 → 以句子字符数（含标点）为权重加权平均得篇章向量（不再归一化）
    → 篇际余弦距离；平均距离 = 与其余 32 篇余弦距离之均值；IQR 上界 = Q3 + 1.5·IQR（线性插值）
    → 层次聚类：SciPy Ward 法（欧氏距离，未归一化篇章向量），分支阈值 = 最大合并距离的 70%。
依赖 / requires: numpy, scipy, pandas
"""
import argparse
import itertools
import json
import os

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.cluster.hierarchy import cophenet, fcluster, linkage, to_tree
from scipy.spatial.distance import pdist
from scipy.stats import pearsonr, spearmanr

MODELS = {'SikuBERT': 'sikubert', 'BGE-M3': 'bge_m3', 'Qwen3-0.6B': 'Qwen3_Embedding_0.6B', 'Qwen3-8B': 'Qwen3_Embedding_8B'}
CHAPTERS = ['逍遥游', '齐物论', '养生主', '人间世', '德充符', '大宗师', '应帝王',
            '骈拇', '马蹄', '胠箧', '在宥', '天地', '天道', '天运', '刻意', '缮性', '秋水', '至乐', '达生', '山木',
            '田子方', '知北游', '庚桑楚', '徐无鬼', '则阳', '外物', '寓言', '让王', '盗跖', '说剑', '渔父', '列御寇', '天下']
N = len(CHAPTERS)
IDX = {c: i for i, c in enumerate(CHAPTERS)}
PART = ['内篇'] * 7 + ['外篇'] * 15 + ['杂篇'] * 11
INNER = CHAPTERS[:7]
SHUZHUANG = ['秋水', '至乐', '达生', '山木', '田子方', '知北游', '庚桑楚', '徐无鬼', '则阳', '外物', '寓言', '列御寇']  # 刘笑敢“述庄派”
PERIPHERY = ['骈拇', '马蹄', '胠箧', '刻意', '缮性', '说剑']
GROUPS = {'骈拇·马蹄·胠箧': ['骈拇', '马蹄', '胠箧'], '让王·盗跖·渔父': ['让王', '盗跖', '渔父'], '刻意·缮性': ['刻意', '缮性']}
KEY_PAIRS = [('徐无鬼', '则阳'), ('达生', '山木'), ('德充符', '田子方'), ('齐物论', '知北游'), ('逍遥游', '秋水'),
             ('人间世', '庚桑楚'), ('刻意', '缮性'), ('让王', '盗跖'), ('天地', '天运'), ('天道', '天下'), ('骈拇', '胠箧')]
SCHEMES = [('ward_raw', '正文方案：未归一化篇章向量＋欧氏距离＋Ward法'), ('ward_l2', 'L2归一化篇章向量＋Ward法'),
           ('average_cos', '余弦距离＋平均链接'), ('complete_cos', '余弦距离＋完全链接')]
THRESHOLDS = [0.60, 0.65, 0.70, 0.75, 0.80]


# ----------------------------------------------------------------- basics
def load(emb_dir):
    meta, E = None, {}
    for m, sub in MODELS.items():
        data = json.load(open(os.path.join(emb_dir, sub, 'sentence.json'), encoding='utf-8'))
        cur = [(d['source'].strip('《》'), d['text']) for d in data]
        if meta is None:
            meta = cur
        assert cur == meta, f'{m}: sentences differ from the first model'
        X = np.array([d['vector'] for d in data], dtype=np.float64)
        E[m] = X / np.linalg.norm(X, axis=1, keepdims=True)
        del data
    chap = np.array([IDX[s] for s, _ in meta])
    text = [t for _, t in meta]
    w = np.array([len(t) for t in text], dtype=float)
    return text, chap, w, E


def agg(chap, w, keep=None, counts=None):
    """sparse 33 × n_sentences aggregation matrix (character weights × optional keep mask / bootstrap counts)"""
    ww = w.copy()
    if counts is not None:
        ww = ww * counts
    if keep is not None:
        ww = ww * keep
    C = sparse.csr_matrix((ww, (chap, np.arange(len(w)))), shape=(N, len(w)))
    return C, np.asarray(C.sum(1)).ravel()


def chapvec(E, C, s):
    return np.asarray(C @ E) / s[:, None]


def cosdist(V):
    U = V / np.linalg.norm(V, axis=1, keepdims=True)
    D = 1 - U @ U.T
    np.fill_diagonal(D, 0)
    return D


def meandist(D):
    return D.sum(1) / (D.shape[0] - 1)


def iqr(x):
    q1, q3 = np.percentile(x, [25, 75])
    return q1, q3, q3 - q1, q3 + 1.5 * (q3 - q1)


def link(V, scheme):
    if scheme == 'ward_raw':
        return linkage(V, method='ward', metric='euclidean')
    if scheme == 'ward_l2':
        return linkage(V / np.linalg.norm(V, axis=1, keepdims=True), method='ward', metric='euclidean')
    if scheme == 'average_cos':
        return linkage(pdist(V, 'cosine'), method='average')
    if scheme == 'complete_cos':
        return linkage(pdist(V, 'cosine'), method='complete')
    raise ValueError(scheme)


def cut(Z, frac=0.7):
    return fcluster(Z, frac * Z[:, 2].max(), criterion='distance')


def ari(a, b):
    a, b = np.asarray(a), np.asarray(b)
    _, ai = np.unique(a, return_inverse=True)
    _, bi = np.unique(b, return_inverse=True)
    M = np.zeros((ai.max() + 1, bi.max() + 1))
    np.add.at(M, (ai, bi), 1)
    c2 = lambda x: x * (x - 1) / 2
    s, sa, sb, n = c2(M).sum(), c2(M.sum(1)).sum(), c2(M.sum(0)).sum(), c2(len(a))
    exp = sa * sb / n
    mx = (sa + sb) / 2
    return 1.0 if mx == exp else (s - exp) / (mx - exp)


def direct_merges(Z, names=CHAPTERS):
    n = len(names)
    return {frozenset((names[int(a)], names[int(b)])) for a, b, *_ in Z if a < n and b < n}


def clades(Z, names=CHAPTERS):
    _, nodes = to_tree(Z, rd=True)
    return [{names[i] for i in nd.pre_order()} for nd in nodes if not nd.is_leaf()]


def min_clade(cl, members):
    best = None
    for s in cl:
        if set(members) <= s and (best is None or len(s) < len(best)):
            best = s
    return best


def join_height(Z, name, names=CHAPTERS):
    """merge distance at which `name` first joins any other chapter, as a share of the maximum merge distance"""
    i = names.index(name)
    for a, b, h, _ in Z:
        if int(a) == i or int(b) == i:
            return h / Z[:, 2].max()


def structure(Z, names=CHAPTERS):
    """threshold-free checks on a dendrogram"""
    cl = clades(Z, names)
    out = {}
    inner = [c for c in INNER if c in names]
    ic = min_clade(cl, inner)
    out['含内七篇的最小分支：篇数'] = len(ic)
    out['其中述庄篇数'] = sum(c in ic for c in SHUZHUANG if c in names)
    out['其中外围六篇数'] = sum(c in ic for c in PERIPHERY if c in names)
    for g, mem in GROUPS.items():
        mem = [m for m in mem if m in names]
        out[f'{g}自成一支'] = int(len(min_clade(cl, mem)) == len(mem))
    if '说剑' in names:
        out['说剑并入他篇时的合并距离（占最大值%）'] = round(join_height(Z, '说剑', names) * 100, 1)
    return out


def partition_checks(P, names=CHAPTERS):
    lab = dict(zip(names, P))
    out = {}
    if '说剑' in lab:
        out['说剑独立成类'] = int(sum(v == lab['说剑'] for v in P) == 1)
    for g, mem in GROUPS.items():
        out[f'{g}同支'] = int(len({lab[m] for m in mem if m in lab}) == 1)
    inner_cl = {lab[c] for c in INNER if c in lab}
    sz_cl = {lab[c] for c in SHUZHUANG if c in lab}
    out['内篇与述庄诸篇交错同支'] = int(sz_cl <= inner_cl and all(any(lab.get(s) == c for s in SHUZHUANG) for c in inner_cl))
    return out


def groups_text(P, names=CHAPTERS):
    g = {}
    for nm, lb in zip(names, P):
        g.setdefault(lb, []).append(nm)
    return ' | '.join('、'.join(x) for x in sorted(g.values(), key=lambda x: (-len(x), CHAPTERS.index(x[0]))))


def han(t):
    """number of Han characters (CJK unified ideographs incl. extensions)"""
    return sum(1 for ch in t if '\u3400' <= ch <= '\u9fff' or ord(ch) > 0xFFFF)


def nn_rank(D, a, b):
    """position of b among a's neighbours by cosine distance (1 = nearest)"""
    return int((D[IDX[a]] < D[IDX[a], IDX[b]]).sum())


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--emb-dir', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--boot', type=int, default=1000)
    ap.add_argument('--seed', type=int, default=20261130)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rng = np.random.default_rng(a.seed)
    save = lambda df, name: df.to_csv(os.path.join(a.out, name), index=False, encoding='utf-8-sig')

    text, chap, w, E = load(a.emb_dir)
    n_sent = np.bincount(chap, minlength=N)
    n_char = np.bincount(chap, weights=w, minlength=N).astype(int)
    C0, s0 = agg(chap, w)
    V0, D0, MD0, Z0, P0 = {}, {}, {}, {}, {}
    for m in MODELS:
        V0[m] = chapvec(E[m], C0, s0)
        D0[m] = cosdist(V0[m])
        MD0[m] = meandist(D0[m])
        Z0[m] = link(V0[m], 'ward_raw')
        P0[m] = cut(Z0[m])
    rank = {m: (-MD0[m]).argsort().argsort() + 1 for m in MODELS}

    # S01 complete mean-distance table
    t = pd.DataFrame({'篇次': range(1, N + 1), '篇名': CHAPTERS, '部类': PART, '句数': n_sent, '字数（含标点）': n_char})
    for m in MODELS:
        t[f'{m} 平均距离'] = np.round(MD0[m], 6)
        t[f'{m} 排序'] = rank[m]
    save(t, 'S01_各篇平均余弦距离.csv')

    # S02 IQR
    rows = []
    for m in MODELS:
        q1, q3, r, ub = iqr(MD0[m])
        for i in np.argsort(-MD0[m]):
            if MD0[m][i] > ub:
                rows.append({'模型': m, 'Q1': round(q1, 4), 'Q3': round(q3, 4), 'IQR': round(r, 4), 'IQR上界': round(ub, 4),
                             '篇名': CHAPTERS[i], '平均距离': round(MD0[m][i], 4),
                             '超出上界幅度（%）': round((MD0[m][i] - ub) / ub * 100, 1)})
    save(pd.DataFrame(rows), 'S02_IQR检验.csv')

    # S03 Spearman
    rows = []
    pairs = list(itertools.combinations(MODELS, 2))
    for x, y in pairs:
        r, p = spearmanr(MD0[x], MD0[y])
        rows.append({'模型组合': f'{x} / {y}', 'Spearman ρ': round(r, 3), 'p': f'{p:.1e}', 'p（Bonferroni，6组）': f'{min(1, p * len(pairs)):.1e}'})
    save(pd.DataFrame(rows), 'S03_跨模型Spearman相关.csv')

    # S04/S05 distance matrices, merge sequences
    for m in MODELS:
        pd.DataFrame(np.round(D0[m], 6), index=CHAPTERS, columns=CHAPTERS).rename_axis('篇名').reset_index() \
            .to_csv(os.path.join(a.out, f'S04_距离矩阵_{m}.csv'), index=False, encoding='utf-8-sig')
        Z = Z0[m]
        nm = CHAPTERS + [f'#{i}' for i in range(N, 2 * N - 1)]
        save(pd.DataFrame({'步骤': range(1, N), '合并项甲': [nm[int(x)] for x in Z[:, 0]], '合并项乙': [nm[int(x)] for x in Z[:, 1]],
                           '合并距离': np.round(Z[:, 2], 6), '新分支篇数': Z[:, 3].astype(int),
                           '新分支编号': [f'#{N + i}' for i in range(N - 1)]}), f'S05_聚类合并过程_{m}.csv')

    # S06 thresholds
    rows = []
    for m in MODELS:
        h = np.sort(Z0[m][:, 2]); mx = h.max()
        lo, hi = h[h < 0.7 * mx].max() / mx * 100, h[h >= 0.7 * mx].min() / mx * 100
        for f in THRESHOLDS:
            P = cut(Z0[m], f)
            rows.append({'模型': m, '阈值（最大合并距离之%）': int(round(f * 100)), '分支数': len(set(P)),
                         'ARI（对70%划分）': round(ari(P, P0[m]), 3), **partition_checks(P),
                         '70%划分不变的阈值区间（%）': f'{lo:.1f}–{hi:.1f}', '篇群划分': groups_text(P)})
    save(pd.DataFrame(rows), 'S06_阈值敏感性.csv')

    # S07 linkage / metric / normalisation
    rows = []
    for m in MODELS:
        k0 = len(set(P0[m]))
        for key, label in SCHEMES:
            Z = link(V0[m], key)
            dm = direct_merges(Z)
            rows.append({'模型': m, '方案': label, '与正文方案的共表型距离相关': round(pearsonr(cophenet(Z), cophenet(Z0[m]))[0], 3),
                         '同分支数时的ARI': round(ari(fcluster(Z, k0, criterion='maxclust'), P0[m]), 3), **structure(Z),
                         '直接相并的关键篇对': '、'.join(f'{x}—{y}' for x, y in KEY_PAIRS if frozenset((x, y)) in dm),
                         '70%阈值下的篇群划分': groups_text(cut(Z))})
    save(pd.DataFrame(rows), 'S07_链接方式与距离度量.csv')

    # S08 sentence bootstrap
    gidx = [np.where(chap == j)[0] for j in range(N)]
    res, comats = {}, {}
    for m in MODELS:
        acc = {}
        def add(k, v):
            acc[k] = acc.get(k, 0) + v
        aris = []
        co = np.zeros((N, N))
        for _ in range(a.boot):
            cnt = np.zeros(len(w))
            for idx in gidx:
                cnt[idx] = rng.multinomial(len(idx), np.full(len(idx), 1 / len(idx)))
            C, s = agg(chap, w, counts=cnt)
            V = chapvec(E[m], C, s)
            Z = link(V, 'ward_raw'); P = cut(Z)
            MD = meandist(cosdist(V)); ub = iqr(MD)[3]
            aris.append(ari(P, P0[m]))
            co += P[:, None] == P[None, :]
            for k, v in partition_checks(P).items():
                add(k + '（70%阈值）', v)
            st = structure(Z)
            add('含内七篇的最小分支包含全部述庄十二篇', int(st['其中述庄篇数'] == 12))
            add('含内七篇的最小分支不含外围六篇', int(st['其中外围六篇数'] == 0))
            for g in GROUPS:
                add(f'{g}自成一支', st[f'{g}自成一支'])
            add('说剑平均距离居首', int(np.argmax(MD) == IDX['说剑']))
            for c in ['说剑', '刻意', '胠箧', '缮性', '马蹄', '骈拇']:
                add(f'{c}超过IQR上界', int(MD[IDX[c]] > ub))
            dm = direct_merges(Z)
            for x, y in KEY_PAIRS:
                add(f'{x}—{y}直接相并', int(frozenset((x, y)) in dm))
        r = {'重采样次数': a.boot, 'ARI中位数（对原划分）': round(float(np.median(aris)), 3),
             'ARI 2.5%–97.5%': f'{np.percentile(aris, 2.5):.3f}–{np.percentile(aris, 97.5):.3f}'}
        r.update({k: round(v / a.boot, 3) for k, v in acc.items()})
        res[m] = r
        pd.DataFrame(np.round(co / a.boot, 3), index=CHAPTERS, columns=CHAPTERS).rename_axis('篇名').reset_index() \
            .to_csv(os.path.join(a.out, f'S09_重采样同支频率_{m}.csv'), index=False, encoding='utf-8-sig')
    save(pd.DataFrame(res).rename_axis('指标').reset_index(), 'S08_句子重采样稳定性.csv')

    # S10 leave one chapter out
    rows = []
    for m in MODELS:
        for j, c in enumerate(CHAPTERS):
            keep = [i for i in range(N) if i != j]
            names = [CHAPTERS[i] for i in keep]
            Z = link(V0[m][keep], 'ward_raw'); P = cut(Z)
            st = structure(Z, names)
            rows.append({'模型': m, '剔除篇': c, 'ARI（对原划分）': round(ari(P, P0[m][keep]), 3), **partition_checks(P, names),
                         '含内七篇的最小分支：述庄篇数': st['其中述庄篇数'], '含内七篇的最小分支：外围篇数': st['其中外围六篇数']})
    save(pd.DataFrame(rows), 'S10_留一法.csv')

    # S11/S12 length
    k = int(n_sent.min())
    rows, rrows = [], []
    for m in MODELS:
        r1, p1 = spearmanr(n_sent, MD0[m])
        ranks = np.zeros((a.boot, N)); mds = np.zeros((a.boot, N)); over = np.zeros(N); top = iso = 0
        for b in range(a.boot):
            keep = np.zeros(len(w))
            for idx in gidx:
                keep[rng.choice(idx, size=k, replace=False)] = 1
            C, s = agg(chap, w, keep=keep)
            V = chapvec(E[m], C, s)
            MD = meandist(cosdist(V)); ub = iqr(MD)[3]
            mds[b] = MD; ranks[b] = (-MD).argsort().argsort() + 1; over += MD > ub
            top += int(np.argmax(MD) == IDX['说剑'])
            P = cut(link(V, 'ward_raw')); iso += int((P == P[IDX['说剑']]).sum() == 1)
        r2, p2 = spearmanr(n_sent, mds.mean(0))
        rows.append({'模型': m, '句数与平均距离 ρ（全文）': round(r1, 3), 'p（全文）': f'{p1:.1e}',
                     f'句数与平均距离 ρ（每篇等量抽取{k}句）': round(r2, 3), 'p（等量抽取）': f'{p2:.1e}',
                     '等量抽取：说剑平均距离居首': round(top / a.boot, 3), '等量抽取：说剑独立成类': round(iso / a.boot, 3),
                     **{f'等量抽取：{c}超过IQR上界': round(over[IDX[c]] / a.boot, 3) for c in ['说剑', '刻意', '胠箧', '缮性', '马蹄', '骈拇']}})
        mr = ranks.mean(0)
        for i in np.argsort(mr):
            rrows.append({'模型': m, '篇名': CHAPTERS[i], '句数': int(n_sent[i]), '全文平均距离排序': int(rank[m][i]),
                          f'等量抽取{k}句的平均排序': round(float(mr[i]), 1), '居前三比例': round(float((ranks[:, i] <= 3).mean()), 3)})
    save(pd.DataFrame(rows), 'S11_篇幅控制.csv')
    save(pd.DataFrame(rrows), 'S12_等量抽取后的平均距离排序.csv')

    # S13 topic-word / genre controls (sentences removed, vectors not recomputed)
    conds = [('全文', None),
             ('剔除含“道”“知”“言”之句', lambda x: not any(ch in x for ch in '道知言')),
             ('剔除含“曰”之句', lambda x: '曰' not in x),
             ('剔除涉及孔子师徒之句', lambda x: not any(y in x for y in ('孔子', '仲尼', '颜回', '颜渊', '子贡', '子路')))]
    rows = []
    for cname, fn in conds:
        keep = np.ones(len(w)) if fn is None else np.array([float(fn(x)) for x in text])
        C, s = agg(chap, w, keep=keep)
        for m in MODELS:
            V = chapvec(E[m], C, s); D = cosdist(V); Z = link(V, 'ward_raw'); dm = direct_merges(Z)
            row = {'条件': cname, '剔除句数占比': round(1 - keep.mean(), 3), '模型': m,
                   '说剑平均距离排序': int((-meandist(D)).argsort().argsort()[IDX['说剑']] + 1)}
            for x, y in [('齐物论', '知北游'), ('达生', '山木')]:
                row[f'{x}—{y}直接相并'] = int(frozenset((x, y)) in dm)
                row[f'{y}在{x}近邻中的名次'] = nn_rank(D, x, y)
                row[f'{x}在{y}近邻中的名次'] = nn_rank(D, y, x)
            rows.append(row)
    save(pd.DataFrame(rows), 'S13_主题词与文体控制.csv')

    # S14 text statistics / truncation bound
    L = np.array([len(x) for x in text]); Bt = np.array([len(x.encode('utf-8')) for x in text])
    frag = np.array([han(x) == 0 for x in text])  # segments made only of closing quotation marks
    save(pd.DataFrame([{'句段数': len(text), '其中仅含引号的碎片数': int(frag.sum()),
                        '碎片所占字数比例': round(float(L[frag].sum() / L.sum()), 4),
                        '正文字数（不计标点）': int(sum(han(x) for x in text)), '字数（含标点）': int(L.sum()),
                        '每篇句段数（最少–最多）': f'{n_sent.min()}–{n_sent.max()}',
                        '最长一句字数（含标点）': int(L.max()), '最长一句UTF-8字节数': int(Bt.max()),
                        '可能超过512词元的句数（上界：UTF-8字节数＋2＞512）': int(((Bt + 2) > 512).sum())}]), 'S14_文本统计与截断.csv')
    # S15 aggregation: character-weighted (baseline) vs unweighted mean of sentence vectors
    rows = []
    variants = [('字数加权（正文方案）', agg(chap, w)),
                ('字数加权（剔除仅含引号的碎片）', agg(chap, w, keep=(~frag).astype(float))),
                ('不加权平均', agg(chap, np.ones_like(w))),
                ('不加权平均（剔除仅含引号的碎片）', agg(chap, np.ones_like(w), keep=(~frag).astype(float)))]
    for m in MODELS:
        for label, (C, s) in variants:
            V = chapvec(E[m], C, s); MD = meandist(cosdist(V)); ub = iqr(MD)[3]
            Z = link(V, 'ward_raw'); P = cut(Z); st = structure(Z); dm = direct_merges(Z)
            rows.append({'模型': m, '合成方式': label,
                         '与正文方案平均距离排序的Spearman ρ': round(spearmanr(MD, MD0[m])[0], 3),
                         '说剑平均距离排序': int((-MD).argsort().argsort()[IDX['说剑']] + 1),
                         '说剑独立成类（70%阈值）': partition_checks(P)['说剑独立成类'], **st,
                         '超过IQR上界的篇章': '、'.join(CHAPTERS[i] for i in np.argsort(-MD) if MD[i] > ub),
                         '直接相并的关键篇对': '、'.join(f'{x}—{y}' for x, y in KEY_PAIRS if frozenset((x, y)) in dm),
                         '70%阈值下的篇群划分': groups_text(P)})
    save(pd.DataFrame(rows), 'S15_篇章向量合成方式.csv')
    print('written to', a.out)


if __name__ == '__main__':
    main()
