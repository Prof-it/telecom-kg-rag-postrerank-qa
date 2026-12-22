"""Reproduce paper tables from released scores, annotations and audited categories, offline."""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from paper_followup_audit import (
    BASE, PRIMARY, TYPES, mean_mde, quality_reports, read_json, sha256, tost, write_json,
)

ROOT = Path(__file__).resolve().parents[1]


def read_csv(name: str) -> list[dict]:
    with (ROOT / name).open() as stream:
        return list(csv.DictReader(stream))


def compare(actual: list[dict], saved: list[dict]) -> None:
    if len(actual) != len(saved):
        raise ValueError("Result row count differs")
    for new, old in zip(actual, saved):
        for key, value in new.items():
            if isinstance(value, bool):
                equal = str(value) == old[key]
            elif isinstance(value, (int, float)):
                equal = math.isclose(value, float(old[key]), abs_tol=1e-9, rel_tol=1e-9)
            else:
                equal = value == old[key]
            if not equal:
                raise ValueError(f"Result mismatch in {key}: {value} != {old[key]}")


def table(path: Path, label: str, caption: str, columns: str,
          headers: list[str], rows: list[list[str]]) -> None:
    content = [
        r"\begin{table}[t]", r"\centering\footnotesize",
        r"\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.05}",
        r"\caption{" + caption + "}", r"\label{" + label + "}",
        r"\begin{tabular}{" + columns + "}", r"\toprule",
        " & ".join(headers) + r" \\", r"\midrule",
        *[" & ".join(row) + r" \\" for row in rows],
        r"\bottomrule", r"\end{tabular}", r"\end{table}", "",
    ]
    path.write_text("\n".join(content))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "reproduced")
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists():
        raise ValueError("Use a new output directory to retain previous reproductions")
    manifest = read_json(ROOT / "release_manifest.json")
    for name, checksum in manifest["exported_files_sha256"].items():
        if sha256(ROOT / name) != checksum:
            raise ValueError(f"Released input checksum mismatch: {name}")
    annotations = read_json(ROOT / "annotations/benchmark_structure.json")["items"]
    items = {row["item_id"]: row for row in annotations}
    plan = read_json(ROOT / "results/plan_test-main.json")
    metrics = read_csv("results/metrics_numeric.csv")
    grades = {(r["question_id"], r["cond"], int(r["run"])): r for r in metrics}
    expected = {(q, c, 0) for q in plan["question_ids"] for c in plan["conditions"]}
    if len(grades) != len(metrics) or set(grades) != expected:
        raise ValueError("Missing or duplicate score rows")
    if any(r["status"] != "ok" or r["protocol_id"] != plan["protocol_id"] for r in metrics):
        raise ValueError("Failed score or mixed protocol")
    qids = sorted(plan["question_ids"])
    quality, types, overall = quality_reports(items, grades, plan["conditions"], qids)
    for new, filename in (
        (quality, "quality_by_type.csv"), (types, "exploratory_type_contrasts.csv"),
        (overall, "overall_contrasts_vs_B.csv"),
    ):
        compare(new, read_csv("results/offline/" + filename))
    differences = np.array([float(grades[q, PRIMARY, 0]["fact_coverage"])
                            - float(grades[q, BASE, 0]["fact_coverage"]) for q in qids])
    equivalence = [tost(differences, margin) for margin in (.01, .02, .03)]
    compare(equivalence, read_csv("results/offline/equivalence_sensitivity.csv"))
    for row in read_csv("results/offline/minimum_detectable_effect.csv"):
        value = mean_mde(float(differences.std(ddof=1)), len(qids),
                         float(row["alpha"]), float(row["power"])) * 100
        if not math.isclose(value, float(row["fact_coverage_MDE_pp_noncentral_t"]), abs_tol=1e-9):
            raise ValueError("MDE did not reproduce")
    occ = read_csv("results/provenance/occurrence_categories.csv")
    questions = read_csv("results/provenance/question_audit.csv")
    audit = read_json(ROOT / "results/provenance/summary.json")
    if len({r["occurrence_id"] for r in occ}) != len(occ) or {q["question_id"] for q in questions} != set(qids):
        raise ValueError("Occurrence or question denominators do not reconcile")
    for group in ("all", "multi-evidence"):
        records = [r for r in occ if group == "all" or r["question_type"] == group]
        qq = [q for q in questions if group == "all" or q["question_type"] == group]
        counts = Counter(r["category"] for r in records)
        for category, key in (
            ("verified_match", "verified_reference_clause_overlap_occurrences"),
            ("verified_no_overlap", "verified_provenance_no_reference_clause_overlap"),
            ("unresolved", "unresolved_occurrences_unknown_overlap"),
        ):
            if counts[category] != audit[group][key]["numerator"]:
                raise ValueError(f"Provenance mismatch: {group}/{category}")
        if sum(counts.values()) != audit[group]["occurrences"]:
            raise ValueError("Provenance categories do not partition all occurrences")
        for field, key in (
            ("audited_any_verified_reference_clause_overlap", "audited_questions_with_verified_reference_clause_overlap"),
            ("audited_all_distinct_reference_clauses_overlap", "audited_questions_covering_all_reference_clauses"),
        ):
            if sum(q[field] == "True" for q in qq) != audit[group][key]["numerator"]:
                raise ValueError("Question provenance result mismatch")
    delivery = read_csv("results/delivery_per_question.csv")
    hist = Counter((r["condition"], int(r["complete_delivered_triples"])) for r in delivery)
    saved_hist = {(r["condition"], int(r["complete_triples"])): int(r["questions"])
                  for r in read_csv("results/offline/triple_count_histogram.csv")}
    if dict(hist) != saved_hist:
        raise ValueError("Delivery histogram mismatch")
    cost = read_json(ROOT / "results/offline/construction_cost.json")
    rates = [(0.10, 0.50), (1.00, 5.00)]
    total = 0.0
    for phase, (input_rate, output_rate) in zip(cost["phases"], rates):
        value = (phase["proxy_input_tokens"] * input_rate + phase["logged_output_tokens"] * output_rate) / 1e6
        if not math.isclose(value, phase["conditional_usd"], abs_tol=1e-10):
            raise ValueError("Conditional build-price calculation mismatch")
        total += value
    if not math.isclose(total, cost["conditional_total_usd"], abs_tol=1e-10):
        raise ValueError("Build total mismatch")
    for row in cost["graph_only_amortisation"]:
        if not math.isclose(1000 * total / row["lifetime_queries"],
                            row["conditional_build_usd_per_1000_queries"], abs_tol=1e-10):
            raise ValueError("Amortisation mismatch")
    out.mkdir(parents=True)
    benchmark_rows = []
    for name in ("38.104", "38.523-1", "38.799", *TYPES):
        selected = [i for i in annotations if name in (i["specification_number"], i["question_type"])]
        label = {"procedure-condition": "Procedure--condition", "single-passage": "Single-passage",
                 "multi-evidence": "Multi-evidence", "table-parameter": "Table--parameter"}.get(name, "TS " + name)
        benchmark_rows.append([label, str(len(selected)),
                               str(sum(i["split"] == "dev" for i in selected)),
                               str(sum(i["split"] == "test" for i in selected))])
    benchmark_rows.append(["Total (each partition)", "466", "95", "371"])
    table(out / "benchmark.tex", "tab:benchmark-stats",
          "Benchmark composition. Specification and type rows are separate partitions.", "lrrr",
          ["Group", "All", "Dev.", "Test"], benchmark_rows)
    labels = {
        "0:-:-": "0: closed-book", "A:-:matched": "A: matched", "A:-:overhead": "A: full top-5",
        "B:-:-": "B: reranked", PRIMARY: "C: matched", "C:t10-h1-g20:overhead": "C: overhead",
        "D:t10-h1-g20:matched": "D: joint rerank", "RAND:t10-h1-g20:matched": "RAND: matched",
        "UNF:t10-h1-g20:matched": "UNF: matched",
    }
    qindex = {(r["question_type"], r["condition"]): r for r in quality}
    table(out / "main_results.tex", "tab:main-results",
          "Test answer quality ($n=371$). FC: automated fact coverage; fully correct: all required facts, no material error.",
          "lrr", ["Condition", "FC (\\%)", "Fully correct (\\%)"],
          [[label, f"{qindex['all', cond]['fact_coverage_pct']:.2f}",
            f"{qindex['all', cond]['fully_correct_pct']:.2f}"] for cond, label in labels.items()])
    contrasts = read_csv("results/stats_contrasts.csv")
    primary_rows = []
    for cond, label in ((PRIMARY, "C matched $-$ B"), ("C:t10-h1-g20:overhead", "C overhead $-$ B")):
        r = next(r for r in contrasts if r["contrast"] == cond + " - " + BASE)
        primary_rows.append([label, f"{float(r['mean_diff_fact_coverage'])*100:+.2f}",
                             f"[{float(r['ci95_low'])*100:.2f}, {float(r['ci95_high'])*100:.2f}]",
                             f"{float(r['wilcoxon_p_holm']):.3f}"])
    for r in equivalence:
        primary_rows.append(["TOST", f"$\\pm{r['margin_pp']:.0f}$",
                             f"[{r['ci90_low_pp']:.2f}, {r['ci90_high_pp']:.2f}]", f"{r['tost_p']:.4f}"])
    table(out / "primary.tex", "tab:primary-contrast",
          "FC contrasts (effect in pp, unadjusted 95\\% bootstrap CI, Holm-adjusted Wilcoxon $p$); "
          "exploratory post-hoc TOST (margin in pp, paired-$t$ 90\\% CI, larger one-sided $p$).",
          "lrrr", ["Analysis", "Effect/margin", "Interval", "$p$"], primary_rows)
    def fraction(key: str) -> str:
        r = audit["all"][key]
        return f"{r['numerator']:,}/{r['denominator']:,} ({r['percentage']:.2f}\\%)"
    table(out / "delivery.tex", "tab:delivery-provenance",
          "Default matched-C audit; all questions and delivered occurrences retained. Unknown overlap is not irrelevance.",
          "lr", ["Measure", "Count (fraction)"], [
              ["Questions receiving triples", fraction("questions_receiving_triples")],
              ["Exact source-clause provenance", fraction("audited_verified_exact_provenance_occurrences")],
              ["Verified reference-clause overlap", fraction("verified_reference_clause_overlap_occurrences")],
              ["Verified provenance, no overlap", fraction("verified_provenance_no_reference_clause_overlap")],
              ["Overlap unknown", fraction("unresolved_occurrences_unknown_overlap")],
              ["Questions with verified overlap", fraction("audited_questions_with_verified_reference_clause_overlap")],
              ["D: questions receiving triples", r"24/371 (6.47\%)"],
          ])
    tindex = {(r["question_type"], r["condition_minus_B"]): r for r in types}
    type_rows = []
    for kind, short in zip(TYPES, ("Procedure", "Single", "Multi-evidence", "Table")):
        r = tindex[kind, PRIMARY]
        type_rows.append([short, str(r["n"]), f"{qindex[kind, BASE]['fact_coverage_pct']:.2f}",
                          f"{qindex[kind, PRIMARY]['fact_coverage_pct']:.2f}",
                          f"{r['mean_difference_pp']:+.2f}",
                          f"[{r['ci95_low_pp']:.2f}, {r['ci95_high_pp']:.2f}]"])
    table(out / "types.tex", "tab:question-types", "Exploratory question-type FC (\\%) and matched C$-$B "
          "difference (pp); paired 95\\% intervals are unadjusted.", "lrrrrr",
          ["Type", "$n$", "B", "C", "$\\Delta$", "95\\% CI"], type_rows)
    summaries = {r["cond"]: r for r in read_csv("results/summary_test-main.csv")}
    costs = {r["cond"]: r for r in read_csv("results/cost_test-main.csv")}
    cost_rows = []
    for cond, label in ((BASE, "B"), (PRIMARY, "C matched"), ("C:t10-h1-g20:overhead", "C overhead")):
        r = summaries[cond]
        cost_rows.append([label, f"{float(costs[cond]['generation_usd_per_1000_questions']):.2f}",
                          f"{float(r['median_total_seconds']):.2f} / {float(r['p95_total_seconds']):.2f}"])
    cost_rows += [[r"\midrule Lifetime queries $Q$", "Build USD/1,000", ""],
                  *[[f"{r['lifetime_queries']:,}", f"{r['conditional_build_usd_per_1000_queries']:.5f}", "--"]
                    for r in cost["graph_only_amortisation"]]]
    table(out / "cost.tex", "tab:cost", "Observed generation cost per 1,000 queries and cached/concurrent "
          "stage-sum latency. Lower block: conditional graph-only amortisation of one USD 11.9425 build.",
          "lrr", ["Condition", "USD/1,000", "Median / p95 (s)"], cost_rows)
    write_json(out / "verification.json", {
        "scores_checked": len(metrics), "quality_rows_recomputed": len(quality),
        "type_contrasts_recomputed": len(types), "tost_and_mde_recomputed": True,
        "occurrences_reconciled": len(occ), "questions_retained": len(questions),
        "cost_and_amortisation_recomputed": True,
        "limits": "Source-clause recovery and answer grading are not rerun; raw inputs are intentionally excluded.",
    })
    print(f"Verified {len(metrics)} scores and reproduced six paper table files including benchmark composition.")


if __name__ == "__main__":
    main()
