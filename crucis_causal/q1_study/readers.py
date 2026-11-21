"""Selected Native syntax readers. Decoding does not establish claim meaning."""
from dataclasses import dataclass
from crucis_causal.execution.model import ExecutionError
from crucis_causal.systems.copilot_interpretation import decode_converted,decode_raw_fci
from crucis_causal.measurement import judgment,point


@dataclass(frozen=True)
class GraphReading:
    variables: tuple
    family: str
    capture: str
    adjacency: tuple
    direct_candidates: tuple
    held: tuple


def copilot_graph(matrix,order,*,encoding,capture):
    if capture not in ('complete','committed_subset'):raise ExecutionError('study.capture_unavailable')
    decoder={'copilot_converted':decode_converted,'raw_fci':decode_raw_fci}.get(encoding)
    if decoder is None:raise ExecutionError('study.reader_unqualified')
    decoded=decoder(matrix,order)
    if any(decoded.diagonal):raise ExecutionError('study.self_edge_outside_question')
    rows=[];direct=[];held=[]
    for p in decoded.pairs:
        answer=p.reported_adjacency
        if capture!='complete' and answer=='no':answer='unresolved'
        rows.append((p.left,p.right,answer))
        direct.extend(p.directed_entries)
        if p.family in ('mixed_unqualified','incomplete_endpoint_pair'):held.append((p.left,p.right))
    return GraphReading(decoded.order,encoding,capture,tuple(rows),tuple(direct),tuple(held))


def s1_adjacency(output,domain,pairs,*,capture):
    return judgment.graph_adjacency(output,domain,pairs,capture)


def s1_local(output,domain,propositions,target,candidates,*,capture,query=None):
    return judgment.local_parents(output,domain,propositions,target,candidates,capture,query=query)


def s1_order(output,domain):return point.strict_sequence(output,domain)


def s1_probability(output,event,outcome,budget,*,prospective,order):
    return point.forecast_loss(output,event,outcome,budget,prospective=prospective,order=order)
