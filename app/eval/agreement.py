import argparse
import csv
from collections import defaultdict

from app.ledger import repo
from app.ledger.db import init_db
from app.metrics.stats import cohen_kappa
from app.settings import settings


def main():
    parser = argparse.ArgumentParser(
        description="agreement between human labels and the judge, csv: query,candidate_id,annotator,grade"
    )
    parser.add_argument("--human", required=True)
    parser.add_argument("--judge-model", default=settings.judge_model)
    args = parser.parse_args()

    init_db()
    human = defaultdict(dict)
    with open(args.human, newline="") as f:
        for row in csv.DictReader(f):
            human[row["annotator"]][(row["query"], row["candidate_id"])] = int(row["grade"]) >= 2

    annotators = sorted(human)
    judge = {}
    for name in annotators:
        for query, cid in human[name]:
            if (query, cid) not in judge:
                labels = repo.labels_for(query, args.judge_model)
                if cid in labels:
                    judge[(query, cid)] = labels[cid].useful

    for name in annotators:
        keys = [k for k in human[name] if k in judge]
        kappa = cohen_kappa([human[name][k] for k in keys], [judge[k] for k in keys])
        print(f"{name} vs judge: kappa {kappa:.3f} on {len(keys)} pairs")

    if len(annotators) >= 2:
        a, b = annotators[:2]
        keys = [k for k in human[a] if k in human[b]]
        kappa = cohen_kappa([human[a][k] for k in keys], [human[b][k] for k in keys])
        print(f"{a} vs {b}: kappa {kappa:.3f} on {len(keys)} pairs")


if __name__ == "__main__":
    main()
