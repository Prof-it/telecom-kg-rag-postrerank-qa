"""Numerical routines projected unchanged from the frozen retrospective analysis."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy import optimize, stats


BASE = "B:-:-"


PRIMARY = "C:t10-h1-g20:matched"


TYPES = ("procedure-condition", "single-passage", "multi-evidence", "table-parameter")


def read_json(path: Path):
    return json.loads(path.read_text())


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def bootstrap_ci(values: np.ndarray, seed: int, resamples: int = 10000) -> tuple[float, float]:
    if not len(values):
        raise ValueError("Cannot bootstrap an empty sample")
    rng = np.random.default_rng(seed)
    means = values[rng.integers(0, len(values), (resamples, len(values)))].mean(axis=1)
    return tuple(float(x) for x in np.percentile(means, [2.5, 97.5]))


def tost(values: np.ndarray, margin: float) -> dict:
    if len(values) < 2 or margin <= 0:
        raise ValueError("TOST requires at least two pairs and a positive margin")
    mean = float(values.mean())
    se = float(values.std(ddof=1) / np.sqrt(len(values)))
    if se == 0:
        lower_p = 0.0 if mean > -margin else 1.0
        upper_p = 0.0 if mean < margin else 1.0
        low = high = mean
    else:
        lower_p = float(stats.t.sf((mean + margin) / se, len(values) - 1))
        upper_p = float(stats.t.cdf((mean - margin) / se, len(values) - 1))
        width = float(stats.t.ppf(.95, len(values) - 1)) * se
        low, high = mean - width, mean + width
    return {"margin_pp": margin * 100, "n": len(values), "mean_difference_pp": mean * 100,
            "ci90_low_pp": low * 100, "ci90_high_pp": high * 100,
            "p_lower": lower_p, "p_upper": upper_p, "tost_p": max(lower_p, upper_p),
            "equivalent_at_this_sensitivity_margin": max(lower_p, upper_p) < .05,
            "status": "post_hoc_sensitivity_only_no_approved_margin"}


def mean_mde(sd: float, n: int, alpha: float, power: float) -> float:
    if sd <= 0 or n < 2 or not 0 < alpha < power < 1:
        raise ValueError("MDE requires positive SD, n >= 2 and 0 < alpha < power < 1")
    critical = stats.t.ppf(1 - alpha / 2, n - 1)

    def achieved(effect):
        nc = np.sqrt(n) * effect / sd
        return stats.nct.sf(critical, n - 1, nc) + stats.nct.sf(critical, n - 1, -nc)

    upper = (critical + stats.norm.ppf(power) + 2) * sd / np.sqrt(n)
    return float(optimize.brentq(lambda effect: achieved(effect) - power, 0, upper))


def quality_reports(items: dict, grades: dict, conditions: list[str], qids: list[str]) -> tuple[list, list, list]:
    quality, comparisons, overall = [], [], []
    for group in ("all", *TYPES):
        ids = sorted(q for q in qids if group == "all" or items[q]["question_type"] == group)
        baseline = np.array([float(grades[q, BASE, 0]["fact_coverage"]) for q in ids])
        for condition in conditions:
            values = np.array([float(grades[q, condition, 0]["fact_coverage"]) for q in ids])
            quality.append({
                "question_type": group, "condition": condition, "n": len(ids),
                "fact_coverage_pct": float(values.mean() * 100),
                "fully_correct_pct": 100 * sum(grades[q, condition, 0]["fully_correct"] == "True"
                                               for q in ids) / len(ids),
                "analysis_status": "historical_overall" if group == "all" else "exploratory",
            })
            if condition != BASE:
                differences = values - baseline
                lo, hi = bootstrap_ci(differences, 42)
                row = {"question_type": group, "condition_minus_B": condition, "n": len(ids),
                       "mean_difference_pp": float(differences.mean() * 100),
                       "ci95_low_pp": lo * 100, "ci95_high_pp": hi * 100,
                       "analysis_status": "historical_overall" if group == "all" else "exploratory",
                       "interval_multiplicity": "unadjusted_descriptive"}
                (overall if group == "all" else comparisons).append(row)
    return quality, comparisons, overall
