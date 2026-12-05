# Q1 code submission: one entry point

Tickets: DLV-08, DLV-09, DLV-10. 4 December 2026.

Submit **https://github.com/crucis-lab/crucis** as the GitHub entry link.
Crucis owns the reusable causal-discovery auditing framework. Its Q1 application
and manuscript remain in cc-research; the companion packages one historical
retained-graph comparison. Do not treat them as interchangeable reproductions.

The exact source versions are in [the code manifest](../provenance/q1-code-release.json).
Use Python **3.11 or newer** for the combined Q1 route. The framework alone
supports the versions declared in `pyproject.toml`.

## Get the source and run the cost-free checks

Clone the three public repositories as siblings:

```sh
git clone https://github.com/crucis-lab/crucis.git
git clone https://github.com/uzairgheewala/cc-research.git
git clone https://github.com/uzairgheewala/causal-copilot-q1.git
cd crucis
python -m pip install .
```

Before verifying, check out the exact research and companion commits printed by
the following command. It does not change a checkout:

```sh
python -c "import json; d=json.load(open('provenance/q1-code-release.json')); print(json.dumps(d['sources'],indent=2))"
git -C ../cc-research checkout --detach RESEARCH_COMMIT_FROM_MANIFEST
git -C ../causal-copilot-q1 checkout --detach COMPANION_COMMIT_FROM_MANIFEST
python -B tools/verify_q1.py --out ../q1-verification.json
```

Replace the two explicit placeholders with the printed hashes. Do not check out
over your own modified source; use fresh clones. The verifier does not install
dependencies, clone repositories, reset work, launch an agent or contact a model.
It binds the framework itself as well as the research and companion snapshots,
rejects wrong commits or changed source, runs the fixed offline
commands, and creates a new receipt. Choose a new `--out` path for another run;
old receipts are never overwritten. Success prints `"status": "passed"` and
four completed checks (including the report/source binding). Inspect the receipt for each actual command and result.

If the repositories live elsewhere, supply `--research PATH --companion PATH`.
On Windows, extract/clone into a short path; if temporary paths are too long,
supply a short writable `--scratch-dir ../q1-scratch`.
NumPy installed with Crucis also supplies the companion's declared runtime.
The research calculation route itself uses only the Python standard library.

## Optional combined source ZIP

The successful exact-commit Actions run includes a `q1-code-and-verification`
artifact containing `Crucis-Q1-Final-Code.zip` and its verification receipt.
It holds separately named framework/research/companion snapshots and a root
manifest with commit and member hashes, without Git objects or private workspace
files. The ZIP includes the final PDF, matching editable source, calculation inputs and exact author-upload inputs in the research release folder.
To create the same kind of snapshot locally from clean pinned checkouts, before
running commands that write derived outputs:

```sh
python -B tools/package_q1.py --out ../Crucis-Q1-Final-Code.zip
```

For an extracted combined ZIP, use its existing folders rather than cloning:

```sh
python -m pip install ./crucis
python -B crucis/tools/verify_q1.py --out q1-verification.json
```

The verifier checks snapshot member hashes against the root `MANIFEST.json`
when Git metadata is absent. Commands run in fresh snapshots containing only
committed or manifest-bound files; extra local modules are not executed. Obtain the archive from the exact-commit CI run and
check its published ZIP digest before trusting that manifest. Member hashes
establish integrity, not original scientific authority. Timeout receipts retain
the attempted command and partial output; they cannot appear as successful work.

## Where to look

| Purpose | Source |
|---|---|
| Implemented framework and scope | Root README; `crucis_causal/connections`, `experiments`, `execution`, `measurement`, `finding`, `reporting`, `validation`; their versioned design/release notes. |
| Final-report calculations and result map | Pinned cc-research `docs/Q1_CODE_RELEASE.md` and `docs/paper/final/RECONSTRUCTION.md`. |
| Exact result records | Pinned research `cohort.json`, `transitions.json`, `suffixes.json`, `diagnostics.json`, `completion-evidence.json`, `qualification-results.json` and numeric boundary objects. |
| Historical retained-graph original/refinement comparison | Companion README, `run.py reproduce`, retained reduced graphs and dataset/reference cards. |
| Source/data terms and human/AI contributions | Each repository's notices, data provenance and `AI_USE.md`; framework Apache terms do not automatically license research data. |
| What cannot be inferred from a pass | [Reproduction levels and access limits](Q1_REPRODUCIBILITY.md). |

## Inspect and develop the framework

```sh
python -m crucis_causal --help
python -m crucis_causal systems
python -m pip install build "setuptools>=77" wheel
python -B tests/run_tests.py --out ../framework-tests.json
```

The last command runs software tests, including owned synthetic process/transport
fixtures, and records failures and missing optional/data-dependent checks. It is
not a new scientific campaign. Full CI also builds the sdist and wheel and checks
the installed package away from the source checkout. The additional build tools
are needed by those source tests, rather than by the short Q1 verification route.
A registered system or a
passing schema is not proof of complete native-system support.

## Final report and submission state

The [current PDF](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/report.pdf) and [matching source ZIP](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/overleaf-source.zip)
are bound by the research release manifest and this framework's source pin.
The exact author uploads are archived separately; integration corrections are recorded.
The [TA guide](TA_REVIEW_GUIDE.md) points to the result map and reproducibility tiers.
This publication does not establish Gradescope or conference submission, original-source
authentication, unseen-workflow accuracy or independent human review.

The research workbench is private assistance tooling. It is not required by any
public verification command and is excluded from this submission.
