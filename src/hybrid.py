"""Hybrid: dense retrieval on the POSITIVE text (dense_positive_top500.csv) plus the parser's hard exclusions.
Titles matched by an enforced negation rule (the same masks the frozen parser uses) are removed from the dense ranking,
then the top 10 are scored. Compared with plain dense retrieval and the parser.
Usage: python3 src/hybrid.py data/processed/retrieval_corpus.csv dense_positive_top500.csv data/judging/all_grades_40_queries.csv data/judging/top10_all_systems.csv
Needs dense_positive_top500.csv from src/dense_positive.py. Queries are read from data/queries/*.csv.
Groups: held-out = Q101-Q115, development = every other query that has a dense ranking and grades."""
import sys, glob
import numpy as np, pandas as pd

corpus, dense_file, grades_file, top10_file = sys.argv[1:5]
sys.argv = ["x", corpus, "data/queries/queries.csv"]
exec(open("src/improved.py").read().split("def ndcg")[0])   # loads the frozen parser (parse) and the corpus (d)

# query text per qid, from whichever query files have it
qtext = {}
for f in glob.glob("data/queries/*.csv"):
    q = pd.read_csv(f)
    qc = next((c for c in q.columns if c.lower() == "qid"), None)
    tc = next((c for c in q.columns if c.lower() in ("query", "query_text", "text")), None)
    if qc and tc: qtext.update(dict(zip(q[qc], q[tc])))

dense = pd.read_csv(dense_file).sort_values(["qid", "rank"])
grades = pd.read_csv(grades_file)
rel = {(r.qid, r.anime_id): r.grade_0_2 for r in grades.dropna(subset=["grade_0_2"]).itertuples()}
top10 = pd.read_csv(top10_file)
ids = d.anime_id.to_numpy()
disc = 1 / np.log2(np.arange(2, 12))

def ndcg(qid, ranked):
    g = np.array([rel.get((qid, a), 0) for a in ranked[:10]], float)
    ideal = np.sort([v for (q, _), v in rel.items() if q == qid])[::-1][:10]
    idcg = ((2 ** ideal - 1) * disc[:len(ideal)]).sum()
    return ((2 ** g - 1) * disc[:len(g)]).sum() / idcg if idcg else 0.0

rows = []
for qid, grp in dense.groupby("qid"):
    if qid not in qtext or not any(q == qid for q, _ in rel): continue
    viol = np.zeros(len(d), bool)
    for m in parse(qtext[qid])[1]: viol |= m.values
    banned = set(ids[viol])
    hyb = [a for a in grp.anime_id if a not in banned]
    plain = list(grp.anime_id)
    pr = top10[(top10.system == "parse_hard_syn") & (top10.qid == qid)].sort_values("rank").anime_id.tolist()
    rows.append((qid, "held-out" if qid in {f"Q{i}" for i in range(101, 116)} else "development",
                 ndcg(qid, plain), ndcg(qid, hyb), ndcg(qid, pr) if pr else np.nan,
                 sum(a in banned for a in plain[:10]), sum((qid, a) not in rel for a in hyb[:10])))
res = pd.DataFrame(rows, columns=["qid", "group", "dense_positive", "hybrid", "parser_syn", "removed_from_top10", "unjudged_in_hybrid_top10"])
print(res.groupby("group")[["dense_positive", "hybrid", "parser_syn"]].mean().round(3))
print(res.groupby("group")[["removed_from_top10", "unjudged_in_hybrid_top10"]].sum())
print("queries per group:", res.group.value_counts().to_dict())
