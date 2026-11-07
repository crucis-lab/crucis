
"""B10 real S5 execution and immutable evidence on typed predecessor views."""

from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from crucis_causal.connections.codec import dumps as dump_s1
from crucis_causal.connections.evidence import capture_bytes
from crucis_causal.connections.model import Builder as SourceBuilder
from crucis_causal.execution.model import canonical
from crucis_causal.finding import FORMAT, dumps
from crucis_causal.finding.evidence import materialize_recorded
from crucis_causal.finding.history import HistoryPolicy, prepare_history
from crucis_causal.finding.planning import RuleDescriptor, RuleRegistry, prepare
from crucis_causal.finding.profiles import ProfileCriterion, assess_profile
from crucis_causal.finding.registration import RegistrationFacts, RegistrationPolicy, assess_registration, materialize_registration
from crucis_causal.finding.resolution import pin
from crucis_causal.finding import rules as exact_rules
from crucis_causal.finding.rules import evaluate
from crucis_causal.finding.work import Coordinator, Evaluator
from crucis_causal.measurement import dumps as dump_s4

from test_audit_finding_planning import CODE, REQUEST, case, view
from test_audit_finding_publication import public_view
from test_audit_execution_journal import scratch
from test_audit_measurement_publication import s3_case
from test_audit_finding_registration import at
from test_audit_finding_rules import enclosure
from test_audit_finding_wire import GOLDENS, contract, dep, external, local, payload, pin as content_pin, rational, record
from test_audit_measurement_work import work_fixture


def qualified_plan(value, *, name, prior=None):
    package, supplied, _ = case()
    package["snapshot_id"] = "intent." + name
    edge = next(row for row in package["dependencies"] if row["key"] == "measurement")
    original = json.loads(supplied.pop(edge["package_id"]))
    original["snapshot_id"] = "measurement." + name
    selected = payload(package, "basis")["entries"][1]["evidence"]["reference"]["target_id"]
    result = payload(original, selected)
    # This is a fixture measurement supplied to S5. Preserve its reported
    # origin and leave the original graph calculation's other roles intact.
    source_ref = {"ref_kind": "local", "target_id": "src", "expected_contract": contract("s4.source")}
    original_calc = payload(original, result["origin"]["calculation"]["target_id"])
    original_calc["emissions"] = [row for row in original_calc["emissions"]
                                  if row["key"] != result["origin"]["emission_key"]]
    result["origin"] = {"origin_kind": "reported", "source": source_ref}
    result["outcome"] = {"tag": "defined", "value": value}
    target = payload(package, "question")
    if value.get("value_kind") == "outer_interval":
        target["quantity"] = contract("fixture.delivery_utility")
    scope = payload(original, result["scope"]["target_id"])
    scope["quantity"] = target["quantity"]
    scope["units"] = contract("fixture.unitless")
    source = dump_s4(original)
    edge.update(dep("measurement", original["snapshot_id"], original["format"], source))
    supplied[edge["package_id"]] = source
    rule = payload(package, "rule")
    rule["target"] = target["quantity"]
    rule["operands"][0]["quantity"] = target["quantity"]
    if value.get("value_kind") == "outer_interval":
        rule["operands"][0]["form"] = "outer_bound"
    implementation = Path(exact_rules.__file__).read_bytes()
    if prior is None:
        native = SourceBuilder("S5 exact evaluator fixture")
        artifact = capture_bytes(native, implementation)
        support = native.package([artifact])
        raw = dump_s1(support)
        package["dependencies"].append(dep("evaluator", support["package_id"], support["format"], raw))
        package["dependencies"].sort(key=lambda row: row["key"])
        supplied[support["package_id"]] = raw
        rule["implementation"] = {"ref_kind": "artifact",
                                  "artifact_record": external("evaluator", artifact["target"],
                                                              "s1.artifact_snapshot"),
                                  "content_pin": content_pin(implementation)}
    if prior is not None:
        old_package, old_supplied = prior
        supplied.update({key: raw for key, raw in old_supplied.items() if key not in supplied})
        rule = payload(old_package, "rule")
        old_raw = dumps(old_package)
        package["dependencies"].append(dep("prior", old_package["snapshot_id"], contract(FORMAT), old_raw))
        package["dependencies"].sort(key=lambda row: row["key"])
        supplied[old_package["snapshot_id"]] = old_raw
        package["records"] = [row for row in package["records"] if row["id"] not in {"question", "rule"}]
        for row in ("assessment", "basis"):
            current = payload(package, row)
            current["question"] = external("prior", "question", "s5.question")
            current["rule"] = external("prior", "rule", "s5.rule")

    def qualify(reader, question, binding, choices):
        supplied_result = next(choice.material for choice in choices if choice.key == "full-frame")
        # Fixture qualification is scoped to the exact synthetic selected output.
        selected_result = supplied_result.value["payload"]
        scope = reader.read(selected_result["scope"], supplied_result.package_id).value["payload"]
        return (selected_result["outcome"]["value"] == value
                and scope["quantity"] == question.value["payload"]["quantity"]
                and scope["units"] == rule["operands"][0]["unit"])

    descriptor = RuleDescriptor.bind(rule, implementation, qualify)
    return package, supplied, RuleRegistry([descriptor]), Evaluator(descriptor, implementation, evaluate)


def _claim(original, profile, target, source, check):
    package = original.snapshot.package
    package["snapshot_id"] += ".qualified"
    refs = payload(package, "account").setdefault("profiles", [])
    refs.append(local("integration-profile", "profile_claim"))
    refs.sort(key=canonical)
    package["records"].append(record("integration-profile", "profile_claim", profile=profile,
        target=target, criterion=contract("fixture.profile"),
        outcome={"state": "established", "evidence": [source]}))
    package["records"].sort(key=lambda item: item["id"])
    current = view(package, original.supplied)
    criterion = ProfileCriterion("fixture.profile", contract("fixture.profile")["version"], profile, check)
    return assess_profile(local("integration-profile", "profile_claim"), current, criterion, current.access)


class FindingIntegrationCases(unittest.TestCase):
    def test_observed_inconclusive_and_late_registration_reuse_the_decision(self):
        package, supplied, registry, evaluator = qualified_plan(
            enclosure((2, 25), (4, 25)), name="utility")
        evidence = view(package, supplied)
        with work_fixture() as (_, journal, account, context):
            coordinator = Coordinator(journal, account, context, [evaluator])
            work = coordinator.execute(REQUEST, "utility", evidence)
            self.assertEqual(work.state, "evaluated", work.issues)
            self.assertEqual(coordinator.record(work).state, "committed")
            output = materialize_recorded(REQUEST, evidence, registry, coordinator, "utility",
                                          work.basis_digest, "finding.utility")
            result = output.view.read(local("decision", "decision"))
            self.assertEqual(result.value["payload"]["outcome"]["state"], "inconclusive")
            decision = _claim(output.view, "rule_decision", local("decision", "decision"),
                              output.view.snapshot.package["frontier"][0]["position"],
                              lambda _, target, evidence: target.value["payload"]["outcome"]["state"] == "inconclusive"
                              and evidence[0].value["payload"]["code"] == "s5.work.result")
            self.assertEqual(decision.state, "established", decision.issue)
            target = {"assessment": output.assessment, "evidence": [output.view.snapshot.package["audience"]]}
            def authenticated(_reader, question, rule, _evidence):
                return RegistrationFacts(pin(rule), pin(question), at(9), at(11), "established")
            status = assess_registration(target, RegistrationPolicy("fixture.late", "1", authenticated),
                                         output.view, output.view.access)
            self.assertEqual((status.status, status.decision), ("confirmatory", pin(result)))
            updated = materialize_registration(target, RegistrationPolicy("fixture.late", "1", authenticated),
                                               output.view, output.view.access, "finding.utility.registered")
            state = updated.read(local("assessment", "assessment")).value["payload"]
            self.assertEqual(state["registration"]["state"], "assessed")
            self.assertEqual(pin(updated.read(state["decision"]["decision"])), pin(result))
            self.assertEqual(updated.read(local("registration", "registration")).value["payload"]["determination"],
                             "confirmatory")
            status_profile = _claim(updated, "registration", local("registration", "registration"),
                                     updated.snapshot.package["frontier"][0]["position"],
                                     lambda _, target, evidence: target.value["payload"]["determination"] == "confirmatory"
                                     and evidence[0].contract["name"] == "s3.audience")
            self.assertEqual(status_profile.state, "established", status_profile.issue)

    def test_correction_reuses_exact_question_and_rule_and_keeps_old_verdict(self):
        first = qualified_plan(rational(3, 25), name="initial")
        a, a_sources, registry, evaluator = first
        previous = view(a, a_sources)
        b, b_sources, corrected_registry, corrected_evaluator = qualified_plan(
            rational(9, 100), name="corrected", prior=(a, a_sources))
        corrected = view(b, b_sources)
        with work_fixture() as (_, journal, account, context):
            coordinator = Coordinator(journal, account, context, [evaluator])
            work = coordinator.execute(REQUEST, "initial", previous)
            self.assertEqual(coordinator.record(work).state, "committed")
            first_view = materialize_recorded(REQUEST, previous, registry, coordinator, "initial",
                                              work.basis_digest, "finding.initial")
            second_service = Coordinator(journal, account, context, [corrected_evaluator])
            update = second_service.execute(REQUEST, "correction", corrected)
            self.assertEqual(second_service.record(update).state, "committed")
            second = materialize_recorded(REQUEST, corrected, corrected_registry, second_service,
                                          "correction", update.basis_digest, "finding.corrected")
            self.assertEqual(first_view.view.read(local("decision", "decision")).value["payload"]["outcome"],
                             {"state": "met"})
            self.assertEqual(second.view.read(local("decision", "decision")).value["payload"]["outcome"],
                             {"state": "missed"})
            updated = second.view.snapshot.package
            earlier = first_view.view.snapshot
            updated["snapshot_id"] = "finding.corrected.history"
            updated["dependencies"].append(dep("earlier", earlier.snapshot_id, contract(FORMAT),
                                               earlier.source_bytes))
            updated["dependencies"].sort(key=lambda x: x["key"])
            updated["records"].append(record("history", "history", subject=second.assessment,
                 related=[external("earlier", "assessment", "s5.assessment")], relationship="correction",
                 dimensions=["basis", "decision"], adjudication=[updated["frontier"][0]["position"]]))
            payload(updated, "account")["history"] = [local("history", "history")]
            scope = view(updated, {**first_view.view.supplied, **second.view.supplied,
                                   earlier.snapshot_id: earlier.source_bytes})
            history = prepare_history(local("history", "history"), scope,
                                      HistoryPolicy("fixture.history", "1", lambda *_: True),
                                      scope.access)
            self.assertEqual(history.state, "established", history.issue)
            history_profile = _claim(scope, "history", local("history", "history"),
                                      updated["frontier"][0]["position"],
                                      lambda _, target, evidence: target.value["payload"]["relationship"] == "correction"
                                      and evidence[0].value["payload"]["code"] == "s5.work.result")
            self.assertEqual(history_profile.state, "established", history_profile.issue)

    def test_held_reopens_and_cli_uses_explicit_metadata_only(self):
        package, supplied, registry = case(held=True)
        evidence = view(package, supplied)
        descriptor = registry.get(payload(package, "rule")["definition"])
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env.pop("CRUCIS_DATA_ROOT", None)
        with work_fixture() as (root, journal, account, context):
            coordinator = Coordinator(journal, account, context, [Evaluator(descriptor, CODE, evaluate)])
            self.assertEqual(coordinator.record_hold(REQUEST, "hold", evidence).state, "committed")
            prepared = prepare(REQUEST, evidence, registry)
            frozen = materialize_recorded(REQUEST, evidence, registry, coordinator, "hold",
                                          prepared.basis_digest, "finding.held")
            self.assertEqual(frozen.view.read(frozen.assessment).value["payload"]["decision"]["state"], "held")
            scoped = _claim(frozen.view, "scoped_assessment", frozen.assessment,
                            frozen.view.snapshot.package["frontier"][0]["position"],
                            lambda _, target, evidence: target.value["payload"]["decision"]["state"] == "held"
                            and evidence[0].value["payload"]["code"] == "s5.work.hold")
            self.assertEqual(scoped.state, "established", scoped.issue)
            def command(*args):
                p = subprocess.run([sys.executable, "-B", "-m", "crucis_causal.finding", *map(str, args)],
                                   env=env, check=True, capture_output=True, text=True)
                return json.loads(p.stdout)
            self.assertEqual(command("inspect", GOLDENS / "restricted.json")["state"], "valid_wire")
            path = root / "finding.json"
            path.write_bytes(dumps(package))
            metadata = root / "descriptor.json"
            descriptor_data = {key: value for key, value in asdict(descriptor).items() if key != "evidence_check"}
            metadata.write_bytes(canonical(descriptor_data))
            args = []
            for index, (key, raw) in enumerate(supplied.items()):
                file = root / f"input-{index}.json"
                file.write_bytes(raw)
                args += ["--dependency", f"{key}={file}"]
            report = command("prepare", path, "assessment", "--descriptor", metadata, *args)
            self.assertEqual(report["issues"], ["required_operand_unresolved"])
            self.assertFalse(report["work_performed"])

    def test_attributed_handoff_and_preservation_are_scoped(self):
        with scratch() as root:
            env = s3_case.Environment(root)
            outer, audience = env.target()
            public = public_view(env, outer, audience)
            preservation = _claim(public, "preservation", local("statement", "capture"),
                                  public.snapshot.package["audience"],
                                  lambda _, target, basis: target.value["payload"]["extent"] == "complete"
                                  and basis[0].contract["name"] == "s3.audience")
            self.assertEqual(preservation.state, "established", preservation.issue)
            handoff = _claim(public, "handoff", local("public-view", "handoff"),
                             public.snapshot.package["audience"],
                             lambda _, target, basis: target.value["payload"]["statements"][0]["assurance"]["mode"]
                             == "attributed" and basis[0].contract["name"] == "s3.audience")
            self.assertEqual(handoff.state, "established", handoff.issue)
