import argparse
from pathlib import Path

import yaml

from app.ledger.db import init_db
from app.services import experiments

EVAL_DIR = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="run an experiment grid from the command line")
    parser.add_argument("--config", default=str(EVAL_DIR / "configs" / "alpha_sweep.yaml"))
    parser.add_argument("--queries", default=str(EVAL_DIR / "queries.yaml"))
    parser.add_argument("--name", default="sweep")
    parser.add_argument("--n-rank-samples", type=int, default=100)
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--n-gen", type=int, default=5)
    parser.add_argument("--limit", type=int, default=0, help="only the first N queries")
    args = parser.parse_args()

    init_db()
    grid = yaml.safe_load(Path(args.config).read_text())["grid"]
    queries = yaml.safe_load(Path(args.queries).read_text())["queries"]
    if args.limit:
        queries = queries[: args.limit]

    exp = experiments.create(
        args.name,
        queries,
        grid,
        args.n_rank_samples,
        args.n_gen if args.generate else 0,
        args.generate,
    )
    print(f"experiment {exp.id} with {len(queries)} queries and {len(grid)} configs")
    experiments.run_experiment(exp.id)
    exp = experiments.repo.get_experiment(exp.id)
    print(f"status {exp.status}" + (f": {exp.error}" if exp.error else ""))
    print(f"report with: python -m app.eval.report --experiment {exp.id}")


if __name__ == "__main__":
    main()
