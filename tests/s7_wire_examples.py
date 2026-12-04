"""Complete local S7 wire families with intentionally unsupplied upstream pins."""
from fractions import Fraction

from crucis_causal.validation import codec


def ordered(values):
    return sorted(values, key=codec.shared.canonical)


def bound(ref):
    return {"state": "bound", "ref": ref}


class Example:
    def __init__(self, name):
        self.name = name
        self.records = {}
        self.dependencies = {}
        self.audience = self.source("custody", "audience", "s3.audience")
        self.actor = self.source("custody", "owner", "s3.component")
        self.receipt = self.source("custody", "receipt", "s3.observation")
        self.scope = self.add("scope", "scope", scope_contract=codec.contract("s7.scope.fixture"),
                              subjects=[], description=name)
        self.frontier = self.add("frontier", "frontier", scope=self.scope, sources=[
            {"key": "source", "boundary": {"boundary_kind": "source_position", "position": self.receipt}},
        ])
        self.method = {"contract": codec.contract("s7.method.fixture"), "parameters": {}}
        self.route = codec.contract("s7.route.fixture")
        self.question = self.add("question", "question", target=codec.contract("legacy." + ("k10" if name == "b" else "k12")),
                                 criterion=self.method, route=self.route,
                                 guarantee_scope=self.scope, case_scope=self.scope)
        self.case = self.add("case", "assigned_case", base=self.receipt, condition=self.method,
                             assignment={"kind": "boundary", "code": "withheld_output"} if name == "b"
                             else {"kind": "dose", "value": codec.exact_number(10)},
                             reference={"kind": "reference", "ref": self.receipt},
                             planned_visibility=self.scope, randomization=[])
        self.opportunity = self.add("opportunity", "opportunity", question=self.question,
                                    assigned_case=self.case, role={"a": "positive", "b": "boundary",
                                    "c": "negative"}.get(name[0], "reporting"), cluster=self.receipt,
                                    candidate=self.actor, configuration=self.receipt, intended_route=self.route,
                                    expectation_policy=self.route, counterparts=[])
        self.roster = self.add("roster", "study_roster", study=self.scope, scope=self.scope,
                               selection_policy=self.route, freeze_exposure=self.receipt,
                               opportunities=[{"key": "row", "ref": self.opportunity}])

    def source(self, key, target, kind, version="0.1.0-proposal.3"):
        self.dependencies[key] = {"key": key, "package_id": f"fixture.{self.name}.{key}",
                                  "format": codec.contract("fixture." + key, version),
                                  "pin": codec.pin(f"{self.name}:{key}".encode())}
        return codec.external(key, target, kind, version)

    def prior(self, key, snapshot, record="assessment", kind="assessment"):
        self.dependencies[key] = {"key": key, "package_id": snapshot.snapshot_id,
                                  "format": codec.contract(codec.FORMAT), "pin": codec.pin(snapshot.source_bytes)}
        return codec.external(key, record, "s7." + kind)

    def add(self, identifier, kind, **payload):
        kind = "s7." + kind
        self.records[identifier] = {"id": identifier, "kind": kind, "contract": codec.contract(kind),
                                    "payload": payload}
        return codec.local(identifier, kind)

    def gap(self, reason, *basis):
        return {"state": "gap", "gap": {"reason": reason, "scope": self.scope, "basis": ordered(basis)}}

    def conclusion(self, state, code, *basis):
        return {"state": state, "code": code, "basis": ordered(basis)}

    def expectation(self, response):
        return self.add("expectation", "expectation", question=self.question, basis_scope=self.scope,
                        method=self.method, independence=self.receipt, response=response,
                        frontier=self.frontier, basis=[{"key": "ledger", "evidence": bound(self.receipt)}])

    def evaluation(self, occurrence):
        return self.add("evaluation", "evaluation", opportunity=self.opportunity, candidate=self.actor,
                        configuration=self.receipt, observed_route=self.route, occurrence=occurrence,
                        frontier=self.frontier, evidence=[])

    def assessment(self, *, observed=None, expected=None, realization=None, comparison=None, **extra):
        return self.add("assessment", "assessment", opportunity=self.opportunity, frontier=self.frontier,
                        audience=self.audience, adjudication=self.route,
                        realization=bound(realization) if realization else self.gap("unavailable"),
                        applicability=self.gap("uninspected"),
                        expected=bound(expected) if expected else self.gap("unavailable"),
                        observed=bound(observed) if observed else self.gap("not_performed"),
                        comparison=comparison or {"state": "unresolved", "evidence": self.gap("unresolved")},
                        coverage={"state": "unresolved", "evidence": self.gap("unresolved")},
                        profiles=[], supporting=[], **extra)

    def package(self, *refs):
        name = self.name
        root = self.add("root", "account", account_id="account." + name, origin=self.actor,
                        entries=[{"key": f"item.{i}", "ref": ref} for i, ref in enumerate((self.roster, *refs))],
                        navigation=[])
        return codec.inspect(codec.dumps({
            "format": codec.contract(codec.FORMAT), "account_id": "account." + name, "snapshot_id": "s7." + name,
            "audience": self.audience, "root": root,
            "records": [self.records[key] for key in sorted(self.records)],
            "dependencies": [self.dependencies[key] for key in sorted(self.dependencies)],
        }))


def specimens():
    a = Example("a")
    realized = a.add("realization", "realization", assigned_case=a.case, scope=a.scope, frontier=a.frontier,
                     disposition=a.conclusion("failed", "dose_mismatch", a.receipt),
                     evidence=[{"key": "ledger", "evidence": bound(a.receipt)}], pairs=[])
    check = a.add("construction", "check", profile=codec.contract("s7.profile.c.realization"),
                  scope=a.scope, frontier=a.frontier, audience=a.audience, method=a.method,
                  criterion=a.method, inputs=[{"key": "assignment", "evidence": bound(a.case)},
                                              {"key": "realization", "evidence": bound(realized)}],
                  outcome=a.conclusion("failed", "dose_mismatch", a.receipt))
    failed = a.package(a.assessment(realization=realized), check)

    b = Example("b")
    pairs = [{"key": f"pair.{i}", "input": b.receipt,
              "output": {"state": "available", "ref": b.receipt}} for i in range(4)]
    pairs.append({"key": "pair.4", "input": b.receipt, "output": {"state": "withheld", "receipts": [b.receipt]}})
    realized = b.add("realization", "realization", assigned_case=b.case, scope=b.scope, frontier=b.frontier,
                     disposition=b.conclusion("passed", "delivery_boundary", b.receipt), evidence=[], pairs=pairs)
    exact = b.add("measurement", "expectation", question=b.question, basis_scope=b.scope, method=b.method,
                  independence=b.receipt, response={"kind": "exact", "value": codec.exact_number(Fraction(-1, 5))},
                  frontier=b.frontier, basis=[{"key": "ledger", "evidence": bound(b.receipt)}])
    hold = b.expectation({"kind": "hold", "response": "inconclusive", "reason": "below_min_pairs",
                          "criterion": codec.contract("legacy.k10")})
    correct = b.package(b.assessment(observed=b.receipt, expected=hold, realization=realized,
                                    evaluation=b.evaluation(b.receipt),
                                    comparison=b.conclusion("passed", "expected_hold", b.receipt)), exact)

    c = Example("c")
    initial = c.package(c.assessment(expected=c.expectation({"kind": "exact", "value": "clear"})))
    branches = []
    for name in ("c.balanced", "c.strong"):
        branch = Example(name)
        branch.opportunity = branch.prior("prior", initial, "opportunity", "opportunity")
        branch.records["roster"]["payload"]["opportunities"][0]["ref"] = branch.opportunity
        branch.records["frontier"]["payload"]["scope"] = branch.prior("prior", initial, "scope", "scope")
        branch.audience = c.audience
        branch.dependencies["custody"] = c.dependencies["custody"]
        revision = {"predecessor": branch.prior("prior", initial), "change": "association", "basis": [branch.frontier]}
        extra = {"observed": branch.receipt, "evaluation": branch.evaluation(branch.receipt)} if name.endswith("balanced") else {}
        branches.append(branch.package(branch.assessment(revision=revision, **extra)))
    final = Example("c.disputed")
    alternatives = ordered([final.prior("branch.a", branches[0]), final.prior("branch.b", branches[1])])
    dispute = {"state": "disputed", "scope": final.scope, "alternatives": alternatives}
    gate = final.add("gate", "gate", criterion=final.method, roster=final.roster, counting_policy=final.route,
                     frontier=final.frontier, audience=final.audience, rows=[{"key": "row", "evidence": dispute}],
                     disposition={"state": "unresolved", "evidence": dispute})

    d = Example("d.private")
    decision = d.source("private", "decision", "s5.decision", codec.VERSION)
    d.records["scope"]["payload"]["subjects"] = [decision]
    checks = []
    for format in ("json", "text"):
        selected = d.source("presentation", "map." + format, "s6.presentation_map", codec.VERSION)
        selected["selector"] = {"selector_kind": "member", "key": "headline",
                                "expected_member": codec.contract("s7.member.s6.map_realization")}
        artifact = {"ref_kind": "artifact",
                    "artifact_record": d.source("presentation", "artifact." + format, "s6.artifact", codec.VERSION),
                    "content_pin": codec.pin(format.encode())}
        operands = {
            "expectation": d.receipt, "observation": d.receipt, "occurrence": selected,
            "plan": d.source("presentation", "plan." + format, "s6.render_plan", codec.VERSION),
            "representation": artifact,
            "view": d.source("presentation", "view", "s6.view", codec.VERSION),
        }
        checks.append(d.add("report." + format, "check", profile=codec.contract("s7.profile.r.fidelity"),
                            scope=d.scope, frontier=d.frontier, audience=d.audience, method=d.method,
                            criterion=d.method, inputs=[{"key": name, "evidence": bound(value)}
                                                       for name, value in sorted(operands.items())],
                            outcome=d.conclusion("failed" if format == "text" else "passed",
                                                 "fidelity", d.receipt)))
    outward = Example("d.outward")
    statement = outward.source("public", "statement", "s6.statement", codec.VERSION)
    return dict(zip(("a", "b", "c", "c-balanced", "c-strong", "c-disputed", "d-private", "d-outward"),
                    (failed, correct, initial, *branches, final.package(gate), d.package(*checks),
                     outward.package(outward.assessment(observed=statement)))))
