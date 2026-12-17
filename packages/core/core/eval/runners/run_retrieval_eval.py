"""Evaluate real OpenSearch retrieval against the curated fixture dataset."""
import argparse
import json
import os
from dataclasses import asdict
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import select

from core.acl.principals import resolve_principals
from core.db.models import Tenant, User
from core.db.session import make_engine, make_session_factory
from core.embeddings.factory import embedder_from_env
from core.eval.dataset import load_cases
from core.eval.runner import run_eval
from core.search_index.client import make_opensearch_client
from core.search_index.index_manager import ACTIVE_ALIAS
from core.search_index.local import make_local_search
from core.search_index.search import make_search


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, default=Path(__file__).resolve().parents[1] / "datasets/golden/retrieval_v1.jsonl")
    parser.add_argument("--output", type=Path, default=Path("eval/reports/retrieval.json"))
    parser.add_argument("--local", action="store_true", help="Use the SQL demo adapter, not OpenSearch")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    if args.k < 1:
        parser.error("--k must be positive")
    load_dotenv()
    cases = load_cases(args.dataset)
    engine = make_engine(os.environ["DATABASE_URL"])
    client = None if args.local else make_opensearch_client(os.environ["OPENSEARCH_URL"])
    factory = make_session_factory(engine)
    embedder = embedder_from_env()
    search = make_local_search(factory, embedder) if args.local else make_search(client, ACTIVE_ALIAS)
    try:
        with factory() as session:
            def resolve(case):
                tenant = session.execute(select(Tenant).filter_by(slug=case.tenant)).scalar_one()
                user = session.execute(select(User).filter_by(tenant_id=tenant.id, email=case.user)).scalar_one()
                return resolve_principals(session, tenant.id, user.id)

            report = run_eval(cases, resolve, embedder, search, k=args.k)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"backend": "local" if args.local else "opensearch", **asdict(report)}, indent=2) + "\n", encoding="utf-8")
        print(f"Recall@{args.k}: {report.mean_recall:.3f}; MRR: {report.mean_mrr:.3f}; "
              f"nDCG: {report.mean_ndcg:.3f}; leaks: {report.total_leaks}")
        print("GATE: PASS" if report.passed else "GATE: FAIL")
        for failure in report.failures:
            print(failure)
        return 0 if report.passed else 1
    finally:
        if client is not None:
            client.close()
        engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
