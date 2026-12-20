"""Query-parsing variants on top of BM25 (synopsis only). BM25 parameters stay at defaults.
Usage: python3 src/improved.py data/processed/retrieval_corpus.csv data/queries/queries.csv
Systems: bm25 (plain) | bm25_stop (stopwords removed) | parse_soft (stopwords + negation penalty + genre/episode handling)
         | parse_hard (same, but excluded titles are removed)
"""
import sys, re, math, os
import numpy as np, pandas as pd
from rank_bm25 import BM25Okapi

corpus_path, queries_path = sys.argv[1:3]
d = pd.read_csv(corpus_path, dtype=str).fillna("")
q = pd.read_csv(queries_path, dtype=str).fillna("")
ids = d.anime_id.tolist()
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
bm25 = BM25Okapi([tok(s) for s in d.Synopsis])

STOP = set("a an the of to in on for with and or but is are be that this it its as at by from i me my we you your who what which "
           "some any more most very really just about into than then so can could would should will not no without only "
           "under fewer episode episodes cours most least over low weirded out wants set moments excessive anime show shows series watch watching recommend recommendation good best great something anything one ones like want looking "
           "friend get also few finish about day".split())
STOP_STRUCT = set("main character characters protagonist protagonists lead".split())   # v4a: structural words that describe the query, not the content
SYN = {"overpowered": ["strongest", "invincible", "unbeatable", "powerful"],   # v4b: small fixed lexicon, written once, frozen before test
       "wholesome": ["heartwarming", "gentle"], "relaxing": ["peaceful", "calm", "iyashikei"],
       "fluffy": ["cute", "gentle"], "scary": ["terrifying", "horror"], "funny": ["humorous"]}
NEG_CUES = r"(?:no|without|not|non|excluding|less)"
GENRES = {"romance": "Romance", "action": "Action", "comedy": "Comedy", "horror": "Horror", "mystery": "Mystery", "sports": "Sports",
          "sport": "Sports", "fantasy": "Fantasy", "drama": "Drama", "scary": "Horror"}
# negated phrase -> predicate over the corpus (tags / ratings only; no synopsis keywords)
genres = d.Genres.map(lambda s: [g.strip() for g in s.split(",")])
has = lambda g: genres.map(lambda L: g in L)
NEG_MAP = {
    "fan service": has("Ecchi"), "fanservice": has("Ecchi"), "ecchi": has("Ecchi"),
    "romance": has("Romance"), "drama": has("Drama"),
    "kids": d.Rating.isin(["G - All Ages", "PG - Children"]), "children": d.Rating.isin(["G - All Ages", "PG - Children"]),
}
syn = d.Synopsis.str.lower()
NEG_MAP.update({  # text-based exclusions (no tag exists): keyword match in the synopsis
    "harem": syn.str.contains(r"\bharem", regex=True), "harems": syn.str.contains(r"\bharem", regex=True),
    "isekai": syn.str.contains(r"isekai|another world|reincarnat|summoned|transported to", regex=True),
    "high school": syn.str.contains(r"high school|highschool", regex=True),
})
eps = pd.to_numeric(d.Episodes, errors="coerce")
members = np.log1p(pd.to_numeric(d.Members, errors="coerce").fillna(0)).values

def parse(query, mode="v3"):
    """-> (positive_tokens, excluded_masks, genre_labels, episode_mask or None)
    A negated phrase ("no X", "without X", "not X", "low-X") is ALWAYS removed from the positive text, even when it
    cannot be mapped to a tag or keyword, so a negated word is never searched for as if it were wanted."""
    ql = query.lower()
    neg_masks, neg_spans = [], []
    pats = [NEG_CUES + r"\s+(?:for\s+|set\s+in\s+)?([a-z ]+?)(?=,|\band\b|\bbut\b|\bfor\b|$)", r"\blow[- ]([a-z]+)"]
    for pat in pats:
        for m in re.finditer(pat, ql):
            phrase = " " + m.group(1).strip() + " "
            neg_spans.append(m.span())
            for key, mask in NEG_MAP.items():
                if " " + key + " " in phrase or (key + " ") in phrase.lstrip() or phrase.strip().startswith(key):
                    neg_masks.append(mask); break
    pos = ql
    for s_, e_ in sorted(neg_spans, reverse=True): pos = pos[:s_] + " " + pos[e_:]
    ep_mask = None
    m = re.search(r"(?:under|fewer than|less than)\s+(\d+)\s+episodes", ql) or re.search(r"(\d+)\s+(?:or fewer|or less)\s+episodes", ql)
    if m: n = int(m.group(1)); ep_mask = eps.le(n if "or" in m.group(0) else n - 1)
    else:
        m = re.search(r"\b(\d+)\s+episodes", ql)
        if m: ep_mask = eps.eq(int(m.group(1)))
    glabels = [GENRES[t] for t in tok(pos) if t in GENRES]
    stop = STOP | STOP_STRUCT if mode in ("stop", "syn") else STOP
    ptoks = [t for t in tok(pos) if t not in stop and not t.isdigit()]
    if mode == "syn": ptoks = ptoks + [x for t in list(ptoks) for x in SYN.get(t, [])]
    return ptoks, neg_masks, glabels, ep_mask

def norm(x):
    lo, hi = x.min(), x.max()
    return (x - lo) / (hi - lo) if hi > lo else x * 0

def rank(query, system, lam=1.0, mu=0.3, nu=1.0):
    if system == "bm25": return np.argsort(-bm25.get_scores(tok(query)))
    if system == "popularity": return np.argsort(-members)
    if system == "bm25_stop": ptoks = parse(query)[0]; return np.argsort(-norm(bm25.get_scores(ptoks))) if ptoks else np.argsort(-bm25.get_scores(tok(query)))
    mode = "stop" if system.endswith("_stop") else "syn" if system.endswith("_syn") else "v3"
    system = system.replace("_stop", "").replace("_syn", "")
    ptoks, neg_masks, glabels, ep_mask = parse(query, mode)
    s = norm(bm25.get_scores(ptoks)) if ptoks else norm(members)   # no content words left: fall back to popularity
    if system == "bm25_stop": return np.argsort(-norm(bm25.get_scores(ptoks))) if ptoks else np.argsort(-bm25.get_scores(tok(query)))
    for g in glabels: s = s + mu * has(g).values
    if ep_mask is not None: s = s + nu * ep_mask.fillna(False).values
    viol = np.zeros(len(d), bool)
    for m in neg_masks: viol |= m.values
    if system.startswith("pop_w"): s = s + float(system[5:]) * norm(members)   # popularity prior, fixed grid, soft negation
    s = s - (lam if system != "parse_hard" else 1e6) * viol
    return np.argsort(-s)

def ndcg(r, rel, k=10):
    dcg = sum(1 / math.log2(i + 2) for i, x in enumerate(r[:k]) if x in rel)
    return dcg / sum(1 / math.log2(i + 2) for i in range(min(len(rel), k)))
POP_GRID = [0.1, 0.2, 0.5]   # fixed in advance; choose one on judged dev queries, not on forum labels
SYS = ["popularity", "bm25", "bm25_stop", "parse_soft", "parse_hard", "parse_hard_stop", "parse_hard_syn"] + [f"pop_w{w}" for w in POP_GRID] + ["pop_w0.2_stop", "pop_w0.2_syn"]
rows = []
rplus = d.Rating.eq("R+ - Mild Nudity")
for _, r in q.iterrows():
    rel = set(x for x in r.anime_ids.split("|") if x)
    ptoks, neg_masks, glabels, ep_mask = parse(r.query_text, "syn" if False else "v3")
    for sname in SYS:
        order = rank(r.query_text, sname); top = order[:10]; r_ids = [ids[i] for i in order]
        viol = np.zeros(len(d), bool)
        for m in neg_masks: viol |= m.values
        has_ecchi = any(m is NEG_MAP["ecchi"] for m in neg_masks)
        rows.append(dict(system=sname, qid=r.qid, type=r["type"], ndcg10=ndcg(r_ids, rel),
            recall100=len([x for x in r_ids[:100] if x in rel]) / len(rel),
            first_rank=next((i + 1 for i, x in enumerate(r_ids) if x in rel), len(r_ids) + 1),
            neg_query=bool(neg_masks), viol10=viol[top].mean() if neg_masks else np.nan,
            rplus10=rplus.values[top].mean() if has_ecchi else np.nan,
            ep_query=ep_mask is not None, epsat10=ep_mask.fillna(False).values[top].mean() if ep_mask is not None else np.nan,
            parsed_pos=" ".join(ptoks), n_neg=len(neg_masks)))
res = pd.DataFrame(rows)
os.makedirs("reports", exist_ok=True); res.to_csv("reports/improved_per_query.csv", index=False)
print("parsed queries (positive tokens | #negations | genres | episode constraint):")
for _, r in q.iterrows():
    p, n, g, e = parse(r.query_text); print(f"  {r.qid} {r.query_text[:50]:50s} -> {' '.join(p)[:40]:40s} | {len(n)} | {g} | {'yes' if e is not None else ''}")
agg = res.groupby("system").agg(ndcg10=("ndcg10", "mean"), recall100=("recall100", "mean"), median_first_rank=("first_rank", "median"),
        viol10=("viol10", "mean"), rplus10_ecchi_queries=("rplus10", "mean"), epsat10=("epsat10", "mean")).reindex(SYS)
print("\n", agg.round(3).to_string())
