# Crucis: Causal Discovery Auditing

Crucis is an independent framework for auditing causal discovery systems and
their claims. It preserves native evidence and declared uncertainty, supports
controlled comparisons, and produces traceable findings and reports.

The framework, its evaluation suite and its paper share the Crucis identity,
inspired by the *instantia crucis*: evidence that discriminates between competing
explanations. This repository is the extracted development version. Protocol,
implemented support and empirical coverage are versioned separately.

**Human and AI contributions.** Uzair Gheewala directed the research and design,
approved subsystem boundaries and implementation bundles, and retained scientific
and release decisions. AI assisted architecture, code, tests, debugging,
documentation and review. See [AI_USE.md](AI_USE.md) for important prompt
summaries, excerpts, testing and historical coverage limits.

## Q1 report and code: TA start here

**[Read the final report](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/report.pdf)** ·
**[Download matching Overleaf source](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/overleaf-source.zip)** ·
**[TA review guide](docs/TA_REVIEW_GUIDE.md)**

This is the single GitHub entry point. The [submission guide](docs/Q1_SUBMISSION.md)
gives the exact source pins and commands. The [result-by-result guide](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/TA_REVIEW_GUIDE.md)
maps each finding to its inputs, checker, expected output and limits.
The report's main text ends on page 12; references and appendices follow.

From fresh sibling clones, the short route is:

```sh
git clone https://github.com/crucis-lab/crucis.git
git clone https://github.com/uzairgheewala/cc-research.git
git clone https://github.com/uzairgheewala/causal-copilot-q1.git
cd crucis
git -C ../cc-research checkout --detach a825a9bca94112a44a9218627adee1397696ca4d
git -C ../causal-copilot-q1 checkout --detach 7873c78a213d6dfa7bec2f996a4f1cd19cd65105
python -m pip install .
python -B tools/verify_q1.py --out ../q1-verification.json
```

Use Python 3.11+. Expect `"status": "passed"` and **four checks**: research
calculations, PDF/source binding, companion reconstruction and companion tests.
Installation needs dependency access; the verifier itself makes no model calls,
installs or fresh native runs. Choose an unused receipt path. An extracted combined
ZIP supports the same verification without Git. See the guide for Windows short
paths and troubleshooting.

Crucis owns the reusable S1–S7 framework; cc-research owns the manuscript and
scientific records; the companion covers one historical retained-graph comparison.
Software conformance, disclosed-result reconstruction and original-source authority
are different checks. Restricted raw archives and fresh provider/native execution
remain separate prerequisites; [the reproduction matrix](docs/Q1_REPRODUCIBILITY.md)
states those gaps. The private research workbench is unnecessary.

## Install and inspect

```sh
git clone https://github.com/crucis-lab/crucis.git
cd crucis
python -m pip install .
python -m crucis_causal --help
python -m crucis_causal systems
python -m crucis_causal.connections --help
python -m crucis_causal.experiments --help
python -m crucis_causal.execution --help
python -m crucis_causal.measurement --help
python -m crucis_causal.finding --help
python -m crucis_causal.reporting --help
python -m crucis_causal.validation --help
```

Python 3.10 or newer, NumPy and jsonschema are required. Optional native PC/GES
execution uses `pip install '.[classical]'`. LLM execution retains the existing
explicit spending guards. Installation does not run an experiment.

Install from this checkout. The distribution is `crucis-causal`, the Python
namespace is `crucis_causal`, and the command is `crucis-causal`. No package-index
release has been published. Bare `pip install crucis` obtains an
[unrelated coding-agent project](https://pypi.org/project/crucis/).

## Execution and evidence lifecycle

The opt-in S3 layer provides durable execution accounts, admission and owner
controls, guarded native dispatch, capture and interaction, recovery and immutable
evidence publication. Its CLI inspects and plans from supplied bytes; live drivers,
authority and policy implementations are explicitly injected in Python. See the
[execution guide](crucis_causal/execution/README.md) for the four controlled
mechanism profiles and their scientific and operational limits. Those fixture
results do not establish universal native-system or causal-correctness coverage.

## Measurement

S4 binds a measurement question to specific output, reference and execution
evidence. Its CLI inspects snapshots and plans with explicitly supplied
dependencies and procedure declarations. Calculation, durable recording,
profile assessment and publication use the typed Python interfaces.
See the [S4 release review](crucis_causal/docs/s4/release-review-2026-11-05.md)
for the qualified procedures, recovery tests and limits.

## Findings

S5 binds an exact rule to a scoped evidence basis. It records applicability,
decision, registration and history as distinct claims. Its offline CLI inspects
snapshots and prepares metadata from explicitly supplied inputs. Scientific
qualification and durable effects use the typed Python interfaces.
See the [S5 methodology review](crucis_causal/docs/s5/release-review-2026-11-06.md).

## Reporting and certification

S6 selects scoped claims from pinned evidence, renders controlled Markdown
and exact JSON, and verifies each certificate check at its declared scope.
Its CLI inspects and verifies explicitly supplied local inputs. Active replay,
local publication, and current-selection observation use separate typed
Python interfaces and authority. See the
[S6 design review](crucis_causal/docs/subsystem6-final-design-review-2026-11-08.md)
for the qualified format and destination boundaries.

## Evidence and research

The package imports its own code. Historical research inputs are supplied
explicitly through `CRUCIS_DATA_ROOT`, pointing at an evidence tree containing
the relevant `datasets/`, `plans/`, `runs/` and `external/` files. This setting
selects data and recorded provenance; no code from that tree is imported.
Without the setting, relative evidence paths use the current working directory.
Do not infer scientific support from an installed adapter name alone.

The `cc-research` repository retains the paper, frozen study results and
interactive research presentation. Its November 6 checkpoint keeps its existing
number sources. `provenance/extraction.json` records every copied source hash,
including the research-derived helpers now owned under `crucis_causal/_support/`.
The four historical B5 modules remain in the research repository.

## Development

```sh
python -m pip install build "setuptools>=77" wheel
python -B tools/setup_repo.py
python -B tests/run_tests.py --out ../crucis-test-report.json
```

The full source suite builds an isolated wheel with `--no-isolation`, so its
declared build backend must also be installed in the test interpreter.
Data-dependent tests require the declared research evidence; a skip is not a
completed reproduction. The extraction verification receipt distinguishes
offline package tests, data-backed compatibility, and installed-wheel checks.

The current development gate records the actual standalone source identity and
test outcomes:

```sh
python -m crucis_causal.dev.gates standalone --out ../crucis-check
```

Prior research-layout gate implementations are retained as historical records
under `provenance/historical-gates/`. Their original bundle-acceptance claims
are not recreated by this development check. Use installed dependencies rather
than adding external source directories to the import path.

Read `AGENTS.md` for the automatic local milestone commit policy. The GitHub home
is [crucis-lab/crucis](https://github.com/crucis-lab/crucis). Hosting code does not
itself publish a package release or a benchmark result.
Run `python -B tools/setup_repo.py` when starting in a new clone; it installs
this repository's validation hook through local Git configuration.

## Publication and attribution

Original code and accompanying technical documentation are licensed under
[Apache-2.0](LICENSE), copyright 2026 Uzair Gheewala. Software citation is in
[CITATION.cff](CITATION.cff). Third-party source attribution and retained terms
are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

The unpublished extraction history was cleaned before its first push to exclude
eight correspondence/budget-planning files. An original-history backup is kept
outside this repository. [Publication provenance](provenance/publication.json)
records the commit mapping and the namespace move without altering captured
source hashes or frozen research results. Historical development notes retain
their original paths/commands; this README gives the current installation route.

GitHub source history contains development/design records as well as runtime
code and tests. Installed wheels exclude `crucis_causal/docs/`; source distributions
retain the S1/S2 technical JSON examples and S3 methodology index needed by tests, along
with test fixtures and tooling. Research datasets, recorded runs, sealed battery
seeds and credentials are not bundled. Excluded-data tests report explicit skips.

CI is configured to test Python 3.10/3.12 on Linux and 3.12 on Windows, build both
distribution formats, and inspect the installed wheel from an isolated working
directory. It preserves test/skip receipts. Each release needs its own exact-commit CI results; older checks do not
qualify a newer source tree. After the main-branch checks pass, CI publishes the
documentation site. It does not run paid model experiments or publish packages
to an index.

## Auditor validation

S7 checks Crucis against a fixed conformance roster for the legacy K10 and K12
routes and controlled S6 reporting. It separates independently qualified
expectations, actual candidate work, comparisons, and coverage. Its CLI
inspects the canonical wire and local references in explicitly supplied
snapshots. Use the typed Python interfaces for qualification, scoped local
work, recording, or handoff. See the
[S7 release review](crucis_causal/docs/s7/release-review-2026-11-10.md)
for the exercised cases and scope.
