"""Score the held-out queries. Usage: python3 src/score_test.py data/judging/test_top10_from_real_corpus.csv data/judging/judging_sheet_test_graded.csv
nDCG@10 (gain 2^g-1, log2 discount, ideal from all judged titles of the query), P@10 (grade>=1), MRR (first grade>=1). Unjudged = 0."""
import sys, numpy as np, pandas as pd
top, sheet = pd.read_csv(sys.argv[1]), pd.read_csv(sys.argv[2])
g = next((c for c in ["grade_0_2","grade","relevance","rel","label","score"] if c in sheet.columns), None)
if g is None: sys.exit(f"no grade column, columns are {list(sheet.columns)}")
rel = {(r.qid, r.anime_id): r[g] for _, r in sheet.iterrows() if pd.notna(r[g])}
disc = 1 / np.log2(np.arange(2, 12))
out = []
for (sysname, qid), d in top.groupby(["system", "qid"]):
    d = d.sort_values("rank").head(10)
    gr = np.array([rel.get((qid, a), 0) for a in d.anime_id], float)
    ideal = np.sort([v for (q, _), v in rel.items() if q == qid])[::-1][:10]
    dcg = ((2**gr - 1) * disc[:len(gr)]).sum(); idcg = ((2**ideal - 1) * disc[:len(ideal)]).sum()
    hit = np.where(gr >= 1)[0]
    out.append((sysname, qid, dcg / idcg if idcg else 0, (gr >= 1).mean(), 1 / (hit[0] + 1) if len(hit) else 0))
res = pd.DataFrame(out, columns=["system", "qid", "ndcg10", "p10", "mrr"])
print(res.groupby("system")[["ndcg10", "p10", "mrr"]].mean().round(2))
print("queries:", res.qid.nunique())
