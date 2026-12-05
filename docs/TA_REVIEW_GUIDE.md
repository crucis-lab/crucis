# TA guide: reviewing and reproducing Q1

Tickets: DLV-08, DLV-09, DLV-10, DLV-11.

1. [Read the final report](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/report.pdf). It is distinct from the historical checkpoint and author-upload archive.
2. [Run the short route](Q1_SUBMISSION.md): `python -B tools/verify_q1.py --out ../q1-verification.json` after installing this source and obtaining the pinned sibling snapshots. Expect four successful checks; inspect their actual command/output in that receipt.
3. [Pick any result in the detailed result map](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/TA_REVIEW_GUIDE.md). It links section/appendix, JSON inputs, focused commands, expected denominators and interpretation limits. All final-report calculation scripts use Python 3.11+ standard library; the companion needs NumPy.
4. [Inspect the report/source manifest](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/manifest.json), [build receipt](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/build-receipt.json), [change account](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/editorial-changes.json) and [editable Overleaf ZIP](https://github.com/uzairgheewala/cc-research/blob/a825a9bca94112a44a9218627adee1397696ca4d/docs/paper/final/releases/final-2026-12-04/overleaf-source.zip). XeLaTeX is required only for rebuilding, not verification. The course style and bibliography are retained.
5. [Inspect framework implementation and scope](../README.md#execution-and-evidence-lifecycle). S1–S7 design/release notes live under `crucis_causal/docs/`; fixture support is not universal scientific validity.
6. [Read the reproduction/access matrix](Q1_REPRODUCIBILITY.md) and [AI contribution statement](../AI_USE.md). Raw provider archives, missing historical captures and native reruns have explicit additional prerequisites.

## What a successful receipt establishes

- Exact framework identity, pinned research/companion commits and unchanged tracked inputs, or equivalent member hashes in an extracted combined ZIP.
- Recomputed disclosed cohort bounds, transitions, saved matrix/control comparisons, auditor test counts and retained adverse outcomes.
- PDF/source/manifest correspondence, including recorded settings for the final 40-reply diagnostic.
- Recomputed historical companion original/refinement comparison and its tests, not the whole paper or bootstrap attribution.

It does not authenticate the original captures, certify every premise, perform a
fresh LLM or solver campaign, prove a repair beats suppression, or establish human
validation. Both auditor/ledger errors and missing outcomes remain in the report.

## If something fails

Use fresh clones and the exact manifest pins; do not reset your own modified work.
For wrong-revision errors read `provenance/q1-code-release.json`. For an existing
receipt choose a new output filename. For Windows long paths use a short checkout
and `--scratch-dir PATH`. A missing optional dataset/test is a skip, not a successful
reproduction. Preserve a failed receipt and inspect the named command before retrying.

The full framework suite is deliberately separate from the quick report route:
install `build`, `setuptools>=77` and `wheel`, then run
`python -B tests/run_tests.py --out ../framework-tests.json`. It includes bounded
process/transport and isolated package tests and can take substantially longer.
