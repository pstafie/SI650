"""
Dense retrieval baseline (untuned).
Model: sentence-transformers/all-MiniLM-L6-v2 (pretrained, no fine-tuning)
- Embeds each title's Synopsis and each query's query_text as-is (no parsing)
- Ranks all titles by cosine similarity (L2-normalized embeddings, dot product)
- Ties broken by anime_id ascending for reproducibility
- Writes top-100 per query: qid, rank (1-based), anime_id

Usage:
  pip install sentence-transformers pandas
  python dense_retrieve.py retrieval_corpus.csv queries_dev_for_bocheng.csv queries_test_for_bocheng.csv
"""
import sys
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 100
OUT = "dense_top100.csv"


def main(corpus_path, *query_paths):
    corpus = pd.read_csv(corpus_path)
    for col in ("anime_id", "Synopsis"):
        if col not in corpus.columns:
            sys.exit(f"Corpus missing column: {col}. Found: {list(corpus.columns)}")
    n_empty = corpus["Synopsis"].isna().sum() + (corpus["Synopsis"].astype(str).str.strip() == "").sum()
    synopses = corpus["Synopsis"].fillna("").astype(str).tolist()
    ids = corpus["anime_id"].to_numpy()
    print(f"Corpus: {len(corpus)} titles ({n_empty} empty synopses embedded as '')")

    queries = pd.concat([pd.read_csv(p) for p in query_paths], ignore_index=True)
    print(f"Queries: {len(queries)}")

    model = SentenceTransformer(MODEL_NAME, device="cuda")
    doc_emb = model.encode(synopses, batch_size=64, normalize_embeddings=True,
                           show_progress_bar=True, convert_to_numpy=True)
    q_emb = model.encode(queries["query_text"].astype(str).tolist(),
                         normalize_embeddings=True, convert_to_numpy=True)

    scores = q_emb @ doc_emb.T  # cosine similarity
    rows = []
    for qi, qid in enumerate(queries["qid"]):
        s = scores[qi]
        order = np.lexsort((ids, -s))[:TOP_K]  # score desc, anime_id asc
        for r, di in enumerate(order, start=1):
            rows.append((qid, r, ids[di]))

    out = pd.DataFrame(rows, columns=["qid", "rank", "anime_id"])
    out.to_csv(OUT, index=False)
    print(f"Wrote {OUT}: {len(out)} rows (expected {len(queries) * TOP_K})")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], *sys.argv[2:])
