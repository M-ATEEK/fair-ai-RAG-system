import argparse
import csv
from pathlib import Path

from app.ledger import repo
from app.ledger.db import init_db
from app.services.experiments import summarise

COLUMNS = [
    "ee_d_norm",
    "ee_r_norm",
    "eu",
    "ear",
    "eae_d_norm",
    "completeness",
    "conciseness",
    "verifiability",
    "gini",
    "distinct_providers",
]


def fmt(value):
    return "" if value is None else f"{value:.3f}"


def main():
    parser = argparse.ArgumentParser(description="write csv and a markdown table for an experiment")
    parser.add_argument("--experiment", required=True)
    parser.add_argument("--out", default="results")
    parser.add_argument("--margin", type=float, default=0.3)
    args = parser.parse_args()

    init_db()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    rows = repo.results_for(args.experiment)
    with open(out / "results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["query", "config_label", "config_hash", "metric", "value"])
        for r in rows:
            w.writerow([r.query, r.config_label, r.config_hash, r.metric, r.value])

    s = summarise(args.experiment, args.margin)
    with open(out / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["config", "alpha", "n_queries"] + COLUMNS + ["p_ee_d_holm", "ci_ee_d"])
        for label, cfg in s["configs"].items():
            comp = s["comparisons"].get(label, {}).get("ee_d_norm", {})
            w.writerow(
                [label, cfg["alpha"], cfg["n_queries"]]
                + [fmt(cfg["means"].get(c)) for c in COLUMNS]
                + [fmt(comp.get("p_holm")), comp.get("ci95", "")]
            )

    lines = [
        "| config | alpha | EE-D | EE-R | EU | EAR | EAE-D | p (EE-D, Holm) | gates |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for label, cfg in s["configs"].items():
        m = cfg["means"]
        comp = s["comparisons"].get(label, {}).get("ee_d_norm", {})
        gates = s["gates"].get(label, {})
        passed = ", ".join(
            f"{k}={'y' if v else 'n' if v is False else '-'}" for k, v in gates.items()
        )
        lines.append(
            f"| {label} | {cfg['alpha'] if cfg['alpha'] is not None else '-'} | "
            f"{fmt(m.get('ee_d_norm'))} | {fmt(m.get('ee_r_norm'))} | {fmt(m.get('eu'))} | "
            f"{fmt(m.get('ear'))} | {fmt(m.get('eae_d_norm'))} | {fmt(comp.get('p_holm'))} | {passed} |"
        )
    lines.append("")
    lines.append(f"recommended alpha: {s['recommended_alpha']} ({s['reason']})")
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
