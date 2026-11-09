import uuid
import zlib
from datetime import UTC, datetime

import numpy as np

from app.attribution.nli import get_checker
from app.config import RunConfig
from app.generation.llm import get_llm
from app.ledger import repo
from app.ledger.models import Experiment, ExperimentResult
from app.metrics.attribution import eae_d, ear
from app.metrics.exposure import summary
from app.metrics.stats import bootstrap_ci, holm, non_inferior, paired_wilcoxon
from app.ranking.rank import draw
from app.retrieval import snapshots
from app.retrieval.candidates import build
from app.services import quality
from app.services.ask import ask, client
from app.services.judge import score_answer
from app.services.labels import get_labels
from app.settings import settings

COMPARED = [
    "ee_d_norm",
    "ee_r_norm",
    "eu",
    "ear",
    "eae_d_norm",
    "completeness",
    "conciseness",
    "verifiability",
]


def create(name, queries, grid, n_rank_samples=100, n_gen=0, generate=False) -> Experiment:
    labels = [g.get("label") for g in grid]
    if labels.count("baseline") != 1:
        raise ValueError("grid needs exactly one config labelled baseline")
    exp = Experiment(
        id=str(uuid.uuid4()),
        name=name,
        status="pending",
        created_at=datetime.now(UTC),
        done_queries=0,
        queries_json=queries,
        grid_json=grid,
        n_rank_samples=n_rank_samples,
        n_gen=n_gen,
        generate=generate,
        git_commit=settings.git_commit,
        judge_model=settings.judge_model,
    )
    repo.save_experiment(exp)
    return exp


def config_from(entry: dict) -> RunConfig:
    values = {k: v for k, v in entry.items() if k != "label"}
    values.setdefault("temperature", 0.0)
    return RunConfig(**values)


def run_experiment(experiment_id: str) -> None:
    exp = repo.get_experiment(experiment_id)
    exp.status = "running"
    exp.error = None
    repo.save_experiment(exp)
    checker = get_checker()
    finished = {r.query for r in repo.results_for(experiment_id)}
    try:
        llm = get_llm()
        for query in exp.queries_json:
            if query in finished:
                continue
            rows = []
            for entry in exp.grid_json:
                rows += run_one(exp, query, entry, llm, checker)
            repo.add_results(rows)
            exp.done_queries += 1
            repo.save_experiment(exp)
        exp.status = "done"
    except Exception as exc:
        exp.status = "partial" if exp.done_queries > 0 else "failed"
        exp.error = f"{exc.__class__.__name__}: {exc}"
    exp.finished_at = datetime.now(UTC)
    repo.save_experiment(exp)


def run_one(exp: Experiment, query: str, entry: dict, llm, checker) -> list[ExperimentResult]:
    label = entry["label"]
    config = config_from(entry)
    chunks, papers, _ = snapshots.get_pool(query, config.pool_size, client)
    candidates = build(chunks, papers, config)
    useful_by_id = get_labels(query, candidates, llm, settings.judge_model)
    useful = [useful_by_id[c.id] for c in candidates]

    seed = config.seed if config.seed is not None else zlib.crc32(f"{query}|{label}".encode())
    samples = draw(candidates, config, exp.n_rank_samples, seed)
    m = summary(samples, config.top_k, [c.provider for c in candidates], useful)
    values = {
        "ee_d": m["ee_d"],
        "ee_d_norm": m["ee_d_norm"],
        "ee_r": m["ee_r"],
        "ee_r_norm": m["ee_r_norm"],
        "gini": m["gini"],
        "distinct_providers": m["distinct_providers_exposed"],
        "useful_items": sum(useful),
    }

    if exp.generate and exp.n_gen > 0:
        runs, scores, faithful, graded = [], [], [], []
        for i in range(exp.n_gen):
            cfg = config.model_copy(update={"seed": seed + i})
            result = ask(
                query,
                cfg,
                llm,
                checker=checker,
                source="experiment",
                experiment_id=exp.id,
                config_label=label,
            )
            context = [s for s in result["sources"] if s["status"] != "cut"]
            passages = [c for c in candidates if c.id in {s["id"] for s in context}]
            scores.append(
                score_answer(query, result["answer"], passages, llm, settings.judge_model)
            )
            q = quality.evaluate(query, result["answer"], passages, llm, settings.judge_model)
            quality.save(result["run_id"], q, settings.judge_model)
            graded.append(q)
            runs.append(
                {
                    "items": [
                        {
                            "candidate_id": s["id"],
                            "in_context": s["status"] != "cut",
                            "cited": s["status"] == "cited",
                            "entailed": s["entailed"],
                        }
                        for s in result["sources"]
                    ]
                }
            )
            flags = [s["entailed"] for s in context if s["entailed"] is not None]
            if flags:
                faithful.append(sum(flags) / len(flags))
        values["eu"] = float(np.mean(scores))
        values["ear"] = ear(runs, config.top_k, config.attribution)
        values["eae_d_norm"] = eae_d(runs, len(candidates), config.top_k, config.attribution)[1]
        if faithful:
            values["nli_faithfulness"] = float(np.mean(faithful))
        for name in ("completeness", "conciseness", "verifiability"):
            values[name] = float(np.mean([q[name] for q in graded]))

    return [
        ExperimentResult(
            experiment_id=exp.id,
            query=query,
            config_label=label,
            config_hash=config.hash(),
            metric=metric,
            value=float(value),
        )
        for metric, value in values.items()
        if value is not None
    ]


def summarise(experiment_id: str, margin: float = 0.3) -> dict:
    exp = repo.get_experiment(experiment_id)
    table: dict[str, dict[str, dict[str, float]]] = {}
    for row in repo.results_for(experiment_id):
        table.setdefault(row.config_label, {}).setdefault(row.metric, {})[row.query] = row.value

    labels = [g["label"] for g in exp.grid_json]
    alphas = {g["label"]: g.get("alpha") for g in exp.grid_json}
    configs = {}
    for label in labels:
        metrics = table.get(label, {})
        configs[label] = {
            "alpha": alphas[label],
            "n_queries": len(metrics.get("ee_d_norm", {})),
            "means": {m: float(np.mean(list(v.values()))) for m, v in metrics.items()},
            "stds": {m: float(np.std(list(v.values()))) for m, v in metrics.items()},
        }

    base = table.get("baseline", {})
    comparisons = {}
    for label in labels:
        if label == "baseline":
            continue
        comparisons[label] = {}
        for metric in COMPARED:
            mine, theirs = table.get(label, {}).get(metric, {}), base.get(metric, {})
            common = sorted(set(mine) & set(theirs))
            if not common:
                continue
            diffs = [mine[q] - theirs[q] for q in common]
            _, p = paired_wilcoxon([mine[q] for q in common], [theirs[q] for q in common])
            comparisons[label][metric] = {
                "mean_diff": float(np.mean(diffs)),
                "ci95": list(bootstrap_ci(diffs)),
                "p": p,
                "n": len(common),
            }

    for metric in ("ee_d_norm", "eae_d_norm"):
        with_p = [lbl for lbl in comparisons if metric in comparisons[lbl]]
        adjusted = holm([comparisons[lbl][metric]["p"] for lbl in with_p])
        for lbl, p_adj in zip(with_p, adjusted):
            comparisons[lbl][metric]["p_holm"] = p_adj

    gates = {}
    for label, comp in comparisons.items():
        g = {}
        d = comp.get("ee_d_norm")
        g["ee_d_lower"] = bool(d and d["mean_diff"] < 0 and d["p_holm"] < 0.05) if d else None
        r = comp.get("ee_r_norm")
        g["ee_r_retained"] = bool(r["ci95"][0] > -0.05) if r else None
        u = comp.get("eu")
        if u:
            diffs = [
                table[label]["eu"][q] - base["eu"][q]
                for q in sorted(set(table[label]["eu"]) & set(base["eu"]))
            ]
            g["eu_non_inferior"] = non_inferior(diffs, margin)
        else:
            g["eu_non_inferior"] = None
        a = comp.get("eae_d_norm")
        g["eae_d_lower"] = bool(a and a["mean_diff"] < 0 and a["p_holm"] < 0.05) if a else None
        gates[label] = g

    recommended, reason = None, "no config passed every gate"
    ranked = sorted(
        (lbl for lbl in gates if alphas.get(lbl) is not None), key=lambda lbl: alphas[lbl]
    )
    for label in ranked:
        failed = [name for name, ok in gates[label].items() if ok is False]
        if not failed:
            recommended, reason = alphas[label], f"{label} passed every applicable gate"
            break
    skipped = [name for name, ok in next(iter(gates.values()), {}).items() if ok is None]
    if skipped:
        reason += f"; skipped (not generated): {', '.join(skipped)}"

    return {
        "experiment_id": experiment_id,
        "name": exp.name,
        "status": exp.status,
        "margin": margin,
        "git_commit": exp.git_commit,
        "configs": configs,
        "comparisons": comparisons,
        "gates": gates,
        "recommended_alpha": recommended,
        "reason": reason,
    }
