"""Observe one real official print in the host-owned console, without input."""
import secrets
import struct


def console(snapshot):
    state = snapshot['consoleRead']
    for key in ('modeSuccess', 'screenSuccess', 'boundsValid', 'headerStable', 'readComplete'):
        if state.get(key) is not True:
            raise AssertionError('Console output is not independently readable: ' + repr(state))
    if state.get('readHandleClosed') is not True:
        raise AssertionError('The diagnostic console read handle was not closed')
    for attempt in state['readAttempts']:
        if attempt.get('acquired') and (('closed' in attempt and attempt['closed'] is not True) or
                ('closed' not in attempt and attempt['handle'] != state['readHandle'])):
            raise AssertionError('A diagnostic console handle remains owned')
    if state['fileType'] != 2 or not state['mode'] & 1 or state['clippedWidth']:
        raise AssertionError('Require a complete processed console output buffer')
    info = struct.unpack('<hhhhHhhhhhh', bytes.fromhex(state['infoHex']))
    if list(info[:4]) != [state[key] for key in ('width', 'height', 'cursorX', 'cursorY')]:
        raise AssertionError('Console dimensions/cursor disagree with raw WinAPI bytes')
    rows = {}
    for row in state['tailRows']:
        raw = bytes.fromhex(row['utf16Hex'])
        text = raw.decode('utf-16-le', errors='strict')
        if (row['success'] is not True or row['count'] != state['columnsRead'] or
                len(raw) != 2 * row['count'] or row['text'] != text or row['error'] != 0):
            raise AssertionError('Incomplete console character read')
        rows[row['y']] = text
    return state, rows


def run(s, f):
    handle = s.stdout_sink['before']['handle']
    query = {'handle': handle}
    before_native = s.native_operation('business-print-before', consoleRead=query)
    before, rows = console(before_native['after'])
    marker = 'SV2_BIZ_' + secrets.token_hex(4)
    x, y = before['cursorX'], before['cursorY']
    if x + len(marker) >= before['width'] or y + 1 >= before['height']:
        raise AssertionError('The chosen print must fit one line without wrapping or scrolling')
    if any(marker in text for text in rows.values()):
        raise AssertionError('Fresh marker unexpectedly exists before the native call')
    s.report['print_business'] = {'marker': marker, 'handle': handle, 'beforeLabel': 'business-print-before'}
    s.save()
    returned = s.call('SV.print', [marker])
    after_native = s.native_operation('business-print-after', consoleRead=query)
    after, changed = console(after_native['before'])
    expected_row = rows[y][:x] + marker + rows[y][x + len(marker):]
    common = sorted(set(rows) & set(changed) - {y})
    actual = {'handle': after['handle'], 'width': after['width'], 'height': after['height'],
              'cursor': [after['cursorX'], after['cursorY']], 'printedRow': changed[y],
              'otherRows': [changed[key] for key in common]}
    expected = {'handle': handle, 'width': before['width'], 'height': before['height'],
                'cursor': [0, y + 1], 'printedRow': expected_row,
                'otherRows': [rows[key] for key in common]}
    oracle = 'explicit fresh ASCII input; host-owned Windows console raw UTF16 characters/cursor before and after; no input, redirect or hook'
    s.expect('SV.print', returned, None, 'official print returns VOID', oracle)
    s.expect('SV.print', actual, expected, 'exact delivered text and processed newline preserve surrounding output', oracle, dimension='effect')
    for key in ('tracks', 'timeaxis', 'current', 'history'):
        s.expect('SV.print', after_native['before'][key], before_native['after'][key],
                 'print preserves complete native ' + key, oracle, dimension='effect')
    s.report['print_business'].update(completed=True, afterLabel='business-print-after')
    return {'closes': ['SV.print'], 'marker': marker,
            'scope': 'one real stdout string and newline; no persistent log/console UI API added'}
