# Study source and observation support

DLV-08 / DLV-09 / DLV-10; ST03–ST05. The accepted study integration adds a
simulator-only AVICI-derived profile and explicitly stipulated frontier models.
Core uniform-source interval certificates remain separate and unchanged.

The isolated AVICI component retains selected upstream bodies from
40fb30de976b4264627b3c32996e4d059130aa4e (MIT).
Four upstream docstring lines encode their trailing spaces as string escapes;
the entire parsed module and docstring values are unchanged. Source bytes and
their new digest remain explicit rather than silently reusing the earlier pin.
Its qualification environment uses NumPy 1.26.4, python-igraph 0.11.9 and
texttable 1.7.3. It does not include
AVICI inference/training or establish full upstream Python 3.12 support.
The observer captures actual functions, graph and disturbances without drawing
extra randomness. Observed/unobserved fixture runs must agree in values, graph
and final RNG state. Separate numerical replay checks emitted binary64 values.
Neither test proves ideal Gaussian draws or causal correctness of a discovery.

Captured graph labels are not automatically active function dependencies.
The independent functional reference checks nonzero masked linear coefficients
and combines identical/opposite RFF frequency/phase atoms exactly as rational
binary64 parameters. For a fixed frequency, distinct rational phases cannot
cancel with nonzero rational coefficients: write the phase factors as powers
of exp(i*d) for a nonzero rational common divisor d, then apply the
[Hermite–Lindemann theorem](https://isa-afp.org/entries/Hermite_Lindemann.html).
Distinct frequencies are independent as functions on the real domain. This
establishes the active ideal-function arguments under the captured parameter
interpretation. It does not establish noise independence, the PRNG's ideal law,
finite-sample identification, or the auditor's access to those parameters at a
Native evidence cutoff. Cancellation controls prevent an inactive declared edge
from receiving an unsupported causal-reference qualification.

`oracles.py` separately derives exact Gaussian covariance countermodels. The
faithful latent/no-selection class and an explicitly unfaithful cancellation
model have different admissibility. No generating MAG is relabeled as an
identified PAG. Known positive observation laws can rescue population moments;
unknown-law finite completions preserve ambiguity. A known proxy error variance
can rescue covariance without identifying causal orientation. Selection produces
a non-Gaussian law; moment equality alone is not distributional equivalence.
Temporal/equilibrium questions require their own reference interpretation.

Views retain original row identities and variable mappings, validity masks and
measurement targets. Masked cells are omitted from Native CSV and replaced only
by an explicitly invalid placeholder in the binary carrier. Selected short supply
holds; there is no top-up. All projections require independent applicability
qualification before a measurement, beyond these numerical integrity tests.

Measured source values retain their released numerical representation. In
particular, the command 2.56 V and a released value 2.559999942779541 are distinct
recorded roles. A transition selector accepts an explicitly bound released
voltage pair, with exact equality and expected regime counts; it introduces no
epsilon or changed scientific target. The projection contract and qualification
must justify that encoding. Fixed settings, controller metadata, counters and
time order remain evidence, not automatically features or proof of stationarity.

Focused acceptance: `test_audit_q1_study_sources.py`,
`test_audit_q1_study_references.py`, `test_audit_q1_study_projections.py`.
Optional source qualification is separately run in the pinned simulator
environment; ordinary package conformance may skip it when igraph is absent.
These are known public fixtures, not assigned prospective study inputs.

The source factory installs an explicit Realizer into the existing S3 InputDriver.
Construction and pure validation do not read the seed owner. Method entry uses
the injected seed-access capability only after S3's specification/randomness,
scientific-materialization and effect-boundary checks. Exact source-profile bytes
must be among the declared inputs. Main shapes are whitelisted separately from
the at-most-24-row fixture profile. Main worker results omit fixture seed literals
and final RNG state. Capture/audience and seed-owner qualifications are supplied
separately; a callback or profile label alone never proves those guarantees.
