# src/violation_rate.py
# Usage: python3 src/violation_rate.py data/processed/retrieval_corpus.csv data/queries/queries.csv queries_test_run.csv data/judging/top10_all_systems.csv
import sys, re, pandas as pd, numpy as np
corpus, qa, qb, top10 = sys.argv[1:5]

# load the frozen parser (masks + parse) without running its evaluation
sys.argv = ["x", corpus, qa]
src = open("src/improved.py").read().split("def ndcg")[0]
exec(src)

Q = pd.concat([pd.read_csv(qa, dtype=str), pd.read_csv(qb, dtype=str)]).drop_duplicates("qid").fillna("")
T = pd.read_csv(top10)
print("top10 columns:", list(T.columns))
col = lambda *names: next(c for c in T.columns if c.lower() in names)
cq, cs, cr, ca = col("qid"), col("system"), col("rank"), col("anime_id")
T = T[T[cr] <= 10]
idx = {int(a): i for i, a in enumerate(d.anime_id)}

# broader, independent proxy (synopsis keywords) for the two tag-based negations
PROXY = {"ecchi": r"ecchi|fan ?service|panty|panties|busty|sexual|nude|seduc",
         "romance": r"romanc|\bcrush\b|girlfriend|boyfriend|\bdating\b|\bin love\b|fall(?:s|ing)? in love|\blovers?\b"}
prox = {k: syn.str.contains(v, regex=True).values for k, v in PROXY.items()}

rows = []
for _, r in Q.iterrows():
    _, masks, _, _ = parse(r.query_text, "syn")
    if not masks: continue
    strict = np.zeros(len(d), bool); broad = np.zeros(len(d), bool)
    for m in masks: strict |= m.values
    for k in ("ecchi", "romance"):
        if any(m is NEG_MAP[k] for m in masks): broad |= prox[k]
    for s, g in T[T[cq] == r.qid].groupby(cs):
        ii = [idx[int(a)] for a in g[ca]]
        rows.append(dict(qid=r.qid, system=s, n=len(ii), strict_vr=strict[ii].mean(),
                         broad_vr=(strict | broad)[ii].mean(), split="dev" if r.qid < "Q100" else "test"))
R = pd.DataFrame(rows)
R.to_csv("data/judging/violation_rate_per_query.csv", index=False)
pd.set_option("display.width", 200)
print("\nnegation queries:", sorted(R.qid.unique()))
print("\nMean VR@10 (strict = the parser's own tag/keyword rule; broad = adds independent synopsis keywords)")
print(R.groupby("system")[["strict_vr", "broad_vr"]].mean().round(3).sort_values("strict_vr"))
print("\nBy split (broad)"); print(R.pivot_table(index="system", columns="split", values="broad_vr").round(3))