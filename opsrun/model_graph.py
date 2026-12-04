"""Single decision/tool cycle scheduled exclusively by LangGraph."""
import copy
import json
import time
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from opsrun.tools import CONTRACTS
from opsrun.diagnose import finish, MINIMUM_EVIDENCE
from opsrun.model_client import ModelBudgetError


class State(TypedDict):
    stop: str
    decision: dict
    steps: int


def run_model(tools, client, issue='Check current registered API', max_steps=20, repair=None, task_id=None):
    if client is None:
        raise ValueError('model client required; no stub fallback')
    started = time.monotonic()
    decisions, seen = [], {}
    proposal, planning_error = None, None

    def plan(state):
        nonlocal planning_error
        if not tools.available():
            return {'stop': tools.last_stop}
        if state['steps'] >= max_steps:
            return {'stop': 'budget_exhausted'}
        try:
            decision = client.request(issue, copy.deepcopy(CONTRACTS), copy.deepcopy(tools.evidence),
                                      tools.end-time.monotonic())
        except ModelBudgetError:
            return {'stop': 'budget_exhausted'}
        except Exception as exc:
            planning_error = type(exc).__name__
            return {'stop': tools.last_stop or 'planning_error'}
        decisions.append(copy.deepcopy(decision))
        if not client.app_controls and client.tokens > client.config['max_total_tokens']:
            return {'stop': 'budget_exhausted'}
        if not tools.available():
            return {'stop': tools.last_stop}
        if not isinstance(decision, dict) or decision.get('type') not in ('tool', 'diagnosis'):
            return {'stop': 'invalid_plan'}
        if decision['type'] == 'tool':
            if set(decision) != {'type', 'name', 'args'} or not isinstance(decision['name'], str) or not isinstance(decision['args'], dict):
                return {'stop': 'invalid_plan'}
        elif set(decision) != {'type', 'proposal'}:
            return {'stop': 'invalid_plan'}
        key = json.dumps(decision, sort_keys=True)
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 2:
            return {'stop': 'loop_detected'}
        return {'decision': decision, 'steps': state['steps']+1}

    def execute(state):
        d = state['decision']
        result = tools.call(d['name'], d['args'])
        if not result['ok']:
            return {'stop': tools.last_stop or ('invalid_tool_or_parameters' if
                    result['error'] == 'invalid_tool_or_parameters' else 'tool_error')}
        if not tools.available():
            return {'stop': tools.last_stop}
        return {}

    def submit(state):
        nonlocal proposal
        proposal = state['decision']['proposal']
        return {}

    final_result = None

    def finalize(state):
        nonlocal final_result
        primary = state['stop'] or tools.last_stop
        if primary:
            tools.stop(primary)
        class Submitted:
            def propose(self, *args): return proposal
        result = finish(tools, 'model' if client.real else 'stub', issue, Submitted(), started, supplied=proposal)
        result['planning_error'] = planning_error or result['planning_error']
        metadata = client.metadata()
        result.update(model_called=metadata['model_called'], usage=metadata['usage'], model=metadata,
                      planner='single-model' if client.real else 'injected/stub')
        result['raw_proposal'] = proposal if proposal is not None else next(
            (d.get('proposal') for d in reversed(decisions) if isinstance(d, dict) and d.get('type') == 'diagnosis'), None)
        result['raw_decisions'] = decisions
        result['validation'] = {k: result[k] for k in ['citation_ids_legal', 'content_rule_supported',
                                'observation_rule_supported', 'observation_conclusion', 'document_support']}
        result['validation']['structure_valid'] = (state['stop'] != 'invalid_plan'
                                                   and result['planning_error'] != 'invalid_plan')
        result['validation']['rejected_tool'] = state['stop'] == 'invalid_tool_or_parameters'
        evidence = tools.evidence
        required = MINIMUM_EVIDENCE
        result['validation']['missing'] = [f'{source}:{target}:{n}' for source, target, n in required
            if sum(e['source'] == source and e['target'] == target for e in evidence) < n]
        result['validation']['contradictions'] = []
        for source, target, field in [('inspect_service', 'dependency', 'running'),
                                       ('inspect_service', 'api', 'running'), ('check_service', 'business', 'http_status')]:
            values = {e['data'].get(field) for e in evidence if e['source'] == source and e['target'] == target}
            if len(values) > 1:
                result['validation']['contradictions'].append(f'{source}:{target}:{field}')
        result['final_result'] = {k: result[k] for k in ['conclusion', 'diagnosis_status', 'stop_reason', 'suggested_actions']}
        result['independent_score'] = 'NOT RUN; evaluator only'
        final_result = result
        return {}

    def request_repair(state):
        if repair is not None:
            final_result["repair"] = repair.prepare(final_result, task_id)
        return {}

    graph = StateGraph(State)
    graph.add_node('plan', plan); graph.add_node('tool', execute); graph.add_node('submit', submit)
    graph.add_edge(START, 'plan')
    graph.add_conditional_edges('plan', lambda s: 'finalize' if s['stop'] else
                               ('tool' if s['decision']['type'] == 'tool' else 'submit'))
    graph.add_conditional_edges('tool', lambda s: 'finalize' if s['stop'] else 'plan')
    graph.add_node('finalize', finalize)
    graph.add_node('repair_request', request_repair)
    graph.add_edge('submit', 'finalize')
    graph.add_edge('finalize', 'repair_request')
    graph.add_edge('repair_request', END)
    state = graph.compile().invoke({'stop': '', 'decision': {}, 'steps': 0},
                                    config={'recursion_limit': max_steps*2+8, 'callbacks': []})
    return final_result


def resume_repair(repair, action_id):
    """Resume approved control flow without reentering model diagnosis."""
    class RepairState(TypedDict):
        action: dict
    graph = StateGraph(RepairState)
    graph.add_node("dispatch", lambda s: {"action": repair.dispatch(action_id)})
    graph.add_node("verify", lambda s: {"action": repair.verify(action_id)})
    graph.add_edge(START, "dispatch")
    graph.add_conditional_edges("dispatch", lambda s: "verify" if s["action"]["status"] == "returned" else END)
    graph.add_edge("verify", END)
    return graph.compile().invoke({"action": {}}, config={"callbacks": []})["action"]
