"""Focused native timer delivery and finish regression; no import I/O."""
from bridge_business_globals import timeout_and_finish


def run(s, f):
    gaps = {}
    timeout_and_finish(s, gaps)
    if gaps:
        raise AssertionError(f'Timer smoke has unverified contracts: {gaps}')
    return {'closes': ['SV.setTimeout', 'SV.finish'],
            'scope': 'One native timer event, acknowledgement, collector release and immediate native finish observation'}
