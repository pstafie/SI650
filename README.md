# Natural Language Anime Recommendation: Handling Negated Constraints

SI 650 / EECS 549 course project (Philip Stafie, Bocheng Su). We compare random, popularity, BM25, dense retrieval (all-MiniLM-L6-v2) and a negation-aware parser in front of BM25 on a cleaned MyAnimeList corpus of 9,979 titles, using 40 queries and 2,054 graded (query, title) pairs.

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Python 3.12 was used. The corpus is `data/processed/retrieval_corpus.csv` (cleaned from the Kaggle "MyAnimeList Dataset" by dbdmobile, `anime-dataset-2023.csv`, kept in `data/raw/` if you download it).

## Run the system interactively

```
python3 src/demo.py data/processed/retrieval_corpus.csv data/queries/queries.csv "romance anime with no fan service"
```

With no query given, the script asks you to type queries one at a time. It uses the frozen parser in `src/improved.py` and prints the top results.

## Reproduce the results

Score the held-out queries (Q101 to Q115) against the full graded pool:

```
python3 src/score_test.py data/judging/test_top10_from_real_corpus.csv data/judging/all_grades_40_queries.csv
```

Use the 40-query grades file, not an older partial judging sheet. Expected nDCG@10 on the 15 held-out queries: popularity 0.10, BM25 0.28, parser 0.58, parser plus synonyms 0.59. The dense retriever (0.34) is run separately with `src/dense_retrieve.py`; see its docstring.

Confidence intervals (held-out queries):

```
python3 src/bootstrap_ci.py data/judging/top10_all_systems.csv data/judging/all_grades_40_queries.csv
```

Hybrid experiment:

```
python3 src/hybrid.py data/processed/retrieval_corpus.csv dense_positive_top500.csv data/judging/all_grades_40_queries.csv data/judging/top10_all_systems.csv
```

## Files

| Path | What it does |
|---|---|
| `src/prepare_corpus.py` | Cleans the raw MyAnimeList data into `data/processed/retrieval_corpus.csv` |
| `src/improved.py` | The frozen negation parser and all systems (random, popularity, BM25, BM25 with negated words removed, parser, parser plus synonyms) |
| `src/baselines.py` | Baseline systems and metrics |
| `src/dense_retrieve.py` | Dense retrieval with all-MiniLM-L6-v2 (written by Bocheng Su) |
| `src/dense_positive.py` | Dense retrieval on the positive part of each query (used for the hybrid) |
| `src/pool_new.py`, `src/coverage_all.py`, `src/run_test.py` | Build the judging pools and check that every top-10 result has a grade |
| `src/score_test.py` | nDCG@10, P@10 and MRR per system from a top-10 file and the graded file |
| `src/bootstrap_ci.py` | 95% bootstrap confidence intervals and paired differences for nDCG@10 |
| `src/hybrid.py` | Hybrid of dense retrieval on the positive text plus the parser's exclusions |
| `src/violation_rate.py` | How often a top-10 result breaks a negation |
| `src/parser_misses.py`, `src/design_checks.py`, `src/stats.py` | Parser diagnostics, design checks and corpus statistics |
| `src/demo.py` | Interactive demo |
| `data/queries/` | The 40 queries (20 development, 15 held-out, 5 supplementary) |
| `data/judging/` | Judging sheets, top-10 results and the graded pairs (`all_grades_40_queries.csv`) |
| `reports/` | Corpus statistics and design checks |
| `DECISIONS.md` | Design decisions made while building the system |

## Judging

Pooled, blinded relevance judging on a 0/1/2 scale. Philip Stafie judged queries 1 to 20 and Bocheng Su judged queries 21 to 40. Unjudged titles count as grade 0.

## Notes

The parser was frozen before the held-out and supplementary queries were scored. 
