#!/usr/bin/env python3
"""Recompute the human-validation numbers of the paper (Sec. "Human Validation").

Inputs (all released, IDs and 0/1 grades only, no specification text):
  results/human_validation/answer_key.csv          answer code -> question, condition, tier, flags
  results/human_validation/grades_first_author.csv first author, 240 blinded answers (348 facts)
  results/human_validation/grades_second_author.csv second author, 30 of those answers (43 facts)
  results/human_validation/triple_audit.csv        100 delivered triple-source pairs
  results/metrics_numeric.csv                      automated judge scores (frozen)
  annotations/benchmark_structure.json             question types

Sampling design: all 28 test questions on which the judge's full-correctness verdicts
for B and matched C differ ("discordant"), plus 92 random questions, 23 per question
type. Estimates are weighted back to the 371 test questions with strata = discordant +
the four question types among non-discordant questions. Triples are weighted by the
size of their provenance stratum (unique triple-source identities).

Usage: python analysis/human_validation.py   (standard library only)
"""
import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HV = ROOT / "results" / "human_validation"
B, C = "B:-:-", "C:t10-h1-g20:matched"
N_BOOT = 10_000


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def kappa(pairs, weights=None):
    """Cohen's kappa for binary pairs, optionally with case weights."""
    weights = weights or [1.0] * len(pairs)
    cells = Counter()
    for (a, b), w in zip(pairs, weights):
        cells[(bool(a), bool(b))] += w
    n = sum(cells.values())
    po = (cells[(True, True)] + cells[(False, False)]) / n
    pa = (cells[(True, True)] + cells[(True, False)]) / n
    pb = (cells[(True, True)] + cells[(False, True)]) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return po, (po - pe) / (1 - pe)


def answer_grades(rows):
    by = defaultdict(list)
    for r in rows:
        by[r["answer_code"]].append((int(r["covered"]), int(r["material_error"])))
    fc = {a: sum(c for c, _ in v) / len(v) for a, v in by.items()}
    full = {a: all(c == 1 and m == 0 for c, m in v) for a, v in by.items()}
    return fc, full


def main():
    key = {r["answer_code"]: r for r in read(HV / "answer_key.csv")}
    items = {i["item_id"]: i for i in json.loads((ROOT / "annotations" / "benchmark_structure.json").read_text())["items"]}
    auto = {(r["question_id"], r["cond"]): (float(r["fact_coverage"]), r["fully_correct"] == "True")
            for r in read(ROOT / "results" / "metrics_numeric.csv") if r["status"] == "ok"}
    test = sorted({q for q, c in auto if c == B})
    discordant = {q for q in test if auto[(q, B)][1] != auto[(q, C)][1]}

    fc1, full1 = answer_grades(read(HV / "grades_first_author.csv"))
    code = {(k["question_id"], k["cond"]): a for a, k in key.items()}
    sample = sorted({k["question_id"] for k in key.values()})
    qtype = lambda q: items[q]["question_type"]

    # Strata: discordant + question type among non-discordant questions
    strata = {"discordant": ([q for q in sample if q in discordant], len(discordant))}
    pop = Counter(qtype(q) for q in test if q not in discordant)
    for t, n in pop.items():
        strata[t] = ([q for q in sample if q not in discordant and qtype(q) == t], n)
    total = sum(n for _, n in strata.values())
    assert total == len(test) == 371

    def weighted_pairs(st):
        pairs, w = [], []
        for qs, n in st.values():
            for q in qs:
                for c in (B, C):
                    pairs.append((full1[code[(q, c)]], auto[(q, c)][1]))
                    w.append(n / (2 * len(qs)))
        return pairs, w

    def c_minus_b(st):
        return sum(n * sum(fc1[code[(q, C)]] - fc1[code[(q, B)]] for q in qs) / len(qs) for qs, n in st.values()) / total

    def resample(st, rng):
        return {k: ([rng.choice(qs) for _ in qs], n) for k, (qs, n) in st.items()}

    po, k = kappa(*weighted_pairs(strata))
    rng = random.Random(42)
    boot = sorted(kappa(*weighted_pairs(resample(strata, rng)))[1] for _ in range(N_BOOT))
    print(f"Human vs judge, full correctness (weighted): agreement {100*po:.1f}%, kappa {k:.2f} "
          f"[{boot[int(.025*N_BOOT)]:.2f}, {boot[int(.975*N_BOOT)]:.2f}]")

    pairs = [(full1[a], auto[(key[a]['question_id'], key[a]['cond'])][1]) for a in key]
    dis = Counter(p for p in pairs if p[0] != p[1])
    print(f"Disagreements (unweighted): {sum(dis.values())}, judge stricter in {dis[(True, False)]}")
    for label, sel in [("discordant questions", lambda a: key[a]["question_id"] in discordant),
                       ("C citing graph labels", lambda a: key[a]["cond"] == C and key[a]["justification_cites_graph"] == "1"),
                       ("C not citing graph labels", lambda a: key[a]["cond"] == C and key[a]["justification_cites_graph"] == "0"),
                       ("B answers", lambda a: key[a]["cond"] == B)]:
        sub = [a for a in key if sel(a)]
        print(f"  kappa, {label} (n={len(sub)}): {kappa([(full1[a], auto[(key[a]['question_id'], key[a]['cond'])][1]) for a in sub])[1]:.2f}")

    est = c_minus_b(strata)
    rng = random.Random(42)
    boot = sorted(c_minus_b(resample(strata, rng)) for _ in range(N_BOOT))
    print(f"Matched C - B under human grades (weighted): {100*est:+.2f} pp "
          f"[{100*boot[int(.025*N_BOOT)]:.2f}, {100*boot[int(.975*N_BOOT)]:.2f}]")

    # Inter-rater (second author on 30 answers)
    rows2 = read(HV / "grades_second_author.csv")
    _, full2 = answer_grades(rows2)
    g1 = {(r["answer_code"], r["fact_id"]): int(r["covered"]) for r in read(HV / "grades_first_author.csv")}
    cov = [(int(r["covered"]), g1[(r["answer_code"], r["fact_id"])]) for r in rows2]
    po2, k2 = kappa([(full2[a], full1[a]) for a in full2])
    lenient = sum(1 for a, b in cov if a == 1 and b == 0)
    stricter = sum(1 for a, b in cov if a == 0 and b == 1)
    print(f"Inter-rater, full correctness (n={len(full2)}): agreement {100*po2:.1f}%, kappa {k2:.2f}; "
          f"fact-level covered kappa {kappa(cov)[1]:.2f}; second author more lenient on {lenient}, stricter on {stricter}")

    # Triple audit
    tri = read(HV / "triple_audit.csv")
    by = defaultdict(list)
    for r in tri:
        by[r["provenance_stratum"]].append(r)
    size = {s: int(v[0]["stratum_size_unique"]) for s, v in by.items()}
    tot = sum(size.values())

    def share(f, groups):
        return sum(size[s] * sum(f(r) for r in v) / len(v) for s, v in groups.items()) / tot

    rng = random.Random(42)
    for label, f in [("faithful (yes)", lambda r: r["faithful_to_source"] == "yes"),
                     ("faithful (yes or partly)", lambda r: r["faithful_to_source"] in ("yes", "partly")),
                     ("needed for question", lambda r: r["useful_for_question"] == "needed"),
                     ("irrelevant to question", lambda r: r["useful_for_question"] == "irrelevant")]:
        boot = sorted(share(f, {s: [rng.choice(v) for _ in v] for s, v in by.items()}) for _ in range(N_BOOT))
        print(f"Triples {label} (weighted): {100*share(f, by):.1f}% "
              f"[{100*boot[int(.025*N_BOOT)]:.1f}, {100*boot[int(.975*N_BOOT)]:.1f}]")


if __name__ == "__main__":
    main()
