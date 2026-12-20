# src/parser_misses.py
# Usage: python3 src/parser_misses.py data/processed/retrieval_corpus.csv data/queries/queries.csv data/queries/queries_test_run.csv data/judging/top10_all_systems.csv
import sys, pandas as pd, numpy as np
corpus, qa, qb, top10 = sys.argv[1:5]
sys.argv = ["x", corpus, qa]
exec(open("src/improved.py").read().split("def ndcg")[0])

Q = pd.concat([pd.read_csv(qa, dtype=str), pd.read_csv(qb, dtype=str)]).drop_duplicates("qid").fillna("")
T = pd.read_csv(top10); T = T[(T["rank"] <= 10) & (T.system == "parse_hard")]
idx = {int(a): i for i, a in enumerate(d.anime_id)}
namecol = next(c for c in d.columns if c.lower() in ("name", "title", "english name"))
PROXY = {"ecchi": r"ecchi|fan ?service|panty|panties|busty|sexual|nude|seduc",
                  "romance": r"romanc|\bcrush\b|girlfriend|boyfriend|\bdating\b|\bin love\b|fall(?:s|ing)? in love|\blovers?\b"}
import re
for _, r in Q.iterrows():
    _, masks, _, _ = parse(r.query_text, "syn")
    for k, pat in PROXY.items():
        if not any(m is NEG_MAP[k] for m in masks): continue
        for _, t in T[T.qid == r.qid].iterrows():
            i = idx[int(t.anime_id)]
            hits = re.findall(pat, syn.iloc[i])
            if hits:
                print(f"\n{r.qid} | query: {r.query_text}\n  rank {t['rank']}: {d[namecol].iloc[i]} | genres: {d.Genres.iloc[i]}\n  matched words: {sorted(set(hits))}\n  synopsis: {d.Synopsis.iloc[i][:300]}")