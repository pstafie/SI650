"""95% bootstrap confidence intervals and paired bootstrap differences for nDCG@10.
Usage: python3 src/bootstrap_ci.py data/judging/top10_all_systems.csv data/judging/all_grades_40_queries.csv [first_qid last_qid]
Default query range is the held-out set Q101-Q115. 5,000 resamples over queries, fixed seed.
nDCG@10: gain 2^g-1, log2 discount, ideal ranking from all judged titles of the query, unjudged = grade 0."""
import sys
import numpy as np, pandas as pd

top, grades = pd.read_csv(sys.argv[1]), pd.read_csv(sys.argv[2])
lo_q, hi_q = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (101, 115)
qids = [f"Q{i}" for i in range(lo_q, hi_q + 1)]
rel = {(r.qid, r.anime_id): r.grade_0_2 for r in grades.dropna(subset=["grade_0_2"]).itertuples()}
disc = 1 / np.log2(np.arange(2, 12))

def ndcg(sysname, qid):
    d = top[(top.system == sysname) & (top.qid == qid)].sort_values("rank").head(10)
    g = np.array([rel.get((qid, a), 0) for a in d.anime_id], float)
    ideal = np.sort([v for (q, _), v in rel.items() if q == qid])[::-1][:10]
    idcg = ((2 ** ideal - 1) * disc[:len(ideal)]).sum()
    return ((2 ** g - 1) * disc[:len(g)]).sum() / idcg if idcg else 0.0

systems = [s for s in ["popularity", "bm25", "dense", "parse_hard", "parse_hard_syn"] if s in set(top.system)]
scores = pd.DataFrame({s: [ndcg(s, q) for q in qids] for s in systems}, index=qids)
rng = np.random.default_rng(0)
idx = rng.integers(0, len(qids), size=(5000, len(qids)))   # same resamples for every system, so differences are paired

print(f"nDCG@10 on {len(qids)} queries ({qids[0]} to {qids[-1]}), 95% bootstrap CI, 5,000 resamples")
for s in systems:
    m = scores[s].values[idx].mean(axis=1)
    print(f"  {s:15s} {scores[s].mean():.2f} [{np.percentile(m, 2.5):.2f}, {np.percentile(m, 97.5):.2f}]")

print("Paired differences (A minus B):")
for a, b in [("parse_hard_syn", "dense"), ("parse_hard_syn", "bm25"), ("dense", "bm25"), ("parse_hard_syn", "parse_hard")]:
    if a in scores and b in scores:
        diff = (scores[a] - scores[b]).values
        m = diff[idx].mean(axis=1)
        print(f"  {a} - {b}: {diff.mean():+.2f} [{np.percentile(m, 2.5):+.2f}, {np.percentile(m, 97.5):+.2f}]"
              f"  better on {(diff > 1e-9).sum()}, worse on {(diff < -1e-9).sum()} of {len(qids)}")
