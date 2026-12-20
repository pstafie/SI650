# src/pool_new.py
# Builds blinded grading sheets for new queries: pools the top results of every system, then goes deeper until each query has at least 50 titles.
# Usage: python3 src/pool_new.py data/processed/retrieval_corpus.csv data/queries/queries.csv data/queries/queries_new.csv
import sys, os, random, numpy as np, pandas as pd
corpus, dummy, newq = sys.argv[1:4]
sys.argv = ["x", corpus, dummy]
exec(open("src/improved.py").read().split("def ndcg")[0])   # loads the frozen parser and systems

from sentence_transformers import SentenceTransformer

Q = pd.read_csv(newq, dtype=str)   # columns: qid, query_text
namecol = next(c for c in d.columns if c.lower() in ("name", "title"))
engcol = next((c for c in d.columns if c.lower() == "english name"), None)
aid = pd.to_numeric(d.anime_id).to_numpy()

print("Embedding synopses for the dense baseline (a few minutes on CPU)...")
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
doc = model.encode(d.Synopsis.astype(str).tolist(), batch_size=64, normalize_embeddings=True,
                   show_progress_bar=True, convert_to_numpy=True)

SYSTEMS = ["popularity", "bm25", "parse_hard", "parse_hard_syn", "dense"]
rng = random.Random(20261218)
rows, keys = [], []
for _, r in Q.iterrows():
    qe = model.encode([r.query_text], normalize_embeddings=True, convert_to_numpy=True)[0]
    lists = {s: [int(i) for i in rank(r.query_text, s)[:300]] for s in SYSTEMS if s != "dense"}
    lists["dense"] = [int(i) for i in np.lexsort((aid, -(doc @ qe)))[:300]]
    pool, depth = set(), 0
    while (depth < 10 or len(pool) < 50) and depth < 300:   # all top-10s, then deeper until 50 titles
        for s in SYSTEMS: pool.add(lists[s][depth])
        depth += 1
    order = sorted(pool); rng.shuffle(order)
    pos = {s: {i: k + 1 for k, i in enumerate(lists[s])} for s in SYSTEMS}
    for i in order:
        rows.append(dict(qid=r.qid, query=r.query_text, anime_id=d.anime_id.iloc[i], title=d[namecol].iloc[i],
                         english=d[engcol].iloc[i] if engcol else "", genres=d.Genres.iloc[i], type=d.Type.iloc[i],
                         episodes=d.Episodes.iloc[i], rating=d.Rating.iloc[i], synopsis=d.Synopsis.iloc[i][:300], grade_0_2=""))
        keys.append(dict(qid=r.qid, anime_id=d.anime_id.iloc[i], **{f"rank_{s}": pos[s].get(i, "") for s in SYSTEMS}))
    print(r.qid, r.query_text, "->", len(order), "titles to grade")

os.makedirs("data/judging", exist_ok=True)
pd.DataFrame(rows).to_csv("data/judging/judging_sheet_new.csv", index=False)
pd.DataFrame(keys).to_csv("data/judging/new_pool_key_DO_NOT_OPEN.csv", index=False)
print("\nSend Bocheng: data/judging/judging_sheet_new.csv  (do NOT send the key file)")
