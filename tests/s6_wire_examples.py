"""Build the four S6 wire controls (DLV-08/09/10).

The predecessor pins in these B01 syntax specimens intentionally have no
supplied bytes. Resolution and scientific qualification use separate fixtures.
"""
from fractions import Fraction

from crucis_causal.reporting import codec


def _ordered(values):
    return sorted(values, key=codec.canonical)


def _kind(name):
    return "s6." + name


class Case:
    def __init__(self, name):
        self.name = name
        self.records = {}
        self.dependencies = {}
        self.artifacts = {}
        self.audience = self.source("custody", "audience", "s3.audience")
        self.origin = self.source("custody", "team", "s3.component")
        self.position = self.source("custody", "position", "s3.observation")
        self.policy = codec.contract("s6.selection.exact")
        self.scope = self.add(
            "scope", "scope", scope_contract=codec.contract("s6.scope.report"),
            subjects=[], description=f"Scoped view {name}",
        )
        self.frontier = self.add(
            "frontier", "frontier", scope=self.scope,
            entries=[{"key": "source", "position": self.position}],
        )
        self.disclosure = self.add(
            "disclosure", "disclosure", audience=self.audience, scope=self.scope,
            policy=codec.contract("s6.policy.report"), basis=[self.origin],
        )

    def source(self, key, target, kind, version="0.1.0-proposal.3"):
        self.dependencies[key] = {
            "key": key, "package_id": f"fixture.{self.name}.{key}",
            "format": codec.contract(f"fixture.{key}", version),
            "pin": codec.pin(f"{self.name}:{key}".encode()),
        }
        return codec.external(key, target, kind, version)

    def dependency(self, key, package, target, kind):
        self.dependencies[key] = {
            "key": key, "package_id": package.snapshot_id,
            "format": codec.contract(codec.FORMAT), "pin": codec.pin(package.source_bytes),
        }
        return codec.external(key, target, _kind(kind))

    def add(self, identifier, kind, **payload):
        self.records[identifier] = {
            "id": identifier, "kind": _kind(kind), "contract": codec.contract(_kind(kind)), "payload": payload,
        }
        return codec.local(identifier, _kind(kind))

    def claim(self, key, kind, value, basis):
        return self.add(
            key, "claim", claim_kind=kind, subject=self.scope, scope=self.scope,
            value=value, basis=basis, qualifiers=[],
        )

    def view(self, claims):
        request = self.add(
            "request", "request", origin=self.origin, scope=self.scope, purpose=self.name,
            audience=self.audience, selection_policy=self.policy,
            cutoff_requirement={"kind": "at_frontier", "frontier": self.frontier},
            roster={"extent": "closed", "keys": sorted(claims), "basis": self.scope},
            requested_profiles=[codec.contract("s6.profile.scoped_view")],
        )
        view = self.add(
            "view", "view", request=request, audience=self.audience, scope=self.scope,
            selection_policy=self.policy, frontier=self.frontier, disclosure=self.disclosure,
            roles=[{"key": key, "state": "claims", "claims": [claims[key]]} for key in sorted(claims)],
        )
        selection = self.add(
            "selection", "selection", request=request, frontier=self.frontier,
            examined=[], result={"state": "selected", "view": view},
        )
        return view, selection

    def statement(self, text):
        return self.add(
            "statement", "statement", issuer=self.origin, scope=self.scope,
            frontier=self.frontier, disclosure=self.disclosure, text=text,
            assurance={"kind": "attributed", "limits": []},
        )

    def render(self, view, claims, formats):
        bindings = []
        checks = []
        for name in sorted(formats):
            representation = codec.contract("s6.representation." + name)
            occurrences = [
                {"key": key, "bindings": [{"key": "value", "target": claims[key],
                                          "transform": codec.contract("s6.transform.exact")}],
                 "context": []}
                for key in sorted(claims)
            ]
            plan = self.add(
                f"plan.{name}", "render_plan", view=view, scope=self.scope, representation=representation,
                renderer=codec.contract("s6.renderer." + name), occurrences=occurrences, omissions=[],
            )
            if name == "json":
                raw = codec.canonical({"claims": {key: key for key in claims}})
                locations = [{"key": key, "locator": {
                    "locator_kind": "json_member_path", "keys": ["claims", key],
                }} for key in sorted(claims)]
            else:
                raw = b""
                locations = []
                for key in sorted(claims):
                    start = len(raw)
                    raw += key.encode()
                    locations.append({"key": key, "locator": {
                        "locator_kind": "utf8_span", "start": str(start), "end_exclusive": str(len(raw)),
                    }})
                    raw += b"\n"
            artifact = self.add(
                f"artifact.{name}", "artifact", plan=plan,
                media_type="application/json" if name == "json" else "text/markdown", pin=codec.pin(raw),
            )
            self.artifacts[(self.name + ".snapshot", artifact["target_id"])] = raw
            mapping = self.add(f"map.{name}", "presentation_map", plan=plan, artifact=artifact,
                               realizations=locations)
            content = {"ref_kind": "artifact", "artifact_record": artifact, "content_pin": codec.pin(raw)}
            bindings.append({"key": name, "artifact": content, "map": mapping})
            method = codec.contract("s6.check.fidelity")
            checks.append({
                "key": f"fidelity.{name}", "subject": {"kind": "artifact", "ref": content},
                "method": method, "criterion": {"contract": method, "parameters": {
                    "representation": representation, "strategy": "canonical_rebuild",
                }},
                "required": True, "dependencies": [], "prerequisites": [],
            })
        check_plan = self.add("checks", "check_plan", view=view, checks=checks)
        certificate = self.add(
            "certificate", "certificate", view=view, audience=self.audience,
            check_plan=check_plan, bindings=bindings,
        )
        return certificate, bindings

    def release(self, view, certificate, bindings):
        def record_member(key, role, ref):
            raw = codec.canonical(self.records[ref["target_id"]])
            return {"key": key, "role": role, "subject": {
                "kind": "record_bytes", "ref": ref, "pin": codec.pin(raw),
            }}

        members = [record_member("certificate", "certificate", certificate)]
        for binding in bindings:
            key = binding["key"]
            members.append({"key": f"artifact.{key}", "role": "artifact", "subject": binding["artifact"]})
            members.append(record_member(f"map.{key}", "map", binding["map"]))
        return self.add("release", "release", view=view, audience=self.audience,
                        profile=codec.contract("s6.release.dated"), members=sorted(members, key=lambda m: m["key"]))

    def snapshot(self, **entries):
        root = self.add(
            "account", "account", account_id=self.name, origin=self.origin,
            entries=[{"key": k, "entry": v} for k, v in sorted(entries.items())], navigation=[],
        )
        return codec.inspect(codec.dumps({
            "format": codec.contract(codec.FORMAT), "account_id": self.name,
            "snapshot_id": self.name + ".snapshot", "audience": self.audience, "root": root,
            "records": [self.records[key] for key in sorted(self.records)],
            "dependencies": [self.dependencies[key] for key in sorted(self.dependencies)],
        }))

    def boundary(self):
        return {"boundary_kind": "source_position", "position": self.position}

    def gap(self, reason):
        return {"state": "gap", "reason": reason, "scope": self.scope}


def private(name="private.a2", corrected=False):
    case = Case(name)
    measure = case.source("measurement", "result", "s4.result", codec.VERSION)
    measure["selector"] = {
        "selector_kind": "member", "key": "paired-contrast",
        "expected_member": codec.contract("s4.result.paired_contrast"),
    }
    assessment = case.source("finding", "assessment", "s5.assessment", codec.VERSION)
    decision = case.source("finding", "decision", "s5.decision", codec.VERSION)
    value = Fraction(9, 100) if corrected else Fraction(3, 25)
    claims = {
        "contrast": case.claim("claim.contrast", "measurement", {
            "kind": "point", "number": codec.exact_number(value),
            "quantity": codec.contract("s6.quantity.paired-directed-f1"), "unit": codec.contract("s6.unit.f1"),
        }, {"result": measure, "qualification": [assessment]}),
        "verdict": case.claim("claim.verdict", "verdict", "missed" if corrected else "met",
                              {"assessment": assessment, "decision": decision}),
        "registration": case.claim("claim.registration", "registration", "unresolved",
                                   {"assessment": assessment, "support": case.gap("ordering_unresolved")}),
    }
    view, selection = case.view(claims)
    certificate, bindings = case.render(view, claims, ["markdown", "json"])
    if corrected:
        release = case.release(view, certificate, bindings)
        return case.snapshot(selection=selection, release=release)
    return case.snapshot(selection=selection, certificate=certificate)


def public():
    case = Case("public.a2")
    statement = case.statement("The audit team reported a 0.12 contrast and a meet under R1.")
    claims = {"attributed-report": case.claim("claim.attribution", "attributed", "reported",
                                              {"statement": statement})}
    view, selection = case.view(claims)
    certificate, bindings = case.render(view, claims, ["markdown"])
    release = case.release(view, certificate, bindings)
    return case.snapshot(selection=selection, release=release)


def notice(earlier):
    case = Case("public.notice")
    statement = case.statement("The A2 summary is superseded and remains historical.")
    prior = case.dependency("public-a2", earlier, "release", "release")
    status = case.add("status", "status", relation={"kind": "superseded"}, affected=prior,
                      affected_keys=["attributed-report"], basis=statement)
    claims = {"status": case.claim("claim.status", "status", "superseded", {"status": status})}
    view, selection = case.view(claims)
    certificate, bindings = case.render(view, claims, ["markdown"])
    release = case.release(view, certificate, bindings)
    return case.snapshot(selection=selection, release=release)


def interrupted(frozen):
    case = Case("interrupted.c")
    release = case.dependency("release-c", frozen, "release", "release")
    destination = case.source("custody", "destination", "s3.component")
    receipt = case.source("custody", "commit", "s3.publication_receipt")
    intent = case.add(
        "publication.intent", "publication_intent", release=release, destination=destination,
        operation_id="publish.c", authority=case.disclosure, readiness=[],
    )
    timeout = case.add(
        "publication.timeout", "publication_observation", intent=intent, boundary=case.boundary(),
        outcome={"state": "unknown", "gap": case.gap("lost_acknowledgement")}, observed_effects=[],
    )
    commit = case.add(
        "publication.commit", "publication_observation", intent=intent, boundary=case.boundary(),
        outcome={"state": "committed", "receipt": receipt}, observed_effects=[],
    )
    pointer = {"namespace": "local", "name": "current"}
    update = case.add(
        "pointer.intent", "pointer_intent", destination=destination, pointer=pointer,
        expected_revision="7", target=release, commit=receipt, operation_id="point.c",
        authority=case.disclosure, selection_policy=case.policy,
    )
    unknown = case.add(
        "pointer.effect", "pointer_effect", intent=update, boundary=case.boundary(),
        outcome={"state": "unknown", "gap": case.gap("lost_acknowledgement")},
    )
    current = case.add(
        "pointer.read", "pointer_observation", destination=destination, pointer=pointer,
        boundary=case.boundary(), outcome={"state": "observed", "revision": "8", "target": release},
    )
    return case.snapshot(timeout=timeout, commit=commit, update=unknown, observed=current)


def packages():
    outward = public()
    frozen = private("corrected.c", corrected=True)
    return {
        "private-a2": private(), "public-a2": outward, "public-notice": notice(outward),
        "corrected-c": frozen, "interrupted-c": interrupted(frozen),
    }
