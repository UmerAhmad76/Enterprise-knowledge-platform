# Evaluation
The packaged golden dataset has seven relevance cases and three forbidden-title ACL cases for the demo fixtures. Seed using scripts/seed_demo.py, then run from the repository root:

    python eval/runners/run_retrieval_eval.py --local

Drop --local for the real OpenSearch adapter. The JSON report identifies the backend. Thresholds are recall@5 >= .8, MRR >= .6 and zero forbidden titles; a failed gate exits 1. The cases are intentionally small and not a production benchmark. No answer-faithfulness scores are claimed.
