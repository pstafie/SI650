"""Check that every top-10 (qid, anime_id) pair for the test queries is in the graded judging sheet.
Usage: python3 src/run_test.py data/processed/retrieval_corpus.csv data/queries/queries_test_run.csv data/judging/judging_sheet_test_graded.csv
Runs the frozen src/improved.py unchanged (via runpy, in a temp dir so its own report file is not overwritten) and reuses its rank().
Also writes data/judging/test_top10_from_real_corpus.csv (qid, system, rank, anime_id) for every test query and system.
"""
import sys, os, runpy, tempfile
from pathlib import Path
import pandas as pd

QIDS = [f"Q{i}" for i in range(101, 116)]
SYSTEMS = ["bm25", "parse_hard", "parse_hard_syn", "popularity"]
K = 10
PROJECT_DIR = Path(__file__).resolve().parents[1]
TOP10_FILE = PROJECT_DIR / "data" / "judging" / "test_top10_from_real_corpus.csv"

corpus_path, queries_path, sheet_path = (str(Path(p).resolve()) for p in sys.argv[1:4])
improved = Path(__file__).resolve().parent / "improved.py"
cwd = os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    try:
        sys.argv = [str(improved), corpus_path, queries_path]
        ns = runpy.run_path(str(improved), run_name="improved")
    finally:
        os.chdir(cwd)
rank, ids, q = ns["rank"], ns["ids"], ns["q"]
titles = dict(zip(ns["d"].anime_id, ns["d"].Name))

sheet = pd.read_csv(sheet_path, dtype=str).fillna("")
assert {"qid", "anime_id", "grade_0_2"} <= set(sheet.columns), f"{sheet_path} needs qid, anime_id, grade_0_2"
judged = set(zip(sheet.qid.str.strip(), sheet.anime_id.str.strip()))

found = [x for x in QIDS if x in set(q.qid)]
absent = [x for x in QIDS if x not in set(q.qid)]
if absent: print(f"WARNING: {len(absent)} test qids not in {Path(queries_path).name}: {' '.join(absent)}")

top = pd.DataFrame(
    [(r.qid, system, position, ids[i])
     for _, r in q[q.qid.isin(found)].iterrows()
     for system in SYSTEMS
     for position, i in enumerate(rank(r.query_text, system)[:K], start=1)],
    columns=["qid", "system", "rank", "anime_id"],
)
top["judged"] = [(qid, anime_id) in judged for qid, anime_id in zip(top.qid, top.anime_id)]
pairs = set(zip(top.qid, top.anime_id))
missing = sorted(pairs - judged)
print(f"{len(found)} queries x {len(SYSTEMS)} systems: {len(pairs)} distinct top-{K} pairs; missing from sheet: {len(missing)}")
for system in SYSTEMS:
    print(f"  {system}: {int((~top.judged & top.system.eq(system)).sum())} of {int(top.system.eq(system).sum())} top-{K} rows missing")
for row in top[~top.judged].itertuples(index=False):
    print(f"  MISSING {row.qid} {row.system} rank {row.rank} anime_id {row.anime_id} {titles.get(row.anime_id, '?')}")

TOP10_FILE.parent.mkdir(parents=True, exist_ok=True)
top[["qid", "system", "rank", "anime_id"]].to_csv(TOP10_FILE, index=False)
print(f"Saved {TOP10_FILE} ({len(top)} rows)")
