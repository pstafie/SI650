"""Random and untuned BM25 baselines scored with forum labels only.
Usage: python src/baselines.py data/processed/retrieval_corpus.csv queries.csv
"""
import sys, re, math, random
import numpy as np, pandas as pd
from rank_bm25 import BM25Okapi

SEED, K = 20261011, 10
corpus_path, queries_path = sys.argv[1:3]
d = pd.read_csv(corpus_path, dtype=str).fillna("")
q = pd.read_csv(queries_path, dtype=str).fillna("")

def doc_text(r):
    parts = [r["Name"], r["English name"], r["Genres"], r["Type"], r["Studios"], r["Synopsis"]]
    return " ".join(p for p in parts if p and p != "UNKNOWN")
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
ids = d["anime_id"].tolist()
bm25 = BM25Okapi([tok(doc_text(r)) for _, r in d.iterrows()])   # default k1=1.5, b=0.75 (untuned)

def ndcg(ranked, rel, k=K):
    dcg = sum(1 / math.log2(i + 2) for i, x in enumerate(ranked[:k]) if x in rel)
    idcg = sum(1 / math.log2(i + 2) for i in range(min(len(rel), k)))
    return dcg / idcg if idcg else 0.0
def prec(ranked, rel, k=K): return sum(x in rel for x in ranked[:k]) / k
def rr(ranked, rel):
    for i, x in enumerate(ranked):
        if x in rel: return 1 / (i + 1)
    return 0.0
def ci(v, n=2000, rng=np.random.default_rng(SEED)):
    v = np.array(v); m = [rng.choice(v, len(v)).mean() for _ in range(n)]
    return v.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)

rng = random.Random(SEED)
results = {"random": [], "bm25": []}
for _, r in q.iterrows():
    rel = set(x for x in r["anime_ids"].split("|") if x)
    top_bm25 = [ids[i] for i in np.argsort(-bm25.get_scores(tok(r["query_text"])))[:100]]
    top_rand = rng.sample(ids, 100)
    for name, ranked in (("random", top_rand), ("bm25", top_bm25)):
        results[name].append((r["qid"], r["type"], ndcg(ranked, rel), prec(ranked, rel), rr(ranked, rel)))

print(f"{len(q)} queries, {len(d)} docs, labels = forum/stack titles only (incomplete)")
for name, rows in results.items():
    print(f"\n{name}")
    for j, m in enumerate(("nDCG@10", "P@10", "MRR"), start=2):
        mean, lo, hi = ci([x[j] for x in rows])
        print(f"  {m:8s} {mean:.3f}  [{lo:.3f}, {hi:.3f}]")
pd.DataFrame([(n,)+x for n, rows in results.items() for x in rows],
             columns=["system","qid","type","ndcg10","p10","mrr"]).to_csv("baseline_per_query.csv", index=False)
