"""Check that every top-10 (qid, anime_id) pair for all 35 queries (dev Q001-Q020, test Q101-Q115) is in the graded file.
Usage: python3 src/coverage_all.py data/processed/retrieval_corpus.csv data/queries/queries.csv data/queries/queries_test_run.csv \
           data/judging/all_grades_35_queries.csv dense_top100.csv [out.csv]
Runs the frozen src/improved.py unchanged (via runpy on the dev queries, in a temp dir so its own report file is not overwritten)
and reuses its rank() for both query sets. Dense top 10 comes from dense_top100.csv (qid, anime_id, plus rank or score).
Writes data/judging/top10_all_systems.csv (or the optional 6th argument) with (qid, system, rank, anime_id) for every query and system.
"""
import sys, os, runpy, tempfile
from pathlib import Path
import pandas as pd

QIDS = [f"Q{i:03d}" for i in range(1, 21)] + [f"Q{i}" for i in range(101, 116)]
SYSTEMS = ["bm25", "parse_hard", "parse_hard_syn", "popularity"]
K = 10
PROJECT_DIR = Path(__file__).resolve().parents[1]
TOP10_FILE = Path(sys.argv[6]).resolve() if len(sys.argv) > 6 else PROJECT_DIR / "data" / "judging" / "top10_all_systems.csv"

corpus_path, dev_path, test_path, grades_path, dense_path = (str(Path(p).resolve()) for p in sys.argv[1:6])
for p in (corpus_path, dev_path, test_path, grades_path, dense_path):
    if not Path(p).exists(): sys.exit(f"ERROR: input file not found: {p}")
improved = Path(__file__).resolve().parent / "improved.py"
cwd = os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    try:
        sys.argv = [str(improved), corpus_path, dev_path]
        ns = runpy.run_path(str(improved), run_name="improved")
    finally:
        os.chdir(cwd)
rank, ids = ns["rank"], ns["ids"]
titles = dict(zip(ns["d"].anime_id, ns["d"].Name))

q = pd.concat([pd.read_csv(p, dtype=str).fillna("")[["qid", "query_text"]] for p in (dev_path, test_path)])
q["qid"] = q.qid.str.strip()
found = [x for x in QIDS if x in set(q.qid)]
absent = [x for x in QIDS if x not in set(q.qid)]
if absent: print(f"WARNING: {len(absent)} qids not in the query files: {' '.join(absent)}")

grades = pd.read_csv(grades_path, dtype=str).fillna("")
assert {"qid", "anime_id", "grade_0_2"} <= set(grades.columns), f"{grades_path} needs qid, anime_id, grade_0_2"
judged = set(zip(grades.qid.str.strip(), grades.anime_id.str.strip()))

dense = pd.read_csv(dense_path, dtype=str).fillna("")
assert {"qid", "anime_id"} <= set(dense.columns), f"{dense_path} needs qid, anime_id"
dense["qid"], dense["anime_id"] = dense.qid.str.strip(), dense.anime_id.str.strip()
if "rank" in dense.columns: dense = dense.assign(_r=pd.to_numeric(dense["rank"])).sort_values(["qid", "_r"], kind="stable")
elif "score" in dense.columns: dense = dense.assign(_s=pd.to_numeric(dense.score)).sort_values(["qid", "_s"], ascending=[True, False], kind="stable")
dense_top = {qid: g.anime_id.tolist()[:K] for qid, g in dense.groupby("qid", sort=False)}
no_dense = [x for x in found if x not in dense_top]
if no_dense: print(f"WARNING: {len(no_dense)} qids not in {Path(dense_path).name}: {' '.join(no_dense)}")

rows = []
for _, r in q[q.qid.isin(found)].set_index("qid").loc[found].reset_index().iterrows():
    for system in SYSTEMS:
        rows += [(r.qid, system, position, ids[i]) for position, i in enumerate(rank(r.query_text, system)[:K], start=1)]
    rows += [(r.qid, "dense", position, a) for position, a in enumerate(dense_top.get(r.qid, []), start=1)]
top = pd.DataFrame(rows, columns=["qid", "system", "rank", "anime_id"])
top["judged"] = [(qid, anime_id) in judged for qid, anime_id in zip(top.qid, top.anime_id)]
pairs = set(zip(top.qid, top.anime_id))
missing = sorted(pairs - judged)
print(f"{len(found)} queries x {len(SYSTEMS) + 1} systems: {len(pairs)} distinct top-{K} pairs; missing from grades: {len(missing)}")
for system in SYSTEMS + ["dense"]:
    print(f"  {system}: {int((~top.judged & top.system.eq(system)).sum())} of {int(top.system.eq(system).sum())} top-{K} rows missing")
for row in top[~top.judged].itertuples(index=False):
    print(f"  MISSING {row.qid} {row.system} rank {row.rank} anime_id {row.anime_id} {titles.get(row.anime_id, '?')}")

TOP10_FILE.parent.mkdir(parents=True, exist_ok=True)
top[["qid", "system", "rank", "anime_id"]].to_csv(TOP10_FILE, index=False)
print(f"Saved {TOP10_FILE} ({len(top)} rows)")
