# S7 bounded serialization

DLV-08, DLV-09, DLV-10. 10 November 2026. Candidate wire design based on
[the evidence role contract](subsystem7-evidence-roles-cardinality-design-2026-11-09.md)
and [the four profile packages](subsystem7-support-profiles-worked-packages-design-2026-11-09.md).
These forms describe the first fixed conformance suite. The worked
examples are hypothetical. They carry no execution or qualification receipts.

## Envelope and primitive forms

The envelope has exactly `format`, `account_id`, `snapshot_id`,
`audience`, `root`, `records`, and `dependencies`. Its format is
`{"name":"s7.validation_package","version":"0.1.0-proposal.1"}`.
A snapshot has one audience, given by an exact typed reference. Its root
is one whole local `s7.account` with the same account ID. A snapshot
identity binds one immutable byte sequence in the supplied closure. An
account can have multiple snapshots. Neither ID supplies access or current
status. Each record has exactly `id`, `kind`, `contract`, and `payload`.
The contract is `{name,version}`. For S7 records its name equals the kind
and its version equals the envelope version.

Use [S6's canonical JSON byte rules](subsystem6-bounded-serialization-design-2026-11-08.md).
Encode strict UTF-8 with sorted object keys in Unicode scalar order,
compact separators, standard JSON escapes and unescaped non-ASCII
scalars. Reject a BOM, surrounding whitespace, trailing newline, duplicate
keys, unpaired surrogates, `null`, and bare JSON numbers. Canonical bytes
must re-encode exactly. Sort records by ID and keyed collections by
`key`. Sort sets by canonical element bytes. Reject duplicate IDs, keys
and set members. Preserve declared sequence order, including the order
of any typed locator keys in an upstream S6 artifact. New IDs and keys
match `[a-z][a-z0-9._-]{0,127}`. Contract names and versions are nonempty
ASCII tokens matching `[A-Za-z0-9][A-Za-z0-9._+-]{0,127}`. Upstream IDs
retain the pinned reader's grammar and the S7 string ceiling.

Integers use `{"number_kind":"int","text":"9"}`. Rationals use
`{"number_kind":"rational","numerator":"-1","denominator":"5"}`. Decimal
strings have no plus sign, leading zeros, or minus zero. Rationals are
reduced with positive denominator and zero is `0/1`. Lengths and
indices use unsigned decimal strings. Booleans are JSON booleans. A
frontier is a set of keyed source positions or scoped gaps. Use
`{"boundary_kind":"source_position","position":Ref}` or
`{"boundary_kind":"observed_time","utc":"2026-11-10T20:00:00Z","basis":Ref}`.
A time observation has a UTC timestamp to whole seconds and a named
evidentiary basis. Finer ordering uses the exact source position. Neither
form upgrades a clock reading into proof of exposure or causation.

## Reference forms

| Form | Exact fields |
| --- | --- |
| Local | `ref_kind:"local"`, `target_id`, `expected_contract`, and optional `selector` in a role admitting selection. |
| External | `ref_kind:"external"`, `dependency_key`, `target_id`, `expected_contract`, and optional role-approved `selector`. |
| Dependency descriptor | `key`, `package_id`, `format` (Contract), `pin` (whole byte pin). The qualified reader confirms the supplied package's identity and format. The same admitted format and package ID with different bytes is a conflict. |
| Member selector | `selector_kind:"member"`, `key`, `expected_member` (Contract). At most one selector per reference. The role names the admitted member kind. No arbitrary traversal. |
| Whole byte pin | `algorithm:"sha256"`, `value` (64 lowercase hexadecimal digits), `length` (unsigned decimal string). Hash the original bytes in the exact subject's byte domain. |
| Artifact | `ref_kind:"artifact"`, `artifact_record` (whole local or external Ref), `content_pin` (whole artifact byte pin). Extent or occurrence belongs in its typed selection account. A report occurrence uses an S6 map member and its upstream locator rules. |
| Definition | A Contract plus an exact admitted definition in `s7.definition_binding` when the pinned implementation does not already supply it. Resolve at most one definition per Contract in the admitted context. |

`Ref` below means a typed local or external reference. The record
role fixes the allowed kinds and versions. Authorize resolution against
the caller's supplied closure, match pins and type, then check selector,
meaning, audience, and scope. Pinned external packages keep their
original bytes, including the upstream meaning of a selected measurement,
verdict or occurrence. They can be unavailable. A declared but unsupplied
external package leaves its dependent roles unresolved. A nonexistent
local target, undeclared dependency, supplied wrong pin or malformed
selector is an error. Do not translate these errors into an evidence gap.
S7 proposes the member contract `s7.member.s6.map_realization` for a
keyed realization in the pinned `s6.presentation_map`. Its version is the
S7 selector version. It binds the exact map, artifact and plan using S6
semantics. It does not assume that the existing S6 reader already accepts
this selector. Other admitted upstream selectors keep their exact reader
contracts.

Proof edges are acyclic, including local proof edges. Navigation and
roster indexes can refer to entries without a required backlink. A
later snapshot can point to the predecessor's bytes. Earlier bytes do
not point to an as-yet unknown later snapshot or its receipt.

## Closed payload fields

Each row lists the exact payload keys. `?` allows omission only under
the relevant rule. Arrays are required where shown, even when the role
allows an empty array. Use the [role and cardinality contract](subsystem7-evidence-roles-cardinality-design-2026-11-09.md)
for the target type and count of each role. A repeated evidence role uses
`{key,evidence}` with one Slot. A required role needs its exact binding
or a Slot gap when the contract permits unresolved evidence.

| Kind | Payload keys |
| --- | --- |
| `s7.account` | `account_id`, `origin` (actor Ref), `entries[]` (nonempty keyed local `{key,ref}` index), `navigation[]` (Ref set) |
| `s7.definition_binding` | `definition_contract`, `definition` (Ref) |
| `s7.scope` | `scope_contract`, `subjects[]` (Ref set), `description` (authorized bounded text) |
| `s7.frontier` | `scope`, `sources[]` (keyed `{key,boundary}` or `{key,gap}`), `empty_basis?` (Ref, required for an established empty scope) |
| `s7.question` | `target` (Contract), `criterion` (DefinitionUse), `route` (Contract), `guarantee_scope`, `case_scope`, `parent?` (Ref for a question revision) |
| `s7.assigned_case` | `base`, `condition` (DefinitionUse), `assignment`, `reference`, `planned_visibility`, `randomization[]` (keyed evidence roles) |
| `s7.study_roster` | `study`, `scope`, `selection_policy` (Contract), `freeze_exposure`, `opportunities[]` (nonempty keyed `{key,ref}` to opportunities) |
| `s7.opportunity` | `question`, `assigned_case`, `role` (Code), `cluster`, `candidate`, `configuration`, `intended_route` (Contract), `expectation_policy` (Contract), `counterparts[]` (keyed case/cluster bindings under the matched roles) |
| `s7.capture` | `origin` (Slot), `frontier`, `scope`, `availability` (Slot), `artifacts[]` (Artifact set), `sources[]` (Ref set) |
| `s7.realization` | `assigned_case`, `scope`, `frontier`, `disposition` (Conclusion), `evidence[]` (keyed roles), `pairs[]` (keyed Pair) |
| `s7.evaluation` | `opportunity`, `candidate`, `configuration`, `observed_route` (Contract), `occurrence`, `frontier`, `realization?` (Ref, required when a realized basis is claimed), `evidence[]` (keyed roles) |
| `s7.expectation` | `question`, `basis_scope`, `method` (DefinitionUse), `independence`, `response`, `frontier`, `basis[]` (nonempty keyed roles), `exposure?` (Ref, required for prospective or blinded claims) |
| `s7.assessment` | `opportunity`, `frontier`, `audience`, `adjudication` (Contract), `realization`, `applicability`, `expected` (Slot), `observed` (Slot), `evaluation?` (Ref), `comparison` (Conclusion), `coverage`, `profiles[]` (keyed `{key,ref}` to check results), `supporting[]` (Ref set), `revision?` |
| `s7.check` | `profile` (Contract), `scope`, `frontier`, `audience`, `method` (DefinitionUse), `criterion` (DefinitionUse), `inputs[]` (keyed evidence roles), `outcome` (Conclusion) |
| `s7.gate` | `criterion` (DefinitionUse), `roster`, `counting_policy` (Contract), `frontier`, `audience`, `rows[]` (keyed Slot), `disposition` (Conclusion) |

Unannotated subjects, scopes, accounts, observations and policies with
record identity are typed whole Refs unless the role permits selection.
`s7.assessment.realization` and `applicability` are Slots for the
applicable evidence. `coverage` binds the qualified contribution to
the relevant planned obligation and its counting unit. A selected
check result or observed response can use a typed member of the
appropriate record. A check cites its actual operands and method,
never its enclosing assessment or gate as proof. If a frozen scope
needs both directional and adjacency results, bind separate
measurements or an explicitly typed compound result.

## Tagged fields and missingness

These groups are closed. Names in the shapes below denote fields.
`Code` is an ASCII key from the admitted role or method. `DefinitionUse`
is `{contract,parameters}`. Parameter keys and values are fixed by that
exact contract. A parameterless definition uses `{}`. A new method
requires its own closed parameter grammar. It cannot acquire meaning
through a free-form parameter map.

| Group | Exact alternatives |
| --- | --- |
| Slot | `{state:"bound",ref}`; `{state:"gap",gap}`; `{state:"disputed",scope,alternatives}` with a set of at least two comparable refs. A bound ref identifies the intended target; resolution can still be unavailable. |
| Gap | `{reason,scope,basis}`. The basis is a Ref set and may be empty. Reasons are `unavailable`, `unassociated`, `uninspected`, `not_performed`, `inapplicable`, `unsupported`, `restricted`, `unresolved`, or `budget_exceeded`. Use `restricted` only if disclosure of the role is allowed. |
| Conclusion | `{state:"passed",code,basis}` or `{state:"failed",code,basis}`, with a nonempty checked Ref set; `{state:"unresolved",evidence}` with a gap or disputed Slot; `{state:"out_of_scope",code,basis}` with the declared exclusion basis. A realized-dose mismatch can be a failed construction and no observed auditor verdict. |
| Assignment and reference | Assignment is `{kind:"dose",value}` with one exact Number, or `{kind:"boundary",code}`. Reference is `{kind:"reference",ref}` or `{kind:"reference_free",basis}` where the criterion permits it. Case recipes give dose semantics. |
| Matched counterpart | `{key,case,cluster}` with exact assigned case and shared cluster refs. A roster resolves which planned occurrence used each case. This avoids required bidirectional proof links between matched opportunities. |
| Pair | `{key,input,output}`. `input` selects the exact input stage, and `output` is `{state:"available",ref}`, `{state:"withheld",receipts}` with a nonempty receipt Ref set, or `{state:"gap",gap}`. A withholding assertion also needs the profile's matching delivered scope and consumer binding. |
| Expected response | `{kind:"exact",value}`, `{kind:"allowed_set",values}` with a nonempty set, `{kind:"range",lower,upper,interval_contract}`, or `{kind:"hold",response,reason,criterion}`. Values use the question's closed value grammar. The first examples use Number, `{harm,repair}` of nonnegative integer Numbers, and source verdict codes admitted by the exact route. A range needs its interval semantics. The hold criterion is a Contract. |
| Assessment coverage | `{state:"countable",unit,basis}`, `{state:"unresolved",evidence}` with a gap or disputed Slot, or `{state:"excluded",reason,basis}`. `unit` is the roster's selected counting unit Ref. `basis` is a nonempty Ref set for an established disposition. The gate's policy determines what the row counts toward. |
| Revision | `{predecessor,change,basis}` with one exact predecessor Ref, `change` in `evidence_added`, `association`, `oracle_correction`, and a nonempty Ref set of changed evidence or qualified correction basis. An association revision supplies the replacement or gap in the affected slots. A rerun uses a different evaluation. |

The profile contract gives the `inputs` keys and admitted target roles
of each `s7.check`. The first profile checks use these closed key sets. The table's
rows correspond in order to `s7.profile.p.capture`,
`s7.profile.c.realization`, `s7.profile.c.delivery`,
`s7.profile.o.expectation`, `s7.profile.m.measurement`,
`s7.profile.d.verdict`, `s7.profile.r.fidelity`, and the exact
`s7.profile.r.integrity`, `s7.profile.r.lineage`, `s7.profile.r.replay`
or `s7.profile.r.delivery`. They all use the S7 proposal version.
Use one Slot per required key, with no duplicate keys. Plural input
roles use a typed upstream collection or a designated keyed group in
the pinned check definition. Required roles can be unresolved if the
record claims only an unresolved check.

| Check | Input keys |
| --- | --- |
| P capture | `capture` |
| C realization | `assignment`, `realization` |
| C delivery | `scope`, `receipts`, and `consumer` when scoped to an occurrence |
| O expectation | `expectation`, and `construction` when the question depends on dose or delivery |
| M measurement | `expectation`, `evaluation`, `result`, `eligibility` |
| D verdict | `expectation`, `evaluation`, `verdict`, `selection`, and `consumed_premises` for isolated application |
| R fidelity | `view`, `plan`, `representation`, `occurrence`, `expectation`, `observation` |
| R other assurance | `subject`, `observation`, plus `integrity_pin`, `lineage`, `replay` or `delivery` for the corresponding exact named check |

G uses `s7.gate`. Its rows have exactly `{key,evidence}`, one for each
in-scope obligation. The evidence is a selected assessment result or
a gap or dispute Slot. A row's passing claim needs actual supporting
evidence. Gate counts are derived from rows and policy. They do not
override a row's state. A gate can establish failure with unresolved
rows alongside it. An unresolved required row blocks a pass.

A planned opportunity with no attributable evaluation omits
`evaluation`. If its observed response is required, its `observed`
Slot still carries a gap. A known but unsupplied external target can
keep a `bound` Slot with its exact descriptor; the reader reports
unavailable resolution and blocks any comparison that needs it. An
outward projection has its own authorized scope, roots and dependency
inventory. Omit a protected role outside that scope, including from
descriptors, roster keys, diagnostics and derived counts. A narrower
attributed claim can bind its approved S6 statement. A missing required
public role instead has a gap in that public scope.

## Version rules and decoding limits

Match the exact envelope pair and each interpreted record, member,
profile and method contract. Unknown versions, fields, tags or method
parameters cannot take part in a typed conclusion. A bounded
preservation path may retain unrecognized bytes as opaque evidence.
A qualified conversion writes a new snapshot and records the original
byte pin, converter version, scope and limits. It does not reinterpret
historical bytes in place or upgrade earlier assurance. S4, S5, S6 and
legacy readers retain their own contracts. Imported legacy verdict
labels remain source labels; an adapter must establish any additional
semantic mapping explicitly.

| Resource | Candidate hard ceiling |
| --- | ---: |
| S7 snapshot bytes and structural depth | 524,288 bytes and 48 levels |
| Records per snapshot and entries per collection | 4,096 and 8,192 |
| UTF-8 bytes per string and digits per exact numeric component | 32,768 and 256 |
| References per snapshot and cumulative resolution or proof visits per request | 32,768 and 131,072 |
| External packages, dependency depth and cumulative external package bytes | 64, 16 levels, and 33,554,432 bytes |
| Artifact bytes per member and cumulative checked artifact bytes | 8,388,608 and 33,554,432 bytes |
| S6 JSON locator components and cumulative checked occurrences | 16 and 32,768 |
| Digits per exact arithmetic intermediate and cumulative rational operations, where a comparison is authorized | 4,096 and 250,000 |

Apply stricter caller, carrier and upstream reader ceilings. Count
container nesting from the root as level one, and count dependency
depth in edges from the root package. Bound input bytes and lexical
nesting before unrestricted parsing. Check decimal length before
arithmetic. Charge repeated reference resolution, proof visits,
comparison work and bytes read against the request budget. Inspect
dependencies only from the supplied authorized closure. A gate that
exceeds its inspection budget can report an unresolved scope where
safe. Decoding performs no native replay, archive expansion, arbitrary
fetch or dynamic code execution.

Validate bounded syntax, canonical form and closed shapes, then
references and byte integrity, then scope, applicability and
authority, then any requested independent checks. A successful
decode is evidence of the format boundary. It does not establish a
verdict, private access or completion of an operation.

## Worked packages

The fragments below are formatted for reading. Their object keys,
tags and scalar representations show the intended wire values.
Labels such as `initial` and `private_text` group fragments in this
document. The hypothetical record IDs stand for the named package
members. Every external example assumes a descriptor in its
authorized envelope; the examples carry no fabricated digests or
execution receipts. Apply the canonical byte rules to complete
packages.

### A. Failed plant

The strong K12 opportunity binds the ten-flip assignment and the
realization that found nine harms and no repairs. The realization
conclusion uses the failed branch, while the assessment's observed
response is a gap. The assessment omits `evaluation`. The checked
dose counts are a typed result from the construction evidence and do
not occupy the candidate observation slot.

```json
{
  "realization": {
    "basis": [
      {
        "expected_contract": {
          "name": "s7.check",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "local",
        "target_id": "a.construction"
      }
    ],
    "code": "dose_mismatch",
    "state": "failed"
  },
  "realized_counts": {
    "harm": {
      "number_kind": "int",
      "text": "9"
    },
    "repair": {
      "number_kind": "int",
      "text": "0"
    }
  },
  "observed": {
    "gap": {
      "basis": [],
      "reason": "not_performed",
      "scope": {
        "expected_contract": {
          "name": "s7.scope",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "local",
        "target_id": "a.scope"
      }
    },
    "state": "gap"
  }
}
```

A separately planned nine-flip question can carry its own expectation,
evaluation and decision check. The gate counts the failed plant
against realization coverage. It credits no ten-flip detection or miss.

### B. Correct hold

The first four pair entries each select one input and one available
output. The fifth entry carries its input and a withheld output Slot
with a receipt. The receipt capture preserves the actual authoritative delivery evidence
in its sources. A capture by itself does not qualify the withholding. The delivered scope
and consumer binding are separate check inputs. The hold response and
four-pair F1 change have distinct typed values.

```json
{
  "withheld_output": {
    "state": "withheld",
    "receipts": [
      {
        "dependency_key": "b.delivery",
        "expected_contract": {
          "name": "s7.capture",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "external",
        "target_id": "b.withheld"
      }
    ]
  },
  "expected_hold": {
    "criterion": {
      "name": "legacy.k10",
      "version": "0.1.0-proposal.1"
    },
    "kind": "hold",
    "reason": "below_min_pairs",
    "response": "inconclusive"
  },
  "f1_change": {
    "denominator": "5",
    "number_kind": "rational",
    "numerator": "-1"
  }
}
```

An unsupplied `b.delivery` package can retain its declared pin and
external reference while leaving C delivery and the deliberate-hold D
comparison unresolved. A supplied package whose bytes fail its
descriptor pin is a reference error. M can still compare the four
scored rows using its own comparable evidence.

### C. Apparent false alarm and competing reassessments

The initial balanced panel keeps the exact independent expectation
and an unassociated summary. A later assessment links its predecessor
by external pin and can select one evaluation if the association
evidence binds the balanced `fires`. A sibling assessment can cite
the same predecessor and find a conflicting association. If the policy
cannot choose, the gate has one disputed Slot for the balanced-verdict
obligation, with both comparable assessments reachable.

```json
{
  "initial": {
    "expected": {
      "ref": {
        "expected_contract": {
          "name": "s7.expectation",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "local",
        "target_id": "c.oracle"
      },
      "state": "bound"
    },
    "observed": {
      "gap": {
        "basis": [
          {
            "expected_contract": {
              "name": "s7.capture",
              "version": "0.1.0-proposal.1"
            },
            "ref_kind": "local",
            "target_id": "c.summary"
          }
        ],
        "reason": "unassociated",
        "scope": {
          "expected_contract": {
            "name": "s7.scope",
            "version": "0.1.0-proposal.1"
          },
          "ref_kind": "local",
          "target_id": "c.scope"
        }
      },
      "state": "gap"
    }
  },
  "later": {
    "evaluation": {
      "expected_contract": {
        "name": "s7.evaluation",
        "version": "0.1.0-proposal.1"
      },
      "ref_kind": "local",
      "target_id": "c.balanced"
    },
    "revision": {
      "basis": [
        {
          "expected_contract": {
            "name": "s7.capture",
            "version": "0.1.0-proposal.1"
          },
          "ref_kind": "local",
          "target_id": "c.association"
        }
      ],
      "change": "association",
      "predecessor": {
        "dependency_key": "c.initial",
        "expected_contract": {
          "name": "s7.assessment",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "external",
        "target_id": "c.a1"
      }
    }
  },
  "gate_row": {
    "key": "balanced-verdict",
    "evidence": {
      "alternatives": [
        {
          "dependency_key": "c.branch.a",
          "expected_contract": {
            "name": "s7.assessment",
            "version": "0.1.0-proposal.1"
          },
          "ref_kind": "external",
          "target_id": "c.a2"
        },
        {
          "dependency_key": "c.branch.b",
          "expected_contract": {
            "name": "s7.assessment",
            "version": "0.1.0-proposal.1"
          },
          "ref_kind": "external",
          "target_id": "c.a3"
        }
      ],
      "scope": {
        "expected_contract": {
          "name": "s7.scope",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "local",
        "target_id": "c.scope"
      },
      "state": "disputed"
    }
  }
}
```

If adjudication establishes the balanced verdict, a new gate snapshot
selects that assessment and can count one false alarm. If the alarm
instead belongs to the strong arm, the balanced verdict remains
unresolved. Neither branch creates an additional opportunity. The
initial snapshot and its unresolved cutoff remain independently
addressable.

### D. Shared decision and restricted outward proof

The private text and JSON checks each use a distinct map member and
pinned representation. Both can point to the same exact S5 decision
when an admitted bridge binds that decision to the checked finding.
The two private occurrences can produce different fidelity results.
The outward check uses only its public map and approved attributed
statement. These source refs are the view's lineage or attribution
bindings and are not additional R fidelity input keys.

```json
{
  "private_text": {
    "occurrence": {
      "dependency_key": "d.private.text",
      "expected_contract": {
        "name": "s6.presentation_map",
        "version": "0.1.0-proposal.1"
      },
      "ref_kind": "external",
      "target_id": "d.text.map",
      "selector": {
        "expected_member": {
          "name": "s7.member.s6.map_realization",
          "version": "0.1.0-proposal.1"
        },
        "key": "headline",
        "selector_kind": "member"
      }
    },
    "source": {
      "ref": {
        "dependency_key": "d.finding",
        "expected_contract": {
          "name": "s5.decision",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "external",
        "target_id": "d.decision"
      },
      "state": "bound"
    }
  },
  "private_json": {
    "occurrence": {
      "dependency_key": "d.private.json",
      "expected_contract": {
        "name": "s6.presentation_map",
        "version": "0.1.0-proposal.1"
      },
      "ref_kind": "external",
      "target_id": "d.json.map",
      "selector": {
        "expected_member": {
          "name": "s7.member.s6.map_realization",
          "version": "0.1.0-proposal.1"
        },
        "key": "finding",
        "selector_kind": "member"
      }
    },
    "source": {
      "ref": {
        "dependency_key": "d.finding",
        "expected_contract": {
          "name": "s5.decision",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "external",
        "target_id": "d.decision"
      },
      "state": "bound"
    }
  },
  "outward": {
    "occurrence": {
      "dependency_key": "d.public",
      "expected_contract": {
        "name": "s6.presentation_map",
        "version": "0.1.0-proposal.1"
      },
      "ref_kind": "external",
      "target_id": "d.public.map",
      "selector": {
        "expected_member": {
          "name": "s7.member.s6.map_realization",
          "version": "0.1.0-proposal.1"
        },
        "key": "headline",
        "selector_kind": "member"
      }
    },
    "source": {
      "ref": {
        "dependency_key": "d.public",
        "expected_contract": {
          "name": "s6.statement",
          "version": "0.1.0-proposal.1"
        },
        "ref_kind": "external",
        "target_id": "d.outward.statement"
      },
      "state": "bound"
    }
  }
}
```

The outward envelope contains no `d.finding` descriptor or private
role placeholder where protected. Its R check can establish fidelity
or a mismatch for the outward statement without independently checking
the scientific decision. If its authorized view is missing, that
required public role is a gap. Private reporting variants add R
opportunities without duplicating the upstream decision count.

## Where we’re going

Specify the operation and recovery contracts over these forms. Pin
who supplies candidate, oracle and disclosure authority, how retry
preserves an operation identity, how a later assessment is admitted,
and which legacy evidence enters as preservation or qualified support.
Then review the full design and build sequence.
