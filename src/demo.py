# src/demo.py
# Usage: python3 src/demo.py data/processed/retrieval_corpus.csv data/queries/queries.csv "romance anime with no fan service"
# With no query given, it asks you to type queries one at a time.
import sys, numpy as np
corpus, dummy = sys.argv[1:3]
given = " ".join(sys.argv[3:])
sys.argv = ["x", corpus, dummy]
exec(open("src/improved.py").read().split("def ndcg")[0])   # loads the frozen parser and systems

namecol = next(c for c in d.columns if c.lower() in ("name", "title"))

def run(query):
    ptoks, masks, glabels, ep_mask = parse(query, "syn")
    enforced = np.zeros(len(d), bool)
    for m in masks: enforced |= m.values
    print("\nQuery:", query)
    print("Search text after cleaning:", " ".join(ptoks))
    print("Enforced negations (titles removed):", len(masks) if masks else "none; any negated words were only deleted from the search text")
    print("Genre boost:", glabels or "none", "| Episode limit:", "yes" if ep_mask is not None else "no")
    for system, label in [("bm25", "Plain BM25 (whole query, negated words included)"),
                          ("parse_hard_syn", "Parser (negation-aware)")]:
        print("\n" + label)
        for r, i in enumerate(rank(query, system)[:10], 1):
            flag = "   <-- breaks the negation" if enforced[i] else ""
            print(f"{r:2d}. {d[namecol].iloc[i]} | {d.Genres.iloc[i]} | {d.Rating.iloc[i]}{flag}")

if given:
    run(given)
else:
    while True:
        q = input("\nType a query (blank to quit): ").strip()
        if not q: break
        run(q)
