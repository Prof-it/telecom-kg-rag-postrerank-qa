# Analysis scripts

Offline scripts that regenerate the result tables from the frozen outputs.
They make no network, model, retrieval or judging calls.

List each script with its inputs, outputs and the exact command, e.g.:

| Script | Regenerates |
|---|---|
| `paper_followup_audit.py` | delivery, question-type, MDE, TOST and cost tables |
| `audit_delivered_clause_provenance.py` | delivered-clause provenance audit |

Paths must be given as arguments or relative to the repository root, never hard-coded.
