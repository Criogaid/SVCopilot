"""Independently inspect retained process-loopback audio and raw SDK evidence."""
import argparse
import copy
import hashlib
import json
import wave
from pathlib import Path

import numpy as np

from probe_factory_arities import file_projection
from verify_owner_publication import content, filetime, sha
from verify_retake import verify_diagnostic_layout
from verify_write_scenarios import verify_native_steps

ROOT = Path(__file__).resolve().parents[1]
LABELS = ('audio-initial', 'audio-fixture-loaded', 'audio-fixture-seek-zero',
          'audio-fixture-play', 'audio-fixture-pause', 'audio-fixture-seek-restored',
          'audio-fixture-final', 'audio-final')


def _wave_samples(path):
    """Read the fixture/recorder's ordinary PCM16 WAV using its own header."""
    with wave.open(str(path), 'rb') as source:
        channels, width, rate, frames, compression, _ = source.getparams()
        if width != 2 or compression != 'NONE' or channels < 1 or rate < 1:
            raise ValueError('Expected ordinary PCM16 WAV')
        data = source.readframes(frames)
    if len(data) != frames * channels * width:
        raise ValueError('Truncated PCM16 WAV frames')
    samples = np.frombuffer(data, dtype='<i2').astype(np.float64) / 32768
    return rate, channels, width, samples.reshape(-1, channels)


def analyze_wave(path):
    """Measure the strongest one-second window, independently per WAV bytes.

    Frequencies are channel-wise dominant non-DC FFT bins. Band ratios are
    Hann-windowed spectral power in each fixture target's +/-6Hz band divided
    by all non-DC spectral power. Capture format is reported as observed; it
    does not identify the host output-device format.
    """
    rate, channels, width, samples = _wave_samples(path)
    frames = len(samples)
    result = {'rate': rate, 'channels': channels, 'width': width, 'frames': frames,
              'finite': bool(np.isfinite(samples).all()), 'peak': [], 'rms': [],
              'frequencies': [], 'band_ratios': []}
    if not result['finite']:
        return result
    if not frames:
        result.update(window_start=0, window_frames=0, peak=[0.0] * channels,
                      rms=[0.0] * channels, frequencies=[0.0] * channels,
                      band_ratios=[{'997': 0.0, '1499': 0.0} for _ in range(channels)])
        return result
    length = min(rate, frames)
    energy = np.mean(np.square(samples), axis=1)
    cumulative = np.concatenate(([0.0], np.cumsum(energy)))
    start = int(np.argmax(cumulative[length:] - cumulative[:-length]))
    window = samples[start:start + length]
    result['window_start'] = start
    result['window_frames'] = length
    result['peak'] = np.max(np.abs(window), axis=0).tolist()
    result['rms'] = np.sqrt(np.mean(np.square(window), axis=0)).tolist()
    bins = np.fft.rfftfreq(length, 1.0 / rate)
    spectrum = np.fft.rfft((window - np.mean(window, axis=0)) * np.hanning(length)[:, None], axis=0)
    power = np.square(np.abs(spectrum))
    power[0] = 0
    for channel in range(channels):
        total = float(np.sum(power[:, channel]))
        result['frequencies'].append(float(bins[int(np.argmax(power[:, channel]))]) if total else 0.0)
        result['band_ratios'].append({str(target): float(np.sum(
            power[np.abs(bins - target) <= 6, channel]) / total) if total else 0.0
            for target in (997, 1499)})
    return result


def semantic(snapshot):
    value = content(snapshot)
    value.pop('sessionActive', None)
    # Transport changes and audio-thread counters are observed separately;
    # they are not part of the complete tracks/TimeAxis/current/history model.
    value.pop('playbackRead', None)
    return value


def verify_fixture(sample, fixture, audio, check):
    candidates = [track for track in sample['tracks'] if track['mainRef']['isInstrumental']]
    check('one independently selected saved instrumental track', len(candidates) == 1)
    expected = copy.deepcopy(sample)
    track = copy.deepcopy(candidates[0])
    track.update(name='Process audio diagnostic', dispOrder=0, groups=[], renderEnabled=True)
    track['mixer'].update(gainDecibel=0.0, pan=0.0, mute=False, solo=False)
    track['mainRef']['audio'].update(filename=Path(audio['source_wav']).name, duration=6,
                                    bpm=0.0, alternativeBPMs=[], beatLocations=[])
    track['mainRef'].update(blickOffset=0, blickAbsoluteBegin=0, blickAbsoluteEnd=-1,
                            pitchOffset=0, mute=False)
    check('independent instrumental has no singer assignment or notes',
          not track['mainRef']['database']['name'] and not track['mainGroup']['notes'])
    check('synthetic project has a fresh UUID', isinstance(fixture['uuid'], str)
          and fixture['uuid'] != sample['uuid'])
    empty = next(copy.deepcopy(item) for item in sample['tracks']
                 if not item['mainRef']['isInstrumental'] and not item['mainGroup']['notes'])
    empty.update(groups=[], dispOrder=1)
    expected.update(uuid=fixture['uuid'], tracks=[track, empty], library=[])
    check('entire synthetic fixture differs only by declared diagnostic fields', fixture == expected)
    check('relative audio source resolves to retained WAV',
          (Path(audio['fixture_path']).parent / track['mainRef']['audio']['filename']).resolve()
          == Path(audio['source_wav']).resolve())


def verify_captures(audio, capture_build, run, steps, check, report):
    expected = analyze_wave(audio['source_wav'])
    report['source_analysis'] = expected
    check('independent exact six-second stereo PCM16 source',
          (expected['rate'], expected['channels'], expected['width'], expected['frames'])
          == (48000, 2, 2, 288000) and expected['finite'] and audio['source_seconds'] == 6)
    check('source channel frequencies and energy are independent known tones',
          expected['frequencies'] == [997.0, 1499.0]
          and all(expected['band_ratios'][i][str(hz)] > .99
                  and .1 < expected['rms'][i] < .2 and .19 < expected['peak'][i] < .21
                  for i, hz in enumerate((997, 1499))))
    captures = audio['captures']
    check('one paused control and one playing process recording',
          [row['label'] for row in captures] == ['audio-paused', 'audio-playing'])
    report['capture_analysis'] = []
    for row, seconds in zip(captures, (1, 6)):
        label = row['label']
        check(label + ' exact process-tree capture command', row['argv'] == [
            capture_build['output']['path'], '--pid', str(run['pid']), '--filetime',
            str(run['creation_filetime']), '--seconds', str(seconds), '--out', row['wav']])
        check(label + ' separate capture child completed without termination',
              type(row['child_pid']) is int and row['child_pid'] > 0 and row['child_pid'] != run['pid']
              and row['exit'] == 0 and not row.get('capture_child_terminated', False))
        events = [json.loads(line) for line in row['stdout'].splitlines()]
        check(label + ' actual two-event stdout', len(events) == 2
              and [event['event'] for event in events] == ['ready', 'final']
              and events == [row['ready'], row['final']])
        ready, final = events
        check(label + ' exact recorded process identity and capture-only format',
              ready['pid'] == final['pid'] == run['pid']
              and ready['filetime'] == final['filetime'] == run['creation_filetime']
              and ready['mode'] == 'include_target_process_tree'
              and [ready['captureRate'], ready['channels'], ready['bits']] == [48000, 2, 16])
        check(label + ' successful stop, final identity, activation and cleanup',
              final['status'] == 'captured' and final['hresult'] == final['stopHresult'] == 0
              and all(final[key] is True for key in ('identityMatched', 'identityAliveFinal',
                  'ready', 'activationCompleted', 'wavFinalized', 'cleanup'))
              and final['activationPending'] is False)
        check(label + ' retained raw WAV hash', sha(row['wav']) == row['wav_sha256'])
        observed = analyze_wave(row['wav'])
        report['capture_analysis'].append({'label': label, **observed})
        check(label + ' actual complete PCM16 WAV matches capture counts',
              (observed['rate'], observed['channels'], observed['width']) == (48000, 2, 2)
              and observed['finite'] and observed['frames'] == final['frames']
              and final['bytes'] == final['frames'] * 4
              and Path(row['wav']).stat().st_size == 44 + final['bytes']
              and 0 <= final['frames'] <= seconds * 48000)
        if label == 'audio-paused':
            check('paused control has no audible source', max(observed['peak']) < 1e-4)
        else:
            check('playing capture contains a full non-silent second', observed['window_frames'] == 48000
                  and all(value > .01 for value in observed['rms']))
            check('actual recorded stereo frequencies and target bands match source', all(
                abs(observed['frequencies'][i] - expected['frequencies'][i]) <= 6
                and observed['band_ratios'][i][str(int(expected['frequencies'][i]))] >= .8
                for i in range(2)))
            _, _, _, samples = _wave_samples(row['wav'])
            tail_peak = float(np.max(np.abs(samples[-min(2400, len(samples)):])))
            report['capture_analysis'][-1]['last_50ms_peak'] = tail_peak
            check('observed final 50ms after pause is silent within one-LSB tolerance', tail_peak < 1e-4)
            play = steps['audio-fixture-play']['playbackControl']
            pause = steps['audio-fixture-pause']['playbackControl']
            check('actual C play and pause occur during the ready capture interval',
                  ready['startTicks'] <= play['tickBefore'] <= play['tickAfter']
                  <= pause['tickBefore'] <= pause['tickAfter']
                  <= ready['startTicks'] + final['elapsedMs'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('live', 'build-report', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--identity-rejection-report', type=Path,
                        help='Retained wrong-FILETIME capture refusal, without running a capture')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT / 'captures') or out.exists():
        raise ValueError('Use a new output directory under captures')
    out.mkdir(parents=True)
    for name in ('verify_process_audio.py', 'verify_retake.py', 'verify_owner_publication.py',
                 'verify_write_scenarios.py', 'probe_factory_arities.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'limits': [
        'One separate known instrumental fixture and exact-PID-tree Windows process-loopback recording.',
        'PCM48000/stereo16 describes the capture file, not the host device or internal stream format.',
        'No voicebank synthesis, microphone/all-process capture, offline render or arbitrary playback lifetime proof.']}

    def read(path):
        path = Path(path)
        raw = path.read_bytes()
        report['inputs'][str(path.resolve())] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw.rstrip(b'\0'))

    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition:
            raise AssertionError(label)

    try:
        build = read(args.build_report)
        check('successful frozen product build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(row['exit'] == 0
              and sha(row['log']) == row['log_sha256'] for row in build['commands']))
        for category in ('sources', 'before', 'outputs'):
            check('retained complete build ' + category, all(
                sha(args.build_report.parent / category / row['path']) == row['sha256']
                for row in build[category]))
        run = read(args.live / 'report.json')
        check('completed restored workflow', run['status'] == 'passed_host_process_audio'
              and run['restored'] is True and run['pending_remote_completion'] is False)
        retained = []
        for row in run['inputs']:
            check('retained producer input ' + row['path'], sha(row['path']) == row['sha256'])
            retained.append(read(row['path']))
        owners = [x for x in retained if isinstance(x, dict) and x.get('status') == 'deployed_and_open_readback_passed']
        helpers = [x for x in retained if isinstance(x, dict) and 'features' in x and 'outputs' in x]
        captures = [x for x in retained if isinstance(x, dict) and x.get('status') == 'compiled'
                    and 'source' in x and 'output' in x]
        check('one retained owner, native helper and capture build', len(owners) == len(helpers) == len(captures) == 1)
        owner, helper, capture_build = owners[0], helpers[0], captures[0]
        check('exact detached host identity', owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and owner['new_pid'] == run['pid'] and owner['after'] == run['identity']
              and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10)
        check('same deployed product', sha(args.build_report.parent / 'outputs/adapter/dwmapi.dll')
              == owner['installed_after_sha256'])
        verify_diagnostic_layout(run['diagnostic_layout'], build, helper, run, check)
        compiled = {row['path']: row['sha256'] for row in build['sources']}
        product = {path: digest for path, digest in run['sources'].items() if path.startswith(('sdk/', 'adapter/'))}
        check('complete unchanged executed product sources', bool(product) and all(
            compiled.get(path) == digest for path, digest in product.items() if path != 'sdk/backend/live/sv_layout.h'))
        for row in build['sources']:
            path = row['path']
            if (path.startswith(('sdk/', 'adapter/'))
                    and not path.startswith(('sdk/tests/', 'adapter/tests/'))
                    and path != 'sdk/backend/live/sv_layout.h'):
                check('unchanged maintained product source ' + path, sha(ROOT / path) == row['sha256'])
        check('four unchanged product artifacts', {row['path'] for row in build['outputs']} == {
            'adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/libsv_mock.a', 'sdk/lib/sv_mock.dll'}
            and all(sha(ROOT / row['path']) == row['sha256'] for row in build['outputs']))
        roles = {'tools/probe_sdk_product.py': 'tool.py', 'tools/exercise_process_audio.py': 'exercise_process_audio.py',
                 'tools/probe_factory_arities.py': 'probe_factory_arities.py'}
        check('explicit producer source roles', set(run['sources']) == set(product) | set(roles))
        for path, snapshot in roles.items():
            check('frozen executed producer ' + path, sha(args.live / snapshot) == run['sources'][path])
        check('successful playback/timeaxis native helper', helper['status'] == 'passed'
              and {'playback', 'timeaxis'} <= set(helper['features'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256']
                      for row in helper['sources'] + helper['outputs']))
        check('strict successful capture build and retained executable', bool(capture_build['commands'])
              and all(row['exit'] == 0 and sha(row['log']) == row['log_sha256'] for row in capture_build['commands'])
              and all(sha(row.get('snapshot', row['path'])) == row['sha256']
                      for row in (capture_build['source'], capture_build['output'])))
        check('sample source and test-copy unchanged', all(
            sha(owner['fixture'][key]) == owner['fixture']['sha256'] for key in ('source', 'copy')))
        sample = read(owner['fixture']['source'])
        audio = read(args.live / 'audio.json')
        check('producer audio summary matches retained raw report', audio == run['process_audio'])
        check('synthetic project and source WAV unchanged', sha(audio['fixture_path']) == audio['fixture_sha256']
              and sha(audio['source_wav']) == audio['source_wav_sha256'])
        fixture = read(audio['fixture_path'])
        verify_fixture(sample, fixture, audio, check)
        check('exact native stage labels', [row['label'] for row in run['steps']] == list(LABELS))
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative original image', hashlib.sha256(image).hexdigest()
              == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        gate = read(ROOT / 'captures/revalidation-20261020/product-controls/live-v2/controls-final-request.json')['ranges']
        queries = {}
        for row in run['steps']:
            label = row['label']
            check(label + ' retained request/output hashes', sha(row['request']) == row['request_sha256']
                  and sha(row['output']) == row['output_sha256'])
            query = queries[label] = read(row['request'])
            check(label + ' complete existing control static gate', query['ranges'] == gate)
            check(label + ' no retake/pitch reader or model write requested',
                  query.get('playbackRead') is True and not query.get('retakesRead') and not query.get('pitchControlsRead')
                  and query['action'] in ('read', 'seek', 'control'))
        steps = verify_native_steps(run, read, check, image)
        for label, step in steps.items():
            is_sample = label in ('audio-initial', 'audio-final')
            saved = sample if is_sample else fixture
            expected_path = owner['fixture']['copy'] if is_sample else audio['fixture_path']
            check(label + ' exact fixture path', Path(queries[label]['expectedPath']).resolve() == Path(expected_path).resolve())
            for phase in ('before', 'after'):
                state = step[phase]
                file_projection(state, saved, lambda name, ok: check(label + ' ' + phase + ' ' + name, ok))
                check(label + ' ' + phase + ' independent TimeAxis', state['timeaxis']['tempo'] == saved['time']['tempo']
                      and [{k: v for k, v in entry.items() if k != 'positionBlick'}
                           for entry in state['timeaxis']['meter']] == saved['time']['meter'])
                check(label + ' ' + phase + ' clean history',
                      [state['history'][key] for key in ('count', 'cursor', 'stampMismatch')] == [0, 0, False])
            check(label + ' full captured model/history unchanged by playback', semantic(step['before']) == semantic(step['after']))
        check('complete original sample restored', semantic(steps['audio-initial']['after']) == semantic(steps['audio-final']['after']))
        check('complete synthetic model preserved', semantic(steps['audio-fixture-loaded']['after'])
              == semantic(steps['audio-fixture-final']['after']))
        for label, action, key, query_value in (
            ('audio-fixture-seek-zero', 'seek', 'playbackSeek', {'target': 'valid', 'bits': 0}),
            ('audio-fixture-play', 'control', 'playbackControl', {'target': 'valid', 'operation': 'play'}),
            ('audio-fixture-pause', 'control', 'playbackControl', {'target': 'valid', 'operation': 'pause'}),
            ('audio-fixture-seek-restored', 'seek', 'playbackSeek', {'target': 'valid', 'bits': 0})):
            value = steps[label][key]
            check(label + ' exact real C worker request', queries[label]['action'] == action
                  and queries[label][key] == query_value and value['thread'] == steps[label]['worker']
                  != steps[label]['guiBefore'] and value['status'] == 0)
            if key == 'playbackControl':
                check(label + ' actual C completion/state', value['called'] is True and value['completed'] is True
                      and value['operation'] == query_value['operation'] and value['target'] == 'valid'
                      and value['statusAfter'] == int(query_value['operation'] == 'play'))
            else:
                check(label + ' actual C zero head', value['inputBits'] == value['headAfterBits'] == 0)
        for label in ('audio-initial', 'audio-fixture-loaded', 'audio-fixture-final', 'audio-final'):
            check(label + ' only read action', queries[label]['action'] == 'read')
        verify_captures(audio, capture_build, run, steps, check, report)
        if args.identity_rejection_report:
            rejection = read(args.identity_rejection_report)
            argv = rejection['argv']
            check('identity rejection only changes expected creation time and new output path', argv == [
                capture_build['output']['path'], '--pid', str(run['pid']), '--filetime',
                str(run['creation_filetime'] + 1), '--seconds', '1', '--out', argv[-1]])
            events = [json.loads(line) for line in rejection['stdout'].splitlines()]
            check('identity rejection exits with one final event before capture', rejection['exit'] == 1
                  and len(events) == 1 and events[0]['event'] == 'final')
            refused = events[0]
            check('actual mismatched FILETIME rejected before activation/output',
                  refused['status'] == 'error' and refused['stage'] == 'identity'
                  and refused['hresult'] == -2147024809 and refused['pid'] == run['pid']
                  and refused['filetime'] == run['creation_filetime']
                  and all(refused[key] is False for key in ('identityMatched', 'ready',
                      'activationCompleted', 'activationPending', 'wavFinalized'))
                  and refused['cleanup'] is True and refused['frames'] == refused['bytes'] == 0
                  and rejection['output_exists'] is False and not Path(argv[-1]).exists())
        calls = []
        for index, row in enumerate(run['calls'], 1):
            query, response = row['request'], json.loads(row['response'])
            check('actual RPC envelope ' + str(index), row['http_status'] == 200
                  and query['id'] == response['id'] == index and response.get('jsonrpc') == '2.0'
                  and 'result' in response and 'error' not in response)
            check('only fixture/session support RPC ' + str(index), query['method'] in {
                'sv_get_project_info', 'session.status', 'session.finish', 'ui.open_project'})
            if query['method'] == 'session.finish':
                check('actual session notification finish ' + str(index), response['result'].get('ok') is True)
            calls.append((query, response['result']))
        opens = [(query['params'], value) for query, value in calls if query['method'] == 'ui.open_project']
        check('exact native fixture open and original sample restore', [q for q, _ in opens] == [
            {'path': audio['fixture_path']}, {'path': owner['fixture']['copy']}]
            and all(v['status'] == 'ok' for _, v in opens))
        statuses = [value for query, value in calls if query['method'] == 'session.status']
        check('actual final session inactive without published model/callback owners',
              bool(statuses) and statuses[-1]['active'] is False
              and steps['audio-final']['after']['sessionActive'] is False)
        report['status'] = 'passed_host_process_audio_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


if __name__ == '__main__':
    main()
