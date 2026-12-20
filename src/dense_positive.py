"""Dense retrieval on the POSITIVE part of each query (same model as the first run, untuned).
Usage: python3 src/dense_positive.py data/processed/retrieval_corpus.csv queries_positive_for_bocheng.csv
Writes dense_positive_top500.csv with columns qid, rank, anime_id."""
import sys
import numpy as np, pandas as pd, torch
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 500
corpus_path, queries_path = sys.argv[1:3]
corpus = pd.read_csv(corpus_path)
q = pd.read_csv(queries_path)
device = "cuda" if torch.cuda.is_available() else "cpu"
print("device:", device, "| titles:", len(corpus), "| queries:", len(q))
model = SentenceTransformer(MODEL_NAME, device=device)
doc = model.encode(corpus["Synopsis"].fillna("").astype(str).tolist(), batch_size=64,
                   normalize_embeddings=True, show_progress_bar=True, convert_to_numpy=True)
qe = model.encode(q["positive_text"].astype(str).tolist(), normalize_embeddings=True, convert_to_numpy=True)
scores = qe @ doc.T
ids = corpus["anime_id"].to_numpy()
rows = []
for i, qid in enumerate(q["qid"]):
    order = np.lexsort((ids, -scores[i]))[:TOP_K]      # score desc, anime_id asc (same tie rule as before)
    rows += [(qid, r, ids[j]) for r, j in enumerate(order, 1)]
out = pd.DataFrame(rows, columns=["qid", "rank", "anime_id"])
out.to_csv("dense_positive_top500.csv", index=False)
print("wrote dense_positive_top500.csv:", len(out), "rows (expected", len(q) * TOP_K, ")")
