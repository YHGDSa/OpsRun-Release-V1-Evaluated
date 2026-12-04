"""Trusted single-host approval controller. No planner access, no write retries.

SQLite serializes claims; an intent survives crashes and is never redispatched.
The DB and controller inputs belong to the trusted operator, not hostile users.
"""
import copy
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from eval.fixtures.lifecycle import validate_registration, registration_hash
from opsrun.diagnose import decide


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def code_version():
    root = Path(__file__).resolve().parents[1]
    return {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in
            ('opsrun/repair.py', 'opsrun/model_graph.py', 'opsrun/diagnose.py',
             'opsrun/tools.py', 'opsrun/model_client.py', 'runbooks/diagnosis.md')}


def supported(result):
    try:
        proposal = result['raw_proposal']
        ids = proposal['evidence_ids']
        evidence = result['evidence']
        return (result['conclusion'] == proposal['conclusion'] == 'dependency_stopped'
                and result['stop_reason'] == 'completed' and not result['planning_error']
                and all(result[k] is True for k in ('citation_ids_legal', 'content_rule_supported',
                                                    'observation_rule_supported'))
                and bool(ids) and len({e['evidence_id'] for e in evidence}) == len(evidence)
                and set(ids).issubset({e['evidence_id'] for e in evidence})
                and decide([e for e in evidence if e['evidence_id'] in ids]) == 'dependency_stopped')
    except (KeyError, TypeError, ValueError):
        return False


class Repair:
    def __init__(self, database, backend, registration, state, oracle, clock=time.time):
        self.database = str(database)
        self.backend, self.reg, self.state, self.oracle = backend, registration, state, oracle
        self.clock = clock
        with self.tx() as db:
            db.execute('CREATE TABLE IF NOT EXISTS actions (id TEXT PRIMARY KEY, payload TEXT NOT NULL, '
                       'digest TEXT NOT NULL, status TEXT NOT NULL, approval TEXT, receipt TEXT, verification TEXT, '
                       'dispatch_count INTEGER NOT NULL DEFAULT 0)')
            db.execute('CREATE UNIQUE INDEX IF NOT EXISTS one_binding ON actions(json_extract(payload, "$.binding_sha256"))')

    @contextmanager
    def tx(self):
        db = sqlite3.connect(self.database, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA synchronous=FULL')
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def binding(self):
        validate_registration(self.reg)
        if (self.state['registration_sha256'] != registration_hash(self.reg)
                or self.state['quarantined'] or self.state['status'] not in ('ready', 'fault')):
            raise ValueError('invalid state binding')
        target = self.state['containers']['dependency']['id']
        if not re.fullmatch('[0-9a-f]{64}', target):
            raise ValueError('full dependency ID required')
        return {'registration_sha256': registration_hash(self.reg), 'daemon_id': self.reg['daemon_id'],
                'run_id': self.state['run_id'], 'project': self.reg['project'],
                'sandbox': self.reg['sandbox'], 'network_id': self.state['network_id'],
                'containers': self.state['containers'], 'images': self.state['images'],
                'marker_sha256': digest(self.state['marker'])}

    def prepare(self, result, task_id, ttl=3600):
        if not supported(result):
            return {'status': 'not_eligible', 'action_id': None}
        if not task_id or not 60 <= ttl <= 86400:
            raise ValueError('task ID and bounded approval lifetime required')
        binding = self.binding()
        resources = self.backend.validate(self.reg, self.state, time.monotonic() + 15)
        if resources['dependency']['running']:
            return {'status': 'no_op', 'action_id': None}
        now = self.clock()
        payload = {'action_id': uuid.uuid4().hex, 'task_id': task_id,
                   'diagnosis_run_id': result['run_id'], 'diagnosis_sha256': digest(result),
                   'diagnosis': copy.deepcopy(result), 'binding': binding,
                   'binding_sha256': digest(binding), 'code_version': code_version(),
                   'action': 'start_dependency',
                   'parameters': {'container_id': self.state['containers']['dependency']['id']},
                   'created_at': now, 'expires_at': now + ttl}
        payload['parameters_sha256'] = digest(payload['parameters'])
        with self.tx() as db:
            if db.execute("SELECT 1 FROM actions WHERE status IN ('intent','unknown')").fetchone():
                raise ValueError('unresolved write requires reconciliation')
            prior = db.execute('SELECT id FROM actions WHERE json_extract(payload,"$.binding_sha256")=?',
                               (payload['binding_sha256'],)).fetchone()
            if prior:
                return self.view(prior['id'], db)
            db.execute('INSERT INTO actions(id,payload,digest,status) VALUES(?,?,?,?)',
                       (payload['action_id'], json.dumps(payload), digest(payload), 'pending'))
            return self.view(payload['action_id'], db)

    def row(self, db, action_id):
        row = db.execute('SELECT * FROM actions WHERE id=?', (action_id,)).fetchone()
        if row is None:
            raise ValueError('unknown action')
        payload = json.loads(row['payload'])
        if digest(payload) != row['digest'] or payload['action_id'] != action_id:
            raise ValueError('request integrity mismatch')
        return row, payload

    def view(self, action_id, db=None):
        if db is None:
            with self.tx() as connection:
                return self.view(action_id, connection)
        row, p = self.row(db, action_id)
        verification = json.loads(row['verification']) if row['verification'] else None
        if verification is not None:
            # Oracle marker/body stays in the private DB, outside the approval view.
            verification['samples'] = [{k: s[k] for k in ('matches', 'status', 'running') if k in s}
                                       for s in verification.get('samples', [])]
        return {'action_id': action_id, 'status': row['status'], 'request_sha256': row['digest'],
                'task_id': p['task_id'], 'diagnosis_run_id': p['diagnosis_run_id'],
                'conclusion': p['diagnosis']['conclusion'], 'action': p['action'],
                'target_id': p['parameters']['container_id'], 'project': p['binding']['project'],
                'diagnosis_sha256': p['diagnosis_sha256'], 'expires_at': p['expires_at'],
                'approval': json.loads(row['approval']) if row['approval'] else None,
                'receipt': json.loads(row['receipt']) if row['receipt'] else None,
                'verification': verification}

    def decide(self, action_id, request_sha256, decision, source):
        if decision not in ('approve', 'reject') or not source:
            raise ValueError('explicit decision and source required')
        with self.tx() as db:
            row, p = self.row(db, action_id)
            if request_sha256 != row['digest']:
                raise ValueError('approval request mismatch')
            if row['status'] != 'pending':
                return self.view(action_id, db)
            if self.clock() >= p['expires_at']:
                status = 'expired'
            else:
                status = 'approved' if decision == 'approve' else 'rejected'
            approval = {'decision': decision, 'source': source, 'at': self.clock(),
                        'expires_at': p['expires_at'], 'request_sha256': row['digest']}
            db.execute('UPDATE actions SET status=?,approval=? WHERE id=?',
                       (status, json.dumps(approval), action_id))
            return self.view(action_id, db)

    def dispatch(self, action_id):
        # Claim and durable intent commit before touching Docker. Other callers see intent.
        with self.tx() as db:
            row, p = self.row(db, action_id)
            if row['status'] != 'approved':
                return self.view(action_id, db)
            try:
                if db.execute("SELECT 1 FROM actions WHERE id<>? AND status IN ('intent','unknown')",
                              (action_id,)).fetchone():
                    raise ValueError('another write is unresolved')
                if db.execute('SELECT COALESCE(SUM(dispatch_count),0) FROM actions').fetchone()[0] >= 1:
                    raise ValueError('single-start batch budget exhausted')
                approval = json.loads(row['approval'])
                if (approval['decision'] != 'approve' or approval['request_sha256'] != row['digest']
                        or self.clock() >= p['expires_at'] or p['binding'] != self.binding()
                        or p['code_version'] != code_version() or not supported(p['diagnosis'])
                        or digest(p['diagnosis']) != p['diagnosis_sha256']
                        or p['action'] != 'start_dependency'
                        or p['parameters'] != {'container_id': self.state['containers']['dependency']['id']}
                        or digest(p['parameters']) != p['parameters_sha256']):
                    raise ValueError('approval or target binding changed')
                resources = self.backend.validate(self.reg, self.state, time.monotonic() + 15)
                status = 'no_op' if resources['dependency']['running'] else 'intent'
            except Exception as exc:
                status = 'blocked'
                db.execute('UPDATE actions SET receipt=? WHERE id=?',
                           (json.dumps({'precheck_error': type(exc).__name__}), action_id))
            db.execute('UPDATE actions SET status=? WHERE id=?', (status, action_id))
            if status == 'intent':
                db.execute('UPDATE actions SET dispatch_count=1 WHERE id=?', (action_id,))
        if status == 'intent':
            try:
                self.backend.action('start', p['parameters']['container_id'], time.monotonic() + 15)
            except Exception as exc:
                self.record(action_id, 'unknown', {'error': type(exc).__name__})
            else:
                self.record(action_id, 'returned', {'start_returned': True, 'at': self.clock()})
        return self.view(action_id)

    def record(self, action_id, status, receipt):
        with self.tx() as db:
            db.execute('UPDATE actions SET status=?,receipt=? WHERE id=? AND status="intent"',
                       (status, json.dumps(receipt), action_id))

    def verify(self, action_id):
        with self.tx() as db:
            row, p = self.row(db, action_id)
            if row['status'] != 'returned':
                return self.view(action_id, db)
            try:
                if p['binding'] != self.binding():
                    raise ValueError('binding changed before postcheck')
                check = self.oracle.check(self.reg, self.state, 'recovered', time.monotonic() + 30).to_dict()
            except Exception as exc:
                check = {'passed': False, 'error': type(exc).__name__}
            db.execute('UPDATE actions SET status=?,verification=? WHERE id=?',
                       ('verified' if check['passed'] else 'unverified', json.dumps(check), action_id))
            return self.view(action_id, db)

    def reconcile(self, action_id):
        with self.tx() as db:
            row, p = self.row(db, action_id)
            if row['status'] not in ('intent', 'unknown'):
                return self.view(action_id, db)
            if p['binding'] != self.binding():
                raise ValueError('cannot reconcile changed binding')
            resources = self.backend.validate(self.reg, self.state, time.monotonic() + 15)
            receipt = json.loads(row['receipt']) if row['receipt'] else {}
            receipt['reconciliation'] = {'at': self.clock(), 'running': resources['dependency']['running'],
                                         'attribution': 'unknown; never replay or claim exactly once'}
            db.execute('UPDATE actions SET status="unknown",receipt=? WHERE id=?',
                       (json.dumps(receipt), action_id))
            return self.view(action_id, db)
