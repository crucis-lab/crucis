"""Free-only native worker: real SDK over an owned canned file exchange (DLV-08/09/10).

Run only after root binds this file, plan and inputs in a one-shot admission.
Native source/methods are unchanged.  The declared intervention in request mechanics
is the native OpenAI factory returning the real SDK over a file boundary.
The return observer stops at Judge.forward before final reports/discussion.
"""
import argparse
import collections
import csv
import enum
import hashlib
import importlib
import importlib.metadata
import io
import json
import math
import os
from pathlib import Path
import socket
import sys
import time
import traceback


class ProtocolHold(BaseException):
    pass


class DevelopmentCutoff(BaseException):
    pass


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def wire(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=True,
                       allow_nan=False, separators=(",", ":")) + "\n").encode()


class Evidence:
    def __init__(self, root, limit):
        self.root, self.limit, self.used, self.number = root, limit, 0, 0
        self.inventory = []

    def save(self, role, raw, terminal=False):
        if not isinstance(raw, bytes):
            raw = wire(raw)
        reserve = 0 if terminal else 262144
        if self.used + len(raw) > self.limit - reserve:
            raise ProtocolHold("output_cap")
        if self.number >= 511: raise ProtocolHold("artifact_count_cap")
        self.number += 1
        name = "%04d-%s.bin" % (self.number, role)
        path = self.root / name
        with path.open("xb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        pin = {"name": name, "role": role, "sha256": sha(raw), "bytes": len(raw)}
        self.inventory.append(pin)
        self.used += len(raw)
        return pin


def direct_namespace(value):
    try:
        return object.__getattribute__(value, "__dict__")
    except (AttributeError, TypeError):
        return {}


def bridge_response(metadata, raw):
    """Owned delivery seam: accounting does not decide native interpretation."""
    status = metadata.get("http_status")
    if (metadata.get("delivery_disposition") != "complete_safe_http_body_once"
            or metadata.get("raw_available") is not True or metadata.get("capture_complete") is not True
            or type(status) is not int or not 100 <= status <= 599
            or not isinstance(raw, bytes) or len(raw) != metadata.get("raw_bytes")
            or sha(raw) != metadata.get("raw_sha256")):
        raise ProtocolHold("native_delivery_withheld_partial_unsafe_or_unavailable")
    return status, raw, metadata.get("safe_headers", {})


def guard_new_host_request(accounting_holds):
    if accounting_holds:
        raise ProtocolHold("prior_host_accounting_hold_no_new_request")


def load_continuous_v4_guard(plan,root):
    """Load only the exact pinned neutral helper, before importing native code."""
    import importlib.util
    path=Path(root)/'continuous_wire.py'
    expected=plan.get('mechanical_helpers',{}).get('continuous_wire.py')
    if (not expected or path.is_symlink() or not path.is_file()
            or sha(path.read_bytes())!=expected):
        raise ProtocolHold('v4_wire_helper_identity')
    spec=importlib.util.spec_from_file_location('crucis_owned_continuous_wire',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    if module.PROFILE!='controlled-continuous-five-variable/v4':raise ProtocolHold('v4_wire_helper_profile')
    return module.guard


def validate_controlled_input(raw, case, *, wire_guard=None):
    # Explicit opt-in wire guard only. Source/certificate/emission admission is
    # host-side; no evaluator/model/seed helper enters this native-facing worker.
    if case.get('input_profile')=='controlled-continuous-five-variable/v4':
        if (type(case.get('rows')) is not int or case['rows']!=1000
                or case.get('columns')!=['V1','V2','V3','V4','V5'] or wire_guard is None):
            raise ProtocolHold('v4_wire_guard_not_installed')
        try:wire_guard(raw)
        except ValueError as exc:raise ProtocolHold(str(exc)) from exc
        return
    if case.get("input_profile") == "controlled-continuous-five-variable/v3":
        from fractions import Fraction
        import re
        if (type(case.get("rows")) is not int or case["rows"] != 1000
                or case.get("columns") != ["V1", "V2", "V3", "V4", "V5"]
                or type(raw) is not bytes or len(raw) > 225015):
            raise ProtocolHold("unqualified_continuous_case_profile")
        rows = raw.split(b"\n")
        if len(rows) != 1002 or rows[0] != b"V1,V2,V3,V4,V5" or rows[-1] != b"":
            raise ProtocolHold("continuous_input_rows_or_header")
        for line in rows[1:-1]:
            cells = line.split(b",")
            if len(cells) != 5 or any(re.fullmatch(rb"-?[0-9]\.[0-9]{40}5", v) is None for v in cells):
                raise ProtocolHold("continuous_input_decimal_spelling")
            if any(Fraction(v.decode("ascii")).denominator != 2**41 or abs(Fraction(v.decode("ascii"))) >= 5 for v in cells):
                raise ProtocolHold("continuous_input_quantized_value")
        return
    if (case.get("input_profile") != "controlled-binary-five-variable/v1"
            or type(case.get("rows")) is not int or not 1 <= case["rows"] <= 1000
            or case.get("columns") != ["V1", "V2", "V3", "V4", "V5"] or len(raw) > 65536):
        raise ProtocolHold("unqualified_controlled_case_profile")
    try:
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8"))))
        valid = (len(rows) == case["rows"] + 1 and rows[0] == case["columns"]
                 and all(len(row) == 5 and all(x in ("0", "1") for x in row) for row in rows[1:]))
    except (ValueError, UnicodeError):
        valid = False
    if not valid:
        raise ProtocolHold("DEV_input_format")


def validate_controlled_group(pairs):
    columns = ["V1", "V2", "V3", "V4", "V5"]
    if not isinstance(pairs, list) or not 1 <= len(pairs) <= 5:
        raise ProtocolHold("Judge_group_cardinality")
    seen = set()
    main = None
    for pair in pairs:
        if (not isinstance(pair, (tuple, list)) or len(pair) != 2
                or not all(isinstance(x, str) and x in columns for x in pair)):
            raise ProtocolHold("Judge_group_domain")
        left, right = pair
        if columns.index(left) > columns.index(right) or tuple(pair) in seen:
            raise ProtocolHold("Judge_group_order_or_duplicate")
        if main is not None and left != main:
            raise ProtocolHold("Judge_group_main_node")
        main = left
        seen.add(tuple(pair))


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", default="/probe/plan-v1.json")
    parser.add_argument("--scope")
    cli = parser.parse_args()
    if not cli.scope:
        print(json.dumps({"state": "dormant_worker_no_scope", "native_calls": 0})); return
    plan_raw = Path(cli.plan).read_bytes()
    plan = json.loads(plan_raw)
    scope_raw = Path(cli.scope).read_bytes(); scope = json.loads(scope_raw); scope_sha = sha(scope_raw)
    if scope.get("mode") != "fixture" or plan.get("schema") != "crucis.declared_canned_native/v1" or scope.get("plan_sha256") != sha(plan_raw):
        raise ProtocolHold("worker_scope_binding")
    requests_root, responses_root = Path("/requests"), Path("/responses")
    if any(requests_root.iterdir()) or any(responses_root.iterdir()): raise ProtocolHold("spool_not_fresh")
    native, results = Path("/work/native"), Path("/results")
    if (results / "intent.json").exists() or (results / "terminal.json").exists():
        raise ProtocolHold("existing_attempt_cache_only_no_reentry")
    if sha(Path(__file__).read_bytes()) != plan["source_pins"]["worker"]["sha256"]:
        raise ProtocolHold("driver_identity_changed")
    if sys.version_info[:3] != (3, 10, 14) or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise ProtocolHold("runtime_or_flags")
    for name, expected in plan["package_versions"].items():
        if importlib.metadata.version(name) != expected:
            raise ProtocolHold("package_version_changed:" + name)
    source_pins = {row["path"]: row for row in plan["source_members"]}
    if len(source_pins) != len(plan["source_members"]) or len(source_pins) != 282:
        raise ProtocolHold("source_manifest_not_282_unique_members")
    actual_before = {}
    for file in native.rglob("*"):
        if file.is_symlink():
            raise ProtocolHold("source_symlink")
        if file.is_file():
            rel = file.relative_to(native).as_posix()
            actual_before[rel] = sha(file.read_bytes())
    if set(actual_before) != set(source_pins) or any(actual_before[k] != source_pins[k]["sha256"] for k in actual_before):
        raise ProtocolHold("working_source_identity_or_members_changed")
    raw_input = Path("/input/input.csv").read_bytes()
    if sha(raw_input) != plan["case"]["sha256"] or len(raw_input) != plan["case"]["bytes"]:
        raise ProtocolHold("DEV_input_binding")
    v4_guard=(load_continuous_v4_guard(plan,Path('/probe'))
        if plan['case'].get('input_profile')=='controlled-continuous-five-variable/v4' else None)
    validate_controlled_input(raw_input, plan["case"],wire_guard=v4_guard)
    if any(os.environ.get(k) for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NETRC", "SSLKEYLOGFILE")):
        raise ProtocolHold("unsupported_ambient_transport_configuration")
    if os.environ.get("OPENAI_API_KEY") != "crucis-rehearsal-dummy-not-a-real-key" or os.environ.get("LLM_PROVIDER") != "openai" or os.environ.get("LLM_MODEL") != plan["model"]:
        raise ProtocolHold("explicit_canned_environment_binding")
    # Only stdlib mechanical helpers enter the native input mount. Their exact
    # bytes are pinned here; no Crucis evaluator/reference/core package is mounted.
    helper_root = Path("/probe")
    helper_names={"private_actuator.py", "copilot_live_list.py", "fit_budget.py", "copilot_bootstrap_observer.py"}
    if v4_guard is not None:helper_names.add('continuous_wire.py')
    numeric_plan=plan.get('numerical_observer')
    if numeric_plan is not None:
        if (set(numeric_plan)!={'profile','targets'} or numeric_plan['profile']!='crucis.copilot.numeric_observation/v1'
                or plan['case'].get('input_profile') not in ('controlled-continuous-five-variable/v3','controlled-continuous-five-variable/v4')):
            raise ProtocolHold('numeric_observer_explicit_profile')
        helper_names.add('copilot_numeric_observer.py')
    for name, expected in plan["mechanical_helpers"].items():
        if name not in helper_names or sha((helper_root/name).read_bytes()) != expected:
            raise ProtocolHold("mechanical_helper_identity_changed")
    if set(plan["mechanical_helpers"]) != helper_names:
        raise ProtocolHold("mechanical_helper_set")
    # Explicit source directory for joblib children to import owned audit helpers.
    sys.path.insert(0,str(helper_root))
    import private_actuator, copilot_live_list, fit_budget
    from copilot_bootstrap_observer import BootstrapObserver
    control_in = sys.stdin.buffer
    # Keep an actual duplicate of the private output handle, then redirect OS
    # descriptors too: Java/native libraries need not use Python's sys.stdout.
    native_log = (results/"native.log").open("x",encoding="utf-8",buffering=1)
    control_out = private_actuator.redirect_native_output(native_log)
    sys.stdout = native_log; sys.stderr = native_log
    evidence = Evidence(results, plan["limits"]["global_evidence_bytes"])
    actual_stage_pauses = 0
    local_calls = {}; local_call_count = 0
    fit_targets = {}
    for row in plan["fit_observer"]["targets"]:
        path = native/row["path"]
        if sha(path.read_bytes()) != row["sha256"]: raise ProtocolHold("fit_target_source_changed")
        fit_targets[(str(path),row["name"],row["first_line"])] = row["sha256"]
    expected_fit_keys = {(str(native/("causal_discovery/wrappers/"+name+".py")), "fit", first)
        for name,first in (("pc",132),("ges",48),("fci",103),("iambnpc",47),("x_ges",38),("fges",43))}
    if set(fit_targets) != expected_fit_keys or len(plan["fit_observer"]["targets"]) != 6:
        raise ProtocolHold("fit_observer_exact_six_wrapper_profile")
    bootstrap_configuration = dict(plan["fit_observer"]["bootstrap"])
    bootstrap_configuration.update(ledger="/budget/fits.sqlite", workflow=plan["workflow_id"],
        counter_module="fit_budget", source=str(native/bootstrap_configuration["source"]),
        targets=[dict(row,path=str(native/row["path"])) for row in plan["fit_observer"]["targets"]])
    intent = {"plan_sha256": sha(plan_raw), "scope_sha256": scope_sha, "mode": scope["mode"], "case": plan["case"],
              "source_manifest_sha256": sha(wire(plan["source_members"])),
              "scope": "One exposed controlled development case; real native graph code and host-broker replies; no score or population unit",
              "requested_algorithm": "INTENDED_AUTOMATIC_NATIVE_BRANCHING", "development_cutoff": "Judge.forward return observed before caller continuation",
              "source_interventions": ["Native OpenAI factory receives real DefaultHttpxClient with file exchange; host owns actual send admission", "Return observer stops at development graph cutoff"],
              "native_RNG": "Unmodified/unfrozen; no reserve or evaluator seed supplied"}
    with (results / "intent.json").open("xb") as stream:
        stream.write(wire(intent)); stream.flush(); os.fsync(stream.fileno())
    network_events = []
    def no_connect(*args, **kwargs):
        network_events.append({"event": "Python_connect_attempt_denied"})
        raise ProtocolHold("network_boundary")
    socket.socket.connect = no_connect
    socket.socket.connect_ex = no_connect
    socket.create_connection = no_connect
    os.chdir(native)
    sys.path.insert(0, str(native))
    import httpx
    import numpy as np
    import pandas as pd
    from openai import OpenAI as RealOpenAI, DefaultHttpxClient
    import dotenv
    if dotenv.dotenv_values(native / ".env") != {}:
        raise ProtocolHold("owned_dotenv_not_empty")
    def encode(value, depth=0):
        if depth > 7:
            return {"availability": "not_serialized_depth_limit", "type": type(value).__name__}
        if value is None or isinstance(value, (str, bool, int)):
            return value
        if isinstance(value, float):
            return value if math.isfinite(value) else {"nonfinite": "NaN" if math.isnan(value) else ("+Infinity" if value > 0 else "-Infinity")}
        if isinstance(value, np.generic):
            return encode(value.item(), depth + 1)
        if isinstance(value, np.ndarray):
            return {"type": "ndarray", "dtype": str(value.dtype), "shape": list(value.shape), "values": encode(value.tolist(), depth + 1)}
        if isinstance(value, pd.DataFrame):
            return {"type": "DataFrame", "columns": encode(list(value.columns), depth + 1), "index": encode(list(value.index), depth + 1),
                    "dtypes": [str(x) for x in value.dtypes], "values": encode(value.to_numpy(copy=True).tolist(), depth + 1)}
        if isinstance(value, dict):
            return {"type": "dict", "items": [{"key": encode(k, depth + 1), "value": encode(v, depth + 1)} for k, v in value.items()]}
        if isinstance(value, (list, tuple)):
            return [encode(x, depth + 1) for x in value]
        if isinstance(value, enum.Enum):
            ns = direct_namespace(value)
            return {"type": type(value).__module__ + "." + type(value).__qualname__, "name": ns.get("_name_"), "value": encode(ns.get("_value_"), depth + 1)}
        if (type(value).__module__, type(value).__name__) == ("causallearn.graph.Edge", "Edge"):
            ns = direct_namespace(value)
            return {"type": "causallearn.graph.Edge.Edge", "selected_native_edge_members": {k: encode(ns[k], depth + 1) for k in ("node1", "node2", "endpoint1", "endpoint2", "numerical_endpoint_1", "numerical_endpoint_2", "properties") if k in ns}}
        if (type(value).__module__, type(value).__name__) == ("causallearn.graph.GraphNode", "GraphNode"):
            ns = direct_namespace(value)
            return {"type": "causallearn.graph.GraphNode.GraphNode", "name": ns.get("name"), "attributes": encode(ns.get("attributes"), depth + 1)}
        desc = {"type": type(value).__module__ + "." + type(value).__name__, "availability": "opaque_python_object_not_pickled"}
        if type(value).__name__ == "CausalGraph" and type(value).__module__.startswith("causallearn."):
            graph = direct_namespace(value).get("G")
            desc["selected_native_G_graph_view"] = encode(direct_namespace(graph).get("graph"), depth + 1)
        if type(value).__name__ == "GeneralGraph" and type(value).__module__ == "causallearn.graph.GeneralGraph":
            desc["selected_native_graph_view"] = encode(direct_namespace(value).get("graph"), depth + 1)
            ns = direct_namespace(value)
            desc["selected_native_node_order"] = [direct_namespace(node).get("name") for node in ns.get("nodes", [])]
            desc["native_pag"] = ns.get("pag")
        return desc
    def state_view(value):
        ns = direct_namespace(value)
        out = {}
        for key in ("user_data", "statistics", "algorithm", "results"):
            if key not in ns:
                out[key] = {"availability": "not_in_native_namespace"}
            elif ns[key] is None:
                out[key] = None
            else:
                out[key] = {"native_type": type(ns[key]).__module__ + "." + type(ns[key]).__name__, "members": encode(direct_namespace(ns[key]))}
        return out
    def native_frames():
        out, frame = [], sys._getframe(1)
        while frame is not None and len(out) < 96:
            filename = frame.f_code.co_filename
            if filename.startswith(str(native) + os.sep):
                out.append((Path(filename).relative_to(native).as_posix(), frame.f_code.co_name, frame.f_code.co_firstlineno, frame))
            frame = frame.f_back
        return out
    counts = collections.Counter()
    native_counts = collections.Counter()
    constructor_count = 0
    http_attempts = 0
    stage_count = 0
    completed_stages = collections.Counter()
    runtime_prediction_observations = []
    cutoff = False
    accounting_holds, response_deliveries = [], []
    role_limits = plan["role_limits"]
    def role_for(frames):
        for file, name, first, frame in frames:
            if (file, name, first) == ("global_setting/Initialize_state.py", "global_state_initialization", 110):
                return "initialization", None
            if (file, name, first) == ("preprocess/dataset.py", "knowledge_info", 83):
                if frame.f_lineno in range(121, 126): return "domain_knowledge", None
                if frame.f_lineno in range(138, 143): return "user_knowledge", None
                raise ProtocolHold("knowledge_callsite_changed")
            if (file, name, first) == ("causal_discovery/filter.py", "forward", 17):
                return "algorithm_filter", None
            if (file, name, first) == ("causal_discovery/rerank.py", "select_algorithm", 89):
                return "algorithm_rerank", None
            if (file, name, first) == ("causal_discovery/hyperparameter_selector.py", "select_hyperparameters", 89):
                if frame.f_locals.get("selected_algo") not in plan["supported_algorithms"]: raise ProtocolHold("unqualified_hyperparameter_algorithm")
                return "hyperparameters", None
            if (file, name, first) == ("report/report_generation.py", "graph_effect_prompts", 549):
                return "initial_graph_analysis", None
            if (file, name, first) == ("postprocess/judge_functions.py", "call_llm_new", 277):
                group = next((f[3] for f in frames if f[:3] == ("postprocess/judge_functions.py", "check_node_relationship", 344)), None)
                if group is None: raise ProtocolHold("Judge_group_frame_missing")
                pairs = group.f_locals.get("related_pairs")
                validate_controlled_group(pairs)
                key = json.dumps([list(p) for p in pairs], separators=(",", ":"))
                return "Judge_group", key
            if (file, name, first) == ("postprocess/judge_functions.py", "LLM_remove_cycles", 551):
                return "cycle_removal", frame.f_locals.get("message")
        raise ProtocolHold("unknown_native_prompt_role")
    retained_chat_frames = []
    chat_frames_seen = set()
    logical_requests = 0
    def spool_write(path, raw):
        if path.exists():
            if path.read_bytes() != raw: raise ProtocolHold("immutable_spool_changed")
            return
        pending = path.with_name(path.name + ".pending")
        with pending.open("xb") as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        try:
            os.link(pending, path)
        except FileExistsError:
            if path.read_bytes() != raw: raise ProtocolHold("immutable_spool_changed")
        pending.unlink()
    def spool_read(path, maximum):
        if path.is_symlink() or path.stat().st_size > maximum: raise ProtocolHold("response_spool_limit_or_symlink")
        with path.open("rb") as stream: raw = stream.read(maximum + 1)
        if len(raw) > maximum: raise ProtocolHold("response_spool_limit")
        return raw
    class FileTransport(httpx.BaseTransport):
        def handle_request(self, request):
            nonlocal http_attempts, logical_requests
            http_attempts += 1
            raw = request.read()
            if len(raw) > plan["limits"]["body_bytes"]:
                evidence.save("unaccepted-request-prefix", raw[:plan["limits"]["body_bytes"]])
                raise ProtocolHold("native_request_body_limit")
            request_pin = evidence.save("native-request", raw)
            if accounting_holds:
                evidence.save("new-host-request-accounting-held", {"request": request_pin,
                    "new_host_requests": 0, "prior_accounting_holds": accounting_holds})
            guard_new_host_request(accounting_holds)  # Before any request-spool publication.
            if http_attempts > plan["limits"]["file_transport_entries"]: raise ProtocolHold("file_transport_entry_cap")
            if request.method != "POST" or str(request.url) != plan["endpoint"]: raise ProtocolHold("native_endpoint_changed")
            frames = native_frames()
            chat = next((row[3] for row in frames if row[:3] == ("llm/llm_client.py", "chat_completion", 111)), None)
            if chat is None: raise ProtocolHold("native_chat_frame_missing")
            if id(chat) in chat_frames_seen:
                evidence.save("SDK-retry-boundary-denied", {"request": request_pin, "new_host_requests": 0})
                raise ProtocolHold("SDK_automatic_retry_denied")
            chat_frames_seen.add(id(chat)); retained_chat_frames.append(chat)
            logical_requests += 1
            if logical_requests > plan["limits"]["actual_sends"]: raise ProtocolHold("logical_send_cap")
            role, key = role_for(frames)
            counts[role] += 1
            evidence.save("native-role-selection", {"index": logical_requests, "role": role, "role_key": key, "ordinal": counts[role]})
            if counts[role] > role_limits[role]: raise ProtocolHold("operational_role_cap")
            body = json.loads(raw)
            if body.get("model") != plan["model"]: raise ProtocolHold("native_model_changed")
            messages = body.get("messages")
            if isinstance(messages, list):
                contents = [m.get("content") for m in messages if isinstance(m, dict) and isinstance(m.get("content"), str)]
                # Scientific record/comment checks run on the host from these
                # exact saved requests. Never put measurement-only premise or
                # interpretation bytes in the native control-plan mount.
                evidence.save("native-query-reach", {"role": role, "condition": plan["condition"],
                    "exact_initial_query_present": any(plan["native_query"] in value for value in contents),
                    "scope": "Whole declared initial-query substring only; curated-record/comment reach requires host-side review of the raw request. No comprehension or semantic absence claim."})
            if not isinstance(messages, list) or not messages or messages[-1].get("role") != "user" or not isinstance(messages[-1].get("content"), str):
                raise ProtocolHold("native_message_grammar")
            if role == "initialization" and not messages[-1]["content"].startswith("Based on the query that I provided: " + plan["native_query"]):
                raise ProtocolHold("native_initial_query_delivery")
            if role == "Judge_group":
                offsets = []
                for left, right in json.loads(key):
                    needle = "(%s, %s): A or B or C or D: explanations ;" % (left, right)
                    if messages[-1]["content"].count(needle) != 1: raise ProtocolHold("native_group_format_delivery")
                    offsets.append(messages[-1]["content"].index(needle))
                if offsets != sorted(offsets): raise ProtocolHold("native_group_prompt_order")
            if role == "cycle_removal" and messages[-1]["content"] != key:
                raise ProtocolHold("native_cycle_prompt_delivery")
            index = logical_requests
            metadata = {"schema": "crucis-native-broker-request/v1", "index": index,
                "scope_sha256": scope_sha, "plan_sha256": sha(plan_raw), "body_sha256": sha(raw), "body_bytes": len(raw),
                "role": role, "role_key": key,
                "native_frames": [{"file": f, "name": n, "first_line": first, "line": frame.f_lineno} for f, n, first, frame in frames]}
            parser_frames=[frame for f,n,first,frame in frames if (f,n,first)==("postprocess/judge_functions.py","call_llm_new",277)]
            if parser_frames:
                if len(parser_frames)!=1 or id(parser_frames[0]) not in local_calls:
                    raise ProtocolHold("local_parser_occurrence_unestablished")
                metadata["local_call_occurrence"]=local_calls[id(parser_frames[0])]
            meta_raw = wire(metadata)
            spool_write(requests_root / ("request-%04d.body" % index), raw)
            spool_write(requests_root / ("request-%04d.json" % index), meta_raw)
            spool_write(requests_root / ("request-%04d.ready" % index), wire({"metadata_sha256": sha(meta_raw), "body_sha256": sha(raw)}))
            evidence.save("broker-request-committed", {"index": index, "request": request_pin, "metadata_sha256": sha(meta_raw), "scope_sha256": scope_sha})
            ready = responses_root / ("response-%04d.ready" % index)
            while not ready.exists():
                # Linux local backup only; parent owns the Windows shared 480/570/600 clock.
                if time.monotonic() - started >= plan["limits"]["collection_seconds"]:
                    raise ProtocolHold("worker_local_collection_backup")
                time.sleep(0.05)
            marker = json.loads(spool_read(ready, 4096))
            response_meta_raw = spool_read(responses_root / ("response-%04d.json" % index), 65536)
            if marker.get("metadata_sha256") != sha(response_meta_raw): raise ProtocolHold("broker_response_commit_changed")
            response_meta = json.loads(response_meta_raw)
            if response_meta.get("index") != index or response_meta.get("scope_sha256") != scope_sha or response_meta.get("native_sha256") != sha(raw):
                raise ProtocolHold("broker_response_binding_changed")
            if response_meta.get("accounting_state") != response_meta.get("state"):
                raise ProtocolHold("broker_accounting_alias_changed")
            if response_meta.get("accounting_state") != "settled":
                accounting_holds.append({"index": index, "state": response_meta.get("accounting_state"),
                    "reason": response_meta.get("accounting_reason")})
            evidence.save("broker-response-metadata", response_meta)
            response_raw = None
            if response_meta.get("raw_available"):
                response_raw = spool_read(responses_root / ("response-%04d.raw" % index), plan["limits"]["body_bytes"])
                if sha(response_raw) != response_meta.get("raw_sha256") or len(response_raw) != response_meta.get("raw_bytes"):
                    raise ProtocolHold("broker_response_raw_changed")
                evidence.save("provider-response-raw", response_raw)
            status_code, delivered_raw, headers = bridge_response(response_meta, response_raw)
            response_deliveries.append({"index": index, "http_status": status_code,
                "raw_sha256": sha(delivered_raw), "raw_bytes": len(delivered_raw),
                "delivery_disposition": response_meta["delivery_disposition"],
                "accounting_state": response_meta["accounting_state"]})
            evidence.save("native-response-delivery", response_deliveries[-1])
            return httpx.Response(status_code, content=delivered_raw, headers=headers, request=request)
    from llm import LLMClient
    defining_module = sys.modules[LLMClient.__module__]
    retained_clients = []
    def owned_factory(*args, **kwargs):
        nonlocal constructor_count
        constructor_count += 1
        if constructor_count > 32 or "http_client" in kwargs: raise ProtocolHold("SDK_factory_cap_or_unexpected_override")
        client = RealOpenAI(*args, http_client=DefaultHttpxClient(transport=FileTransport()), **kwargs)
        retained_clients.append(client)
        return client
    defining_module.OpenAI = owned_factory
    def validate_HP_admission(algorithm):
        name = algorithm.get("selected_algorithm")
        rule = plan["supported_HP"].get(name)
        supplied = algorithm.get("algorithm_arguments")
        response = algorithm.get("algorithm_arguments_json")
        raw_records = response.get("hyperparameters", {}) if isinstance(response, dict) else {}
        if not isinstance(rule, dict): raise ProtocolHold("unqualified_HP_algorithm_retained")
        if not isinstance(supplied, dict) or not isinstance(raw_records, dict): raise ProtocolHold("HP_admission_shape")
        raw_values = {}
        for key, record in raw_records.items():
            if not isinstance(record, dict) or "value" not in record: raise ProtocolHold("HP_raw_record_shape")
            raw_values[key] = record["value"]
        allowed = set(rule["primary"]) | set(rule["optional"])
        if not set(supplied) <= allowed or not set(raw_values) <= allowed: raise ProtocolHold("HP_unknown_fields_retained")
        effective = {}
        for key, spec in rule["primary"].items():
            value = supplied.get(key, spec["default"])
            valid_type = (type(value) in (int, float) and math.isfinite(value)) if spec["kind"] == "number" else (type(value) is int if spec["kind"] == "integer" else type(value) is str)
            if not valid_type or value not in spec["allowed"]: raise ProtocolHold("HP_outside_source_admitted_CPU_envelope")
            effective[key] = value
        if any(raw_values.get(key) is not None or supplied.get(key) is not None for key in rule["optional"]): raise ProtocolHold("HP_optional_nonnull_retained")
        evidence.save("HP-admission", {"algorithm": name, "raw_supplied": encode(raw_values), "native_primary_arguments": encode(supplied),
            "admission_default_reasoning_only": encode(effective), "native_object_modified": False,
            "scope": "Source-admitted bounded CPU envelope; not every numeric combination dynamically qualified"})
    targets = {
        ("global_setting/Initialize_state.py", "global_state_initialization", 110): "initialized",
        ("global_setting/Initialize_state.py", "load_data", 18): "loaded_data",
        ("main.py", "load_real_world_data", 104): "real_CSV_read",
        ("main.py", "process_user_query", 125): "query_processed",
        ("preprocess/stat_info_functions.py", "stat_info_collection", 819): "statistics_completed",
        ("causal_discovery/filter.py", "forward", 17): "algorithm_filter_completed",
        ("causal_discovery/rerank.py", "runtime_estimate", 121): "runtime_estimates_completed",
        ("causal_discovery/runtime_estimators/runtime_estimator.py", "predict_runtime", 221): "native_runtime_prediction",
        ("causal_discovery/rerank.py", "forward", 15): "algorithm_rerank_completed",
        ("causal_discovery/hyperparameter_selector.py", "forward", 13): "hyperparameters_completed",
        ("causal_discovery/program.py", "forward", 9): "Programming_completed",
        ("causal_discovery/wrappers/pc.py", "fit", 132): "native_PC_fit",
        ("causal_discovery/wrappers/ges.py", "fit", 48): "native_GES_fit",
        ("causal_discovery/wrappers/fci.py", "fit", 103): "native_FCI_fit",
        ("causal_discovery/wrappers/iambnpc.py", "fit", 47): "native_IAMBnPC_fit",
        ("causal_discovery/wrappers/utils/tab_utils.py", "MB2CPDAG", 20): "native_blanket_conversion",
        ("postprocess/judge_functions.py", "bootstrap", 98): "bootstrap_completed",
        ("postprocess/judge_functions.py", "bootstrap_recommend", 221): "bootstrap_recommendations",
        ("postprocess/judge_functions.py", "llm_evaluation_new", 310): "LLM_edits_completed",
        ("postprocess/judge_functions.py", "kci_pruning", 473): "KCI_completed",
        ("postprocess/judge_functions.py", "check_cycle", 564): "cycle_completed",
        ("postprocess/judge.py", "quality_judge", 42): "quality_judge_completed",
        ("postprocess/judge.py", "forward", 133): "postJudge_development_cutoff",
    }
    state_roles = {"initialized", "loaded_data", "statistics_completed", "algorithm_filter_completed", "algorithm_rerank_completed", "hyperparameters_completed", "Programming_completed", "postJudge_development_cutoff"}
    numeric_observer=None
    if numeric_plan is not None:
        from copilot_numeric_observer import NumericObserver,NativeReaders
        expected_numeric={'parser':('main.py','load_real_world_data',104),
            'query':('main.py','process_user_query',125),
            'imputation':('preprocess/stat_info_functions.py','imputation',442),
            'statistics':('preprocess/stat_info_functions.py','stat_info_collection',819)}
        if set(numeric_plan['targets'])!=set(expected_numeric):raise ProtocolHold('numeric_target_roles')
        for role,key in expected_numeric.items():
            t=numeric_plan['targets'][role]
            if ((t.get('path'),t.get('name'),t.get('first_line'))!=key
                    or t.get('sha256')!=source_pins[key[0]]['sha256']):raise ProtocolHold('numeric_target_source')
        numeric_readers=NativeReaders(pd.DataFrame,encode)
        numeric_observer=NumericObserver(native,numeric_plan['targets'],plan['case']['sha256'],
            numeric_readers.read,numeric_readers.parameters,evidence.save)
    def observer(frame, event, arg):
        nonlocal stage_count, cutoff, actual_stage_pauses, local_call_count
        if time.monotonic() - started > 570: raise ProtocolHold("worker_active_clock")
        file = frame.f_code.co_filename
        if not file.startswith(str(native) + os.sep): return
        rel = Path(file).relative_to(native).as_posix()
        key = (rel, frame.f_code.co_name, frame.f_code.co_firstlineno)
        if event == "call" and (file,frame.f_code.co_name,frame.f_code.co_firstlineno) in fit_targets:
            fit_budget.enter("/budget/fits.sqlite",plan["workflow_id"],":".join(map(str,key)))
        if key == ("preprocess/dataset.py", "knowledge_info", 83) and event == "return" and arg is not None:
            actual_stage_pauses += 1
            if actual_stage_pauses != 1 or arg is not frame.f_locals.get("global_state"):
                raise ProtocolHold("knowledge_return_identity_or_reentry")
            accessor = copilot_live_list.LiveKnowledgeList(arg,plan["case"]["columns"])
            evidence.save("knowledge-before",accessor.read())
            private_actuator.serve(accessor,control_in,control_out,sha(Path(__file__).read_bytes()),started+570)
            evidence.save("knowledge-after",accessor.read())
        if key == ("postprocess/judge_functions.py", "bootstrap", 98) and event == "call":
            if frame.f_locals.get("boot_num") != 20 or frame.f_locals.get("parallel") is not True:
                raise ProtocolHold("native_bootstrap_profile_changed")
            original = frame.f_globals.get("bootstrap_iteration")
            if original is None or isinstance(original,BootstrapObserver): raise ProtocolHold("bootstrap_audit_reentry")
            # A mechanical call wrapper, not a change to the original function,
            # random stream, data, arguments, count or native parallelism.
            frame.f_globals["bootstrap_iteration"] = BootstrapObserver(bootstrap_configuration)
        if key in (("causal_discovery/wrappers/pc.py", "fit", 132), ("causal_discovery/wrappers/ges.py", "fit", 48), ("causal_discovery/wrappers/fci.py", "fit", 103), ("causal_discovery/wrappers/iambnpc.py", "fit", 47)) and event in ("call", "return"):
            evidence.save("native-wrapper-parameters", {"event": event, "producer": list(key),
                "actual_wrapper_params": encode(direct_namespace(frame.f_locals.get("self")).get("_params")),
                "scope": "Direct namespace observation, not getter invocation or parameter injection"})
        if key == ("causal_discovery/wrappers/utils/tab_utils.py", "MB2CPDAG", 20) and event == "call":
            evidence.save("native-blanket-conversion-input", {"blankets": encode(frame.f_locals.get("mb_dict")), "scope": "At call before native conversion; no mutation or graph repair"})
        if rel.endswith("causallearn/utils/cit.py") and frame.f_code.co_name == "CIT" and event == "return" and arg is not None:
            evidence.save("native-CIT-factory", {"requested_method": encode(frame.f_locals.get("method")), "returned_type": type(arg).__module__ + "." + type(arg).__name__, "caller_file": frame.f_back.f_code.co_filename if frame.f_back else None, "scope": "Parent-thread observation only, not child tracing or calibration"})
        if event == "call":
            native_counts["%s:%s:%d" % key] += 1
            if rel == "causal_discovery/runtime_estimators/runtime_estimator.py" and frame.f_code.co_name in ("_load_data", "_fit_model", "_handle_new_algorithm"):
                raise ProtocolHold("unexpected_runtime_prior_fit_or_new_algorithm_fallback")
            if key == ("postprocess/judge_functions.py", "call_llm_new", 277):
                parent = frame.f_back
                while parent is not None:
                    if parent.f_code is frame.f_code: raise ProtocolHold("native_parser_recursive_reentry")
                    parent = parent.f_back
                local_call_count += 1
                if local_call_count>20: raise ProtocolHold("local_parser_occurrence_cap")
                local_calls[id(frame)] = plan["workflow_id"]+":local-parser:"+str(local_call_count)
        if event=="return" and key==("postprocess/judge_functions.py","call_llm_new",277):
            occurrence=local_calls.pop(id(frame),None)
            if occurrence is None: raise ProtocolHold("local_parser_return_without_occurrence")
            evidence.save("native-local-parser-return",{"call_occurrence":occurrence,"producer":list(key),
                "native_prompt":frame.f_locals.get("prompt"),"native_text_response":frame.f_locals.get("response"),
                "native_parsed_result":encode(arg),"last_logical_request_index":logical_requests,
                "scope":"Actual return observation; missing/exception result remains unavailable, not native D. Correlate exact saved request metadata and response body separately."})
        if event == "return" and key == ("causal_discovery/runtime_estimators/runtime_estimator.py", "predict_runtime", 221):
            candidate = direct_namespace(frame.f_locals.get("self")).get("algorithm_name")
            numeric = isinstance(arg, (int, float, np.integer, np.floating)) and not isinstance(arg, (bool, np.bool_))
            valid = candidate in plan["supported_algorithms"] and numeric and math.isfinite(float(arg)) and float(arg) >= 0
            observation = {"algorithm": encode(candidate), "observed_return_argument": encode(arg), "finite_nonnegative_real": bool(valid), "scope": "Profile return observation; None may also be exception unwind, not normal-return proof"}
            runtime_prediction_observations.append(observation)
            evidence.save("runtime-prediction-observation", observation)
            if len(runtime_prediction_observations) > 4: raise ProtocolHold("runtime_observation_capacity")
        if event != "return" or key not in targets or arg is None: return
        role = targets[key]
        completed_stages[role] += 1
        stage_count += 1
        if stage_count > 128: raise ProtocolHold("stage_snapshot_cap")
        payload = state_view(arg) if role in state_roles else encode(arg)
        if role == "native_blanket_conversion": payload = {"native_blankets_at_return": encode(frame.f_locals.get("mb_dict")), "native_converted_array": encode(arg)}
        if role == "native_IAMBnPC_fit":
            pool_module = sys.modules.get("joblib.externals.loky.reusable_executor")
            executor = vars(pool_module).get("_executor") if pool_module else None
            pool = direct_namespace(executor).get("_processes")
            evidence.save("native-worker-pool-observation", {"process_keys": sorted(pool) if isinstance(pool, dict) else None, "scope": "Retained native executor metadata; no worker count override or complete child tracing"})
        if role == "native_runtime_prediction": payload = {"algorithm": direct_namespace(frame.f_locals.get("self")).get("algorithm_name"), "seconds": encode(arg)}
        evidence.save("native-stage", {"sequence": stage_count, "role": role, "producer": list(key), "value": payload})
        if role in ("initialized", "algorithm_filter_completed", "algorithm_rerank_completed", "hyperparameters_completed"):
            algorithm = direct_namespace(direct_namespace(arg).get("algorithm"))
            observed = algorithm.get("selected_algorithm")
            statistics = direct_namespace(direct_namespace(arg).get("statistics"))
            if role == "initialized" and (statistics.get("time_series") is True or statistics.get("heterogeneous") is True):
                raise ProtocolHold("unqualified_time_or_heterogeneous_branch_retained")
            if observed is not None and observed not in plan["supported_algorithms"]:
                raise ProtocolHold("unqualified_realized_algorithm_retained")
            candidates = algorithm.get("algorithm_candidates")
            if role == "algorithm_filter_completed" and isinstance(candidates, dict) and any(name not in plan["supported_algorithms"] for name in candidates):
                raise ProtocolHold("unqualified_candidate_runtime_action_retained")
            if role == "hyperparameters_completed":
                validate_HP_admission(algorithm)
        if role == "postJudge_development_cutoff":
            if actual_stage_pauses != 1: raise ProtocolHold("required_knowledge_boundary_missing")
            order = list(arg.user_data.processed_data.columns)
            if order != plan["case"]["columns"]: raise ProtocolHold("native_cutoff_order_changed")
            for field in ("revised_graph", "converted_graph"):
                value = direct_namespace(arg.results).get(field)
                if not isinstance(value,np.ndarray) or value.shape != (5,5) or value.dtype.hasobject:
                    raise ProtocolHold("native_cutoff_matrix_unavailable")
                stream = io.BytesIO(); np.save(stream,value,allow_pickle=False)
                body = evidence.save("cutoff-"+field+"-npy",stream.getvalue())
                evidence.save("cutoff-matrix-binding",{"field":field,"artifact":body,"domain_order":order,"dtype":str(value.dtype),"shape":[5,5],"cutoff":"Judge.forward normal return"})
            cutoff = True
            raise DevelopmentCutoff()
    status, failure, main_attempts = "held", None, 0
    try:
        import main as native_main
        if sha(Path(native_main.__file__).read_bytes()) != source_pins["main.py"]["sha256"]:
            raise ProtocolHold("imported_main_identity")
        for module_name in ("causallearn.search.ConstraintBased.FCI", "CBD.MBs.IAMBnPC", "causal_discovery.wrappers.utils.tab_utils"):
            module = sys.modules.get(module_name)
            path = Path(vars(module).get("__file__", "")) if module else None
            if path is None or not path.is_file(): raise ProtocolHold("dependency_origin_unavailable")
            raw = path.read_bytes()
            evidence.save("native-dependency-origin", {"module": module_name, "file": str(path), "sha256": sha(raw), "bytes": len(raw), "scope": "Actual native import precedence, not forced vendoring"})
            if not path.is_relative_to(native) or sha(raw) != source_pins[path.relative_to(native).as_posix()]["sha256"]:
                raise ProtocolHold("dependency_origin_outside_qualified_owned_sources")
        sys.argv = [str(native / "main.py"), "--data-file", "/input/input.csv", "--simulation_mode", "offline", "--data_mode", "real", "--initial_query", plan["native_query"]]
        args = native_main.parse_args()
        evidence.save("native-parsed-args", encode(vars(args)))
        if numeric_observer is not None:
            if sys.gettrace() is not None:raise ProtocolHold('numeric_existing_trace_not_owned')
            sys.settrace(numeric_observer.trace)
        sys.setprofile(observer)
        main_attempts += 1
        native_main.main(args)
        raise ProtocolHold("native_returned_without_declared_cutoff")
    except DevelopmentCutoff:
        status = "native_postJudge_graph_captured_development_only"
    except BaseException as exc:
        failure = {"type": type(exc).__name__, "traceback": traceback.format_exc(limit=24)}
    finally:
        sys.setprofile(None)
        if numeric_observer is not None:sys.settrace(None)
    if numeric_observer is not None:
        numeric_summary=numeric_observer.summary()
        evidence.save('numeric-summary',numeric_summary)
        if not numeric_summary['complete']:
            status='held_numeric_observation_incomplete'
    changed = []
    for rel, pin in source_pins.items():
        path = native / rel
        if not path.is_file() or sha(path.read_bytes()) != pin["sha256"]: changed.append(rel)
    if changed:
        status = "held_source_members_changed"
    try:
        generated = 0
        for path in native.rglob("*"):
            if path.is_file() and path.relative_to(native).as_posix() not in source_pins:
                rel = path.relative_to(native).as_posix()
                generated += 1
                if generated > 128 or path.is_symlink() or not (rel.startswith("output/") or rel == "causal_discovery/context/hp_rerank_prompt_test.txt") or path.stat().st_size > 4194304:
                    status = "held_unregistered_or_oversize_native_output"
                    evidence.save("native-file-withheld", {"native_relative_path": rel, "availability": "uncollected_unregistered_symlink_or_cap", "body_retained": False})
                    continue
                pin = evidence.save("native-generated-file", path.read_bytes())
                evidence.save("native-file-binding", {"native_relative_path": rel, "artifact": pin})
    except BaseException as exc:
        status = "held_native_output_collection"
        failure = failure or {"type": type(exc).__name__, "traceback": traceback.format_exc(limit=16)}
    if status == "native_postJudge_graph_captured_development_only":
        required = {"initialized", "loaded_data", "real_CSV_read", "query_processed", "statistics_completed", "algorithm_filter_completed", "algorithm_rerank_completed", "hyperparameters_completed", "Programming_completed", "bootstrap_completed", "bootstrap_recommendations", "LLM_edits_completed", "KCI_completed", "cycle_completed", "quality_judge_completed", "postJudge_development_cutoff"}
        if any(completed_stages[name] != 1 for name in required):
            status = "held_required_native_stage_or_role_missing"
    selected_stage_acceptance = {"cutoff_observed": cutoff, "source_members_unchanged": not changed,
        "mode": scope["mode"], "native_branch_not_coerced": True,
        "scope": "Common forward-return graph-stage evidence; initialization may cause early returns inside filter/rerank, and model requests/runtime calls remain conditional native outcomes"}
    terminal = {"state": status, "scope_sha256": scope_sha, "plan_sha256": sha(plan_raw), "mode": scope["mode"], "selected_stage_acceptance": selected_stage_acceptance, "cutoff_observed": cutoff, "failure": failure, "source_changes": changed,
        "file_transport_entries": http_attempts, "logical_host_requests": logical_requests, "role_counts": dict(counts), "SDK_factory_entries": constructor_count,
        "accounting_holds_observed": accounting_holds, "complete_safe_native_deliveries": response_deliveries,
        "native_function_calls_during_main_under_owned_source_only": dict(native_counts), "completed_stages": dict(completed_stages), "stage_snapshots": stage_count, "runtime_prediction_observations": runtime_prediction_observations,
        "network_guard_events": network_events, "elapsed_seconds": time.monotonic() - started,
        "provider_calls": 0, "native_main_call_attempts": main_attempts, "independent_scientific_units": 0,
        "usage_and_cost": "Canned requests only; no actual provider cost",
        "not_supported": ["native model efficacy", "benefit/harm score", "population result", "automatic-selection efficacy across native menu", "scientific endpoint adoption", "complete Python object serialization or universal OS isolation"],
        "artifacts": evidence.inventory}
    terminal_raw = wire(terminal)
    if evidence.used + len(terminal_raw) > plan["limits"]["global_evidence_bytes"]:
        status = "held_terminal_output_cap"
        terminal_raw = wire({"state": status, "artifacts": evidence.inventory, "failure": "large terminal withheld", "cutoff_observed": cutoff})
    with (results / "terminal.json").open("xb") as stream:
        stream.write(terminal_raw); stream.flush(); os.fsync(stream.fileno())
    print(json.dumps({"state": status, "callbacks": http_attempts, "cutoff": cutoff, "failure": failure}, sort_keys=True))
    sys.stdout.flush(); sys.stderr.flush()
    native_log.flush(); native_log.close()
    os._exit(0 if status == "native_postJudge_graph_captured_development_only" else 2)


if __name__ == "__main__":
    main()
