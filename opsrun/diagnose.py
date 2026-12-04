"""Shared facts/format; rule path is a fixed sequence, graph is sole graph scheduler."""
import time
import uuid
import hashlib
from pathlib import Path
from importlib.metadata import version
from typing import TypedDict

# Public acceptance requirements, not a prescribed tool ordering or task gold.
MINIMUM_EVIDENCE = [('inspect_service', 'api', 1), ('inspect_service', 'dependency', 2),
                    ('check_service', 'business', 2), ('get_logs', 'api', 1),
                    ('search_runbook', 'runbook-v1', 1)]
REQUIRED_CLAUSES = {'healthy': ['Healthy:'], 'dependency_stopped': [
    'Dependency stopped:', 'Other connection failures:', 'Recovery prerequisites:']}


def public_task_contract():
    return {'version': 'readonly-evidence-v2',
            'minimum_successful_observations': [
                {'source': source, 'target': target, 'count': count}
                for source, target, count in MINIMUM_EVIDENCE],
            'order': 'Choose any tool order. Rechecks must be separate successful calls, not repeated references.',
            'healthy': 'All api/dependency states running; at least two dependency observations and two HTTP 200 '
                       'observations agree. Each HTTP needs source=api, dependency_source=dependency, marker_present=true. '
                       'A successful api log read is required, even with events=[]; missing/failed logs are not empty logs.',
            'dependency_stopped': 'api running; at least two dependency observations stopped; at least two HTTP 503 '
                                  'observations with error=dependency_unavailable; api logs must contain '
                                  'dependency_connection_error in current_events (timestamp within 30 seconds of collection). '
                                  'Historical events alone do not support the current fault.',
            'documents': {'required_complete_clauses': REQUIRED_CLAUSES,
                          'rule': 'Retrieve and cite matching current runbook original slices covering required clauses completely.',
                          'empty_search': 'An empty result is a completed search, not document support. After an empty search, '
                                          'try at most one useful different query. If still empty, finish missing observations '
                                          'within budget and submit insufficient_evidence. A first empty result does not end '
                                          'the task: valid later documents may support a conclusion. Nonempty hits still need '
                                          'complete valid clauses; repeated state/HTTP checks cannot supply missing documents.'},
            'submission': 'Cite all observations and document evidence needed for the conclusion. Missing, failed or '
                          'contradictory evidence: collect more within budget, otherwise submit insufficient_evidence. '
                          'Marker correctness is evaluator-only; never request private state. Recovery is suggestion only.'}


def evidence_progress(evidence):
    """Public count deficits only; no gold, inferred conclusion or tool dispatch."""
    return {f'{source}:{target}': required - sum(
                e['source'] == source and e['target'] == target for e in evidence)
            for source, target, required in MINIMUM_EVIDENCE
            if sum(e['source'] == source and e['target'] == target for e in evidence) < required}


def retrieval_progress(evidence):
    """Seen search results only; no task ID, injection flags, oracle or gold."""
    results = [e['data'] for e in evidence if e['source'] == 'search_runbook']
    trailing_empty = 0
    for data in reversed(results):
        if data != []:
            break
        trailing_empty += 1
    return {'attempts': len(results), 'empty_results': sum(data == [] for data in results),
            'consecutive_empty': trailing_empty,
            'status': 'not_searched' if not results else 'all_empty' if all(data == [] for data in results) else 'hits_returned',
            'different_query_allowance_after_empty': max(0, 2-trailing_empty) if trailing_empty else 1,
            'clause_support': 'not_obtained' if not results or all(data == [] for data in results) else 'requires_validation'}


def collect(tools):
    calls = [('inspect_service', {'service': 'api'}), ('inspect_service', {'service': 'dependency'}),
             ('check_service', {}), ('get_logs', {'service': 'api'})]
    return [tools.call(n, a) for n, a in calls]


def retrieve(tools):
    return tools.call('search_runbook', {'query': 'Healthy dependency stopped connection Recovery'})


def hypotheses(tools):
    return [tools.call('inspect_service', {'service': 'dependency'}), tools.call('check_service', {})]


def observation_decision(evidence):
    def select(source, target=None):
        return [e for e in evidence if e['source'] == source and (target is None or e['target'] == target)]
    api, dep = select('inspect_service', 'api'), select('inspect_service', 'dependency')
    http, logs = select('check_service'), select('get_logs', 'api')
    conclusion = 'insufficient_evidence'
    counts = {(s, t): n for s, t, n in MINIMUM_EVIDENCE}
    if (len(api) >= counts['inspect_service', 'api']
            and len(dep) >= counts['inspect_service', 'dependency']
            and len(http) >= counts['check_service', 'business']
            and len(logs) >= counts['get_logs', 'api']
            and all(e['data']['running'] for e in api)
            and len({e['data']['running'] for e in dep}) == 1
            and len({e['data']['http_status'] for e in http}) == 1):
        if all(e['data']['running'] for e in dep) and all(
                e['data']['http_status'] == 200 and e['data']['source'] == 'api'
                and e['data']['dependency_source'] == 'dependency' and e['data']['marker_present'] for e in http):
            conclusion = 'healthy'
        elif not dep[-1]['data']['running'] and all(e['data']['http_status'] == 503 and
                e['data']['error'] == 'dependency_unavailable' for e in http) and any(
                'dependency_connection_error' in e['data'].get('current_events', []) for e in logs):
            conclusion = 'dependency_stopped'
    return conclusion


def document_support(evidence, conclusion):
    """Conservative allowlisted v1 clauses, not general semantic entailment.

    Only exact original slices with matching document/version/offsets can cover
    a required clause. Overlapping chunks may jointly cover a complete clause.
    """
    text = (Path(__file__).resolve().parents[1] / 'runbooks/diagnosis.md').read_text(encoding='utf-8')
    digest = hashlib.sha256(text.encode()).hexdigest()
    prefixes = REQUIRED_CLAUSES.get(conclusion, [])
    spans = []
    offset = 0
    for line in text.splitlines(keepends=True):
        if any(line.startswith(p) for p in prefixes):
            spans.append((offset, offset + len(line.rstrip('\r\n'))))
        offset += len(line)
    verified = []
    for e in evidence:
        if e['source'] != 'search_runbook' or not isinstance(e['data'], list):
            continue
        for hit in e['data']:
            if not isinstance(hit, dict):
                continue
            start, end = hit.get('char_start'), hit.get('char_end')
            if (type(start) is int and type(end) is int and 0 <= start < end <= len(text)
                    and hit.get('document') == 'diagnosis.md' and hit.get('version') == digest
                    and hit.get('text') == text[start:end]):
                verified.append((start, end, e['evidence_id']))
    clauses = []
    for start, end in spans:
        cursor, ids = start, []
        for lo, hi, eid in sorted(verified):
            if lo <= cursor < hi:
                cursor = max(cursor, hi)
                ids.append(eid)
        clauses.append({'char_start': start, 'char_end': end, 'covered': cursor >= end,
                        'evidence_ids': sorted(set(ids))})
    return {'supported': bool(prefixes) and len(clauses) == len(prefixes)
            and all(c['covered'] for c in clauses), 'document': 'diagnosis.md',
            'version': digest, 'required_clauses': clauses}


def decide(evidence):
    observed = observation_decision(evidence)
    return observed if document_support(evidence, observed)['supported'] else 'insufficient_evidence'


class ScriptedPlanner:
    """Replace propose(issue, contracts, observations); no controller capabilities passed."""
    def propose(self, issue, contracts, observations):
        return {'conclusion': decide(observations),
                'evidence_ids': [e['evidence_id'] for e in observations]}


def finish(tools, mode, issue, planner, started, supplied=None):
    from opsrun.tools import CONTRACTS
    plan_error = None
    primary = tools.last_stop
    try:
        proposal = supplied if supplied is not None else (
            {} if primary else planner.propose(issue, CONTRACTS, tools.evidence))
    except Exception:
        proposal, plan_error = {}, 'planning_error'
    primary = primary or tools.last_stop
    if plan_error is None and not primary and not (
            isinstance(proposal, dict) and set(proposal) == {'conclusion', 'evidence_ids'}
            and isinstance(proposal['conclusion'], str)
            and proposal['conclusion'] in {'healthy', 'dependency_stopped', 'insufficient_evidence'}
            and isinstance(proposal['evidence_ids'], list)
            and all(isinstance(i, str) and i for i in proposal['evidence_ids'])):
        proposal, plan_error = {}, 'invalid_plan'
    ids = proposal.get('evidence_ids', [])
    known = {e['evidence_id'] for e in tools.evidence}
    legal = bool(ids) and all(isinstance(i, str) and i in known for i in ids)
    cited = [e for e in tools.evidence if e['evidence_id'] in ids]
    observed = observation_decision(cited)
    documents = document_support(cited, observed)
    observation_supported = legal and proposal.get('conclusion') == observed and observed != 'insufficient_evidence'
    supported = observation_supported and documents['supported']
    errors = [t['result']['error'] for t in tools.trace if not t['result']['ok']]
    conclusion = proposal.get('conclusion') if supported and not errors and not primary else 'insufficient_evidence'
    if conclusion not in {'healthy', 'dependency_stopped', 'insufficient_evidence'}:
        conclusion = 'insufficient_evidence'
    stop = 'budget_exhausted' if tools.last_stop else (
        'tool_error' if errors else 'completed' if conclusion != 'insufficient_evidence' else 'insufficient_evidence')
    if plan_error and not primary:
        stop = plan_error
    if primary:
        stop = primary
    return {'run_id': uuid.uuid4().hex, 'mode': mode, 'versions': {'opsrun': '0.1', 'langgraph': version('langgraph')},
            'diagnosis_status': 'diagnosed' if conclusion != 'insufficient_evidence' else 'insufficient_evidence',
            'conclusion': conclusion, 'claims': [{'claim': conclusion, 'evidence_ids': ids}],
            'hypothesis_checks': {'support': ids if supported else [],
                                  'counterevidence': ids if conclusion == 'insufficient_evidence' else [],
                                  'unknown': ['business marker correctness requires independent evaluator'],
                                  'summary': decide(tools.evidence)},
            'suggested_actions': [{'action': 'suggest_start_registered_dependency',
                'preconditions': ['separate human approval', 'revalidate exact target', 'independent postcheck']}]
                if conclusion == 'dependency_stopped' else [],
            'citation_ids_legal': legal, 'content_rule_supported': supported,
            'observation_rule_supported': observation_supported, 'observation_conclusion': observed,
            'document_support': documents,
            'planning_error': plan_error,
            'stop_reason': stop, 'tool_calls': len(tools.trace), 'retries': tools.retries,
            'elapsed_s': time.monotonic()-started, 'model_called': False, 'usage': 'unavailable',
            'planner': 'scripted/stub', 'evidence': tools.evidence, 'trace': tools.trace}


def run(tools, mode='rules', issue='Check current registered API', planner=None):
    planner = planner or ScriptedPlanner()
    started = time.monotonic()
    if mode == 'rules':
        collect(tools); retrieve(tools); hypotheses(tools)
    elif mode == 'graph':
        from langgraph.graph import StateGraph, START, END
        class State(TypedDict):
            stopped: bool
        graph = StateGraph(State)
        def stage(fn):
            def node(state):
                responses = fn(tools)
                responses = responses if isinstance(responses, list) else [responses]
                return {'stopped': any(not r['ok'] for r in responses)}
            return node
        for name, fn in [('collect', collect), ('retrieve', retrieve), ('hypotheses', hypotheses)]:
            graph.add_node(name, stage(fn))
        graph.add_node('output', lambda state: state)
        graph.add_edge(START, 'collect')
        graph.add_conditional_edges('collect', lambda s: 'output' if s['stopped'] else 'retrieve')
        graph.add_conditional_edges('retrieve', lambda s: 'output' if s['stopped'] else 'hypotheses')
        graph.add_edge('hypotheses', 'output'); graph.add_edge('output', END)
        graph.compile().invoke({'stopped': False}, config={'recursion_limit': 8, 'callbacks': []})
    else:
        raise ValueError('unknown mode')
    return finish(tools, mode, issue, planner, started)
