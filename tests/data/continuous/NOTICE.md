# NumPy PCG64 known-answer vectors

DLV-08/09/10, CF01/CF02. These two unchanged public files are from NumPy
v2.3.5, `numpy/random/tests/data/pcg64-testset-{1,2}.csv`:

- https://github.com/numpy/numpy/blob/v2.3.5/numpy/random/tests/data/pcg64-testset-1.csv
- https://github.com/numpy/numpy/blob/v2.3.5/numpy/random/tests/data/pcg64-testset-2.csv

SHA256: `c41d340e99271944d30b10ebf4be9a368f47b3eb1fcc431b5124b8b75d534df1`
and `3537734cabc6d94eff5b253f228414b4ccd4de412f0c7dfd0a09d1e95ce14e4c`.
Each fixes 1,000 raw words and a public seed. This is independently fixed
expected data, not generated golden output from Crucis. Full 20,000-word replay
still trusts the pinned NumPy implementation. No NumPy source is executed from
these files. The original license is retained in `LICENSE.txt` here.
