"""Fixture teardown is separate from Agent repair outcomes."""
def cleanup_fixture(fixture, unresolved_write=False):
    result = {'reset': None, 'recovered': None, 'cleanup': None, 'quarantined': False}
    if unresolved_write:
        result['quarantined'] = True
        return result
    state = fixture.state
    if state['status'] in ('ready', 'fault', 'invalid_response') and not state['quarantined']:
        try:
            fixture.reset()
            result['reset'] = 'returned'
            check = fixture.verify('recovered')
            result['recovered'] = check.to_dict()
            if not check.passed:
                raise RuntimeError('recovery check failed')
        except Exception as exc:
            result['reset'] = type(exc).__name__
            if isinstance(exc, TimeoutError):
                result['quarantined'] = True
                return result
    if (state.get('containers') and state.get('network_id') and state['status'] in
            ('ready', 'fault', 'invalid_response', 'operation_failed', 'reset_failed')):
        try:
            fixture.cleanup()
            result['cleanup'] = 'returned'
        except Exception as exc:
            result['cleanup'] = type(exc).__name__
            result['quarantined'] = True
    return result
