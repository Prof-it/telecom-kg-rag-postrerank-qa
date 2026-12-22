# Is Post-Rerank Knowledge-Graph Evidence Worth Its Cost? A Budget-Matched Study on 3GPP Release 19 Question Answering

Reproducibility artifacts for the paper *Is Post-Rerank Knowledge-Graph Evidence Worth Its Cost? A Budget-Matched Study on 3GPP Release 19 Question Answering* (submitted to IEEE ICMLCN 2027, Paris).

The paper evaluates whether source-linked knowledge-graph (KG) evidence, added **after** a fixed cross-encoder passage reranker, improves free-form question answering over 3GPP Release 19 specifications enough to justify its additional token, latency and construction cost. Thirteen conditions compare closed-book answering, dense retrieval, reranked retrieval, post-rerank graph augmentation (matched-budget and overhead), joint passage/graph reranking, and random and unfiltered graph controls.

This repository contains the benchmark annotations, the evaluation code and the frozen result tables. It does not contain 3GPP specification text (see [Data Sources](#data-sources)).

## Publication

**Sudalai, R. K. and Lu, T. (2027).** *Is Post-Rerank Knowledge-Graph Evidence Worth Its Cost? A Budget-Matched Study on 3GPP Release 19 Question Answering.* Submitted to the IEEE International Conference on Machine Learning for Communication and Networking (ICMLCN 2027), Paris, France, 14–16 June 2027.

```bibtex
@unpublished{sudalai_lu_2027_postrerank_kg,
  author = {Sudalai, Rajabhupati Kuthalingam and Lu, Tianxiang},
  title  = {Is Post-Rerank Knowledge-Graph Evidence Worth Its Cost? A Budget-Matched Study on {3GPP} Release 19 Question Answering},
  note   = {Submitted to IEEE ICMLCN 2027, Paris, France},
  year   = {2027}
}
```

The work is based on the M.Sc. Artificial Intelligence thesis of Rajabhupati Kuthalingam Sudalai at IU International University of Applied Sciences, supervised by Dr. Tianxiang Lu.

## Key Results

On 371 frozen test questions (fact coverage graded by an automated rubric judge):

* Matched-budget post-rerank KG augmentation changed mean fact coverage by **−0.33 pp** versus the reranked passage-only baseline (95% paired bootstrap CI −2.86 to 2.20 pp). A post-hoc TOST with a ±3 pp margin is satisfied; the margin was set after the results were known.
* Generation cost rose from **US$17.06 to US$22.51 per 1,000 questions** (about +32%).
* Graph statements reached **97.6%** of test questions, but an offline provenance audit verified overlap with a reference clause for only **2.4%** of the delivered statements.

All results are bounded to this benchmark, graph, generator and packing policy. See the paper's limitations section.

## What's Inside

```text
data/benchmark/   Benchmark annotations: questions, reference answers, required facts,
                  rubrics, evidence provenance metadata and the frozen 95/371 split
results/tables/   Frozen result tables (quality by condition and question type,
                  paired contrasts, equivalence tests, delivery, cost)
results/audits/   Delivered-clause provenance audit and integrity manifests
scripts/          Offline analysis scripts that regenerate the tables from saved outputs
paper/figures/    Figures used in the paper
```

## Quickstart

### 1. Create the environment

From inside this folder.

Linux / macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

### 2. Regenerate the tables

The offline scripts read the frozen outputs and make no model, retrieval or API calls. Exact commands are listed in [`scripts/README.md`](scripts/README.md).

## Reproducibility and Data Scope

* The frozen experiment is identified by its protocol ID and the SHA-256 checksums recorded in `results/audits/`. Rebuilding approximate assets is a new experiment, not a reproduction of the frozen run.
* The benchmark questions were human-approved. Generated answers, automated grades and KG triples were **not** independently human-validated.
* The corpus used in the experiment contained 141 inserted benchmark-evidence passages, and KG extraction was scoped to development/test retrieval candidates. Both are disclosed in the paper as limitations.
* Model identifiers are recorded configuration strings, not guarantees of immutable provider snapshots.

## Data Sources

The experiments used the following 3GPP Release 19 specifications (version 19.0.0): **38.104, 38.523-1 and 38.799**.

**No 3GPP specification text, corpus passages, retrieval indexes, KG triples or raw model logs are included in this repository.** 3GPP specifications are copyright of the 3GPP Organizational Partners and are available from the [3GPP archive](https://www.3gpp.org/ftp/Specs/archive/). See [NOTICE](NOTICE).

Related public resources used for context: [TSpec-LLM](https://huggingface.co/datasets/rasoul-nikbakht/TSpec-LLM) and [TeleQnA](https://github.com/netop-team/TeleQnA).

## Licence

* Code (`scripts/`): [MIT](LICENSE)
* Benchmark annotations, result tables and figures (`data/`, `results/`, `paper/figures/`): [CC BY 4.0](LICENSE-DATA)
* 3GPP material: not covered by either licence; see [NOTICE](NOTICE)

If you use the benchmark or the code, please cite the paper above.
