# Is Post-Rerank Knowledge-Graph Evidence Worth Its Cost? A Budget-Matched Study on 3GPP Release 19 Question Answering

Reproducibility artifacts for the paper *Is Post-Rerank Knowledge-Graph Evidence Worth Its Cost? A Budget-Matched Study on 3GPP Release 19 Question Answering* (submitted to IEEE ICMLCN 2027, Paris).

The paper evaluates whether source-linked knowledge-graph (KG) evidence, added **after** a fixed cross-encoder passage reranker, improves free-form question answering over 3GPP Release 19 specifications enough to justify its additional token, latency and construction cost. Thirteen conditions compare closed-book answering, dense retrieval, reranked retrieval, post-rerank graph augmentation (matched-budget and overhead), joint passage/graph reranking, and random and unfiltered graph controls.

This repository is a sanitized publication package: structural benchmark annotations, numeric scores, frozen result tables, the runtime pipeline and an offline script that reproduces every paper table. It contains **no 3GPP specification text and no natural-language question, answer, fact or rubric text** (see [Reproducibility and Data Scope](#contents-and-scope) and [Data Sources](#data-sources)).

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

All results are bounded to this benchmark, graph, generator and packing policy.

## Reproduce the paper tables without API calls

Use Python 3.11 or later:

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-analysis.txt
python analysis/reproduce_tables.py --output reproduced
```

Choose a new output directory on each run. The command verifies released input
hashes, checks all 4,823 numeric score rows, recomputes question-type and overall
fact-coverage contrasts with 10,000 paired bootstrap resamples (seed 42),
recomputes paired-t TOST and MDE, reconciles every audited occurrence, and
recalculates construction cost/amortisation. It emits six LaTeX table
fragments and a verification report. Copy the fragments into the paper's
`tables/` directory. The qualitative condition table is in the paper source.

No model, corpus, graph, network access or API key is needed for this command.
The analysis uses the same saved numerical routines as the retrospective audit.
Original Holm/Wilcoxon contrasts, graph coverage and cache-aware query costs
are provided as frozen compact tables; raw grading, billing and source recovery
are **not independently reproducible** from this deliberately restricted package.

## Human validation (judge and triple audit)

```bash
python analysis/human_validation.py
```

Recomputes every number of the paper's "Human Validation" subsection from
`results/human_validation/` (standard library only, about 3 s):

* `answer_key.csv`: blinded answer codes mapped to question, condition, sampling
  tier, second-rater flag and whether the justification cites graph labels.
* `grades_first_author.csv`: 240 blinded answers (348 fact judgements) from B and
  matched C, graded by hand against the fact rubrics.
* `grades_second_author.csv`: an independent second rating of 30 of these answers.
* `triple_audit.csv`: 100 delivered triple-source pairs, stratified by provenance
  category, graded for faithfulness to the source passage and usefulness for the question.

The sample contains all 28 test questions on which the judge's full-correctness
verdicts for B and C differ, plus 92 random questions (23 per type); estimates are
weighted back to the 371 test questions. Only IDs and 0/1 grades are released;
graders' free-text comments are withheld because they can quote specification text.

## Figures

```bash
python analysis/make_figures.py --output figures
```

Draws the paper's two data figures from the released results:
`quality_cost.pdf` (fact coverage vs. observed generation cost, from
`results/summary_test-main.csv` and `results/cost_test-main.csv`) and
`triple_audit.pdf` (the manual triple audit, from
`results/human_validation/triple_audit.csv`). Fonts are embedded as TrueType,
as IEEE/EDAS require.

## Contents and scope

- `annotations/benchmark_structure.json`: all 466 IDs, question types,
  specification/version IDs, 624 fact IDs with AND/OR support groups,
  required-fact rubric structure, 675 evidence associations, clause/page/offset
  identifiers and source checksums. Review identities and local paths are removed.
- `annotations/split.json`: original 95/371 split and 31 known-exposed development
  IDs, with the original benchmark digest.
- `results/metrics_numeric.csv`: identifiers and numeric scores only, not raw
  answers, contexts, explanations or provider-call records.
- `results/offline/`: frozen compact retrospective statistics and construction
  accounting. The historical TOST status records the earlier sensitivity stage;
  the paper explicitly labels the subsequently selected +/-3 pp margin post hoc.
- `results/provenance/`: audited category/clauses and question-level denominators;
  no triple subject/predicate/object or supporting source quotes.
- `pipeline/`: 14 unchanged runtime modules for benchmark preparation, asset
  construction, generation, grading, statistics, cost and verification.
  `01_prepare_data.py` and `07_run_configs.py` are imported dependencies, not
  dispensable older experiments. `02_build_indexes.py` and `06_build_kg.py` are
  asset builders. The API smoke-check utility and regression tests are omitted
  from this execution-only distribution, not deleted from the source workspace.
- `analysis/reproduce_tables.py`: the offline entry point for the released data.
- `analysis/paper_followup_audit.py`: only the numerical constants and functions
  needed by table reproduction, projected unchanged from the original audit.
  Private-input audit entry points and their tests are not shipped.

**This is a structural annotation release, not the complete natural-language QA
benchmark.** Inspection found specification wording inside reference answers,
fact texts and rubric requirements, not just inside evidence fields. To avoid
publishing specification text, this export omits all natural-language question,
answer, fact/rubric and evidence content. A rights-reviewed question/answer
release is a separate approval decision. The structural data suffice to
reproduce the reported score tables, not to generate or independently regrade
answers.

Excluded: 3GPP specification files/text, corpus passages, indexes, KG/triples,
raw logs, source screenshots, reviewer identities, absolute local paths,
credentials, earlier Git history and personal/employer account identifiers.
Code references to expected private inputs are not copies of those inputs.
Original benchmark runtime modules are unchanged; the source-directory configuration is replaced by
`PRIVATE_SOURCE_DIRECTORY`. Running the full inference pipeline would require
rights-cleared private assets, credentials, dependencies and a new run directory;
it is not a replay available from this package.

## Benchmark execution with separately supplied private inputs

Table reproduction above is self-contained. Benchmark execution is not: the
structural annotations cannot replace the complete natural-language benchmark.
Supply the rights-cleared benchmark, prepared questions, corpus, indexes, graph,
original split/exposure metadata and a compatible private configuration yourself.
The retained source/asset builders also require source documents and model access.
Do not rebuild or write into the completed frozen experiment.

```bash
pip install -r pipeline/requirements.txt
export THESIS_CONFIG=private/run-config.yaml

# CLI/import checks only; no model requests or assets needed.
python pipeline/18_prepare_benchmark.py --help
python pipeline/19_run_benchmark.py --help
python pipeline/20_evaluate_benchmark.py --help
python pipeline/22_stats_benchmark.py --help
python pipeline/23_cost_benchmark.py --help
```

`private/run-config.yaml` is a user-supplied file, not included here. The historical
settings are recorded in `results/protocol_sanitized.json` under `config`; they are
not a directly executable YAML configuration. A new run needs its own work
directory and protocol. Changing paths/configuration changes the protocol ID;
do not relabel an old run or reuse its answer logs with an edited configuration.
The sanitized split is not a replacement for the private `split/FROZEN.json`.
The retained preparation reuse mode enforces prior exposure and may reject
preserving a test split from a completed run; do not bypass this check.

For a compatible, separately prepared run, the execution order is threshold
calibration (`19_run_benchmark.py --calibrate-threshold`), pilot generation
(`--plan pilot --limit 5`) and grading, development generation (`--plan dev-grid`)
and grading, development selection (`22_stats_benchmark.py --split dev --dev-select`),
then test generation (`19_run_benchmark.py --plan test-main`) and grading.
Generation, grading and graph extraction can incur charges and require
`OPENAI_API_KEY` for the recorded hosted-model settings.

Initialize the tokenizer on the main thread before parallel grading, as in the
original launcher. For example, after test generation:

```bash
python - <<'PY'
import runpy
import sys
sys.path.insert(0, "pipeline")
from common import load_config, tokenizer
tokenizer(load_config())
sys.argv = ["pipeline/20_evaluate_benchmark.py", "--split", "test"]
runpy.run_path(sys.argv[0], run_name="__main__")
PY
```

For pilot/development grading use the same wrapper with `--split dev --plan pilot`
or `--split dev --plan dev-grid`. After successful test grading, use
`22_stats_benchmark.py --split test`, then
`23_cost_benchmark.py --split test --plan test-main --pricing results/pricing_assumptions.yaml`.
`24_verify_benchmark.py` verifies the matching full run, not the compact released
tables. Nothing in this package claims to regenerate the withheld assets or
independently verify source-clause recovery from the public data.

## Interpretation

Default matched C delivered 1,966 occurrences to 362/371 questions. Exact
source-clause provenance was established for 592/1,966; verified reference-clause
overlap for 48/1,966; overlap is unknown for 1,374/1,966. Another 544/1,966
have verified provenance without exact overlap. The original metadata-based
count was 78. Unknown overlap is not irrelevance or lack of semantic support.

On 62 multi-evidence questions, B fact coverage was 46.42% and C 44.22%
(C-B -2.20 pp; exploratory unadjusted paired 95% CI [-7.80, 2.69]); both
were fully correct on 19/62. The 9/62 provenance-overlap result answers a
different question. At n=371, retrospective paired-t MDE is 3.66 pp at 80%
power/alpha 0.05. The exploratory post-hoc +/-3 pp TOST meets its criterion
(p=0.0207), not +/-2 pp; it is not general system equivalence.

Construction cost is a conditional USD 11.9424854 logged-token estimate, not
a bill or lower bound. Assuming one build reused for Q lifetime queries, its
contribution per 1,000 is `1000 * 11.9424854 / Q`. Missing failed-attempt
charges, proxy-token error, cache partitions and local/index costs remain
unknown. Research judging is separate from deployment query cost.

The result concerns this KG intervention under the tested matched-budget setup.
Assets were benchmark-informed (141 inserted evidence passages and development/
test-candidate graph scope). Independent human judge validation is absent.
B5/C5, a budget sweep, seeded repetitions and serial uncached latency were not run.

## Paper traceability

| Paper output | Released source |
| --- | --- |
| Benchmark table | `annotations/benchmark_structure.json`, `annotations/split.json` |
| Overall quality | `results/metrics_numeric.csv`, `results/summary_test-main.csv` |
| Primary contrast / TOST / MDE | `results/stats_contrasts.csv`, `results/offline/` |
| Delivery / provenance | `results/delivery_per_question.csv`, `results/provenance/` |
| Question types | `results/metrics_numeric.csv`, `results/offline/exploratory_type_contrasts.csv` |
| Cost / latency | `results/cost_test-main.csv`, `results/summary_test-main.csv`, `results/offline/construction_cost.json` |

Human scientific review, source-rights review, final author approval and
resource/permission declarations are still required before publication. No
statement about employer-resource use is certified by this package.

## Data Sources

The experiments used the following 3GPP Release 19 specifications (version 19.0.0): **38.104, 38.523-1 and 38.799**.

**No 3GPP specification text, corpus passages, retrieval indexes, KG triples or raw model logs are included in this repository.** 3GPP specifications are copyright of the 3GPP Organizational Partners and are available from the [3GPP archive](https://www.3gpp.org/ftp/Specs/archive/). See [NOTICE](NOTICE).

Related public resources: [TSpec-LLM](https://huggingface.co/datasets/rasoul-nikbakht/TSpec-LLM) and [TeleQnA](https://github.com/netop-team/TeleQnA).

## Licence

* Code (`pipeline/`, `analysis/`): [MIT](LICENSE)
* Structural annotations, numeric results and audit tables (`annotations/`, `results/`, `release_manifest.json`): [CC BY 4.0](LICENSE-DATA)
* 3GPP material: not covered by either licence; see [NOTICE](NOTICE)

If you use the annotations or the code, please cite the paper above.
