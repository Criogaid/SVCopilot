"""Known instrumental output through actual C controls and PID-scoped WASAPI."""
import copy
import hashlib
import json
from pathlib import Path
import queue
import subprocess
import threading
import time
import uuid
import wave

import numpy as np


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def exercise(native, rpc, same, check, sample, out, build, pid, creation, retain):
    same('capture executable compiled', build['status'], 'compiled')
    for row in (build['source'], build['output']):
        same('frozen capture bytes', sha(row.get('snapshot', row['path'])), row['sha256'])
    check('strict capture compile succeeded', bool(build['commands']) and all(row['exit'] == 0 for row in build['commands']))
    executable = Path(build['output']['path'])
    folder = out / 'instrumental-fixture'
    folder.mkdir()
    source_wav = folder / '997-left-1499-right.wav'
    rate, seconds = 48000, 6
    times = np.arange(rate * seconds, dtype=np.float64) / rate
    signal = np.column_stack([0.2 * np.sin(2 * np.pi * hz * times) for hz in (997, 1499)])
    # A short taper makes source boundaries deterministic without clicks.
    ramp = np.minimum(np.minimum(times / 0.02, (seconds - times) / 0.02), 1)
    pcm = np.rint(signal * ramp[:, None] * 32767).astype('<i2')
    with wave.open(str(source_wav), 'wb') as stream:
        stream.setparams((2, 2, rate, len(pcm), 'NONE', 'not compressed'))
        stream.writeframes(pcm.tobytes())
    fixture = copy.deepcopy(sample)
    candidates = [track for track in fixture['tracks'] if track['mainRef']['isInstrumental']]
    same('one saved instrumental schema', len(candidates), 1)
    track = candidates[0]
    track.update(name='Process audio diagnostic', dispOrder=0, groups=[], renderEnabled=True)
    track['mixer'].update(gainDecibel=0.0, pan=0.0, mute=False, solo=False)
    track['mainRef']['audio'].update(filename=source_wav.name, duration=seconds, bpm=0.0, alternativeBPMs=[], beatLocations=[])
    track['mainRef'].update(blickOffset=0, blickAbsoluteBegin=0, blickAbsoluteEnd=-1, pitchOffset=0, mute=False)
    check('instrumental fixture has no singer or notes', not track['mainRef']['database']['name'] and not track['mainGroup']['notes'])
    # The native loader inserts a vocal Track when none exists. Copy one with
    # an empty main group and omit its library references. Database fields are
    # preserved; there are no notes and this is not a voice synthesis test.
    empty = next(copy.deepcopy(item) for item in sample['tracks']
                 if not item['mainRef']['isInstrumental'] and not item['mainGroup']['notes'])
    empty.update(groups=[], dispOrder=1)
    fixture.update(uuid=str(uuid.uuid4()), tracks=[track, empty], library=[])
    fixture_path = folder / 'Process audio diagnostic.svp'
    fixture_path.write_bytes(json.dumps(fixture, ensure_ascii=False, separators=(',', ':')).encode('utf8') + b'\0')
    result = dict(fixture_path=str(fixture_path), fixture_sha256=sha(fixture_path), source_wav=str(source_wav),
                  source_wav_sha256=sha(source_wav), captures=[], source_seconds=seconds,
                  reason='The preferred sample is still checked before/after; its referenced instrumental FLAC is absent. This separate known-signal fixture verifies output without requiring a ready voice.')
    # Persist even if activation or the first business call fails.
    def save():
        (out / 'audio.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    save()
    loaded = rpc('ui.open_project', {'path': str(fixture_path)})
    same('synthetic project opens explicit two tracks', loaded['trackCount'], 2)
    query = dict(track=0, ref=0, type='mouthOpening', operation='remove', index=1)
    def step(label, action='read', **extra):
        value = native(label, action, query=query, structured=extra or None, fixture_override=fixture_path)
        from probe_factory_arities import file_projection
        file_projection(value['after'], fixture, check)
        same(label + ' clean history', [value['after']['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
        return value
    initial = step('audio-fixture-loaded')['after']
    def seek(label):
        value = step(label, 'seek', playbackSeek={'target':'valid', 'bits':0})
        same(label + ' actual C seek', value['playbackSeek']['status'], 0)
        same(label + ' actual C head', value['playbackSeek']['headAfterBits'], 0)
    def control(label, operation):
        value = step(label, 'control', playbackControl={'target':'valid', 'operation':operation})
        observed = value['playbackControl']
        check(label + ' worker C call', observed['called'] and observed['completed']
              and observed['thread'] == value['worker'] != value['guiBefore'])
        same(label + ' actual C result', observed['status'], 0)
        same(label + ' actual C state', observed['statusAfter'], int(operation == 'play'))
    seek('audio-fixture-seek-zero')
    def capture(label, duration, play=False):
        target = out / (label + '.wav')
        argv = [str(executable), '--pid', str(pid), '--filetime', str(creation), '--seconds', str(duration), '--out', str(target)]
        row = dict(label=label, argv=argv, wav=str(target))
        result['captures'].append(row); save()
        child = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf8')
        row['child_pid'] = child.pid
        events = queue.Queue()
        lines = []
        def read_stdout():
            for line in child.stdout:
                lines.append(line)
                events.put(line)
            events.put(None)
        reader = threading.Thread(target=read_stdout, daemon=True)
        reader.start()
        try:
            first = events.get(timeout=8)
            check(label + ' capture initialization response', first is not None)
            ready = json.loads(first)
            row['ready'] = ready; save()
            same(label + ' capture ready', ready['event'], 'ready')
            same(label + ' exact process capture', [ready['pid'], ready['filetime'], ready['mode']], [pid, creation, 'include_target_process_tree'])
            if play:
                control('audio-fixture-play', 'play')
                time.sleep(2)
                control('audio-fixture-pause', 'pause')
            child.wait(timeout=duration + 5)
            reader.join(timeout=1)
            row.update(exit=child.returncode, stdout=''.join(lines), stderr=child.stderr.read())
            frames = [json.loads(line) for line in lines]
            same(label + ' two capture events', [frame['event'] for frame in frames], ['ready', 'final'])
            final = frames[-1]; row['final'] = final; save()
            same(label + ' capture exit', child.returncode, 0)
            check(label + ' capture fully released', final['status']=='captured' and final['identityMatched']
                  and final['identityAliveFinal'] and final['activationCompleted'] and not final['activationPending']
                  and final['wavFinalized'] and final['cleanup'] and final['stopHresult']==0)
            with wave.open(str(target), 'rb') as stream:
                same(label + ' actual capture format', (stream.getframerate(),stream.getnchannels(),stream.getsampwidth()), (rate,2,2))
                samples = np.frombuffer(stream.readframes(stream.getnframes()), dtype='<i2').reshape(-1,2).astype(np.float64) / 32768
            same(label + ' actual WAV frames', len(samples), final['frames'])
            same(label + ' actual WAV byte length', target.stat().st_size, 44 + final['bytes'])
            check(label + ' finite samples', bool(np.isfinite(samples).all()))
            row.update(wav_sha256=sha(target), peak=float(np.max(np.abs(samples))) if len(samples) else 0.0)
            if play:
                check('actual host audio has nonzero samples', len(samples)>=rate and row['peak']>0.01)
            else:
                check('paused host output is silent', row['peak']<1e-4)
        finally:
            if child.poll() is None:
                # This is our separate capture process; no code runs inside the host.
                child.terminate()
                child.wait(timeout=5)
                row['capture_child_terminated'] = True
            reader.join(timeout=1)
            if child.stdout: child.stdout.close()
            if child.stderr: child.stderr.close()
            save()
    capture('audio-paused', 1)
    capture('audio-playing', 6, play=True)
    seek('audio-fixture-seek-restored')
    final = step('audio-fixture-final')['after']
    for key in ('tracks', 'timeaxis', 'current'):
        same('synthetic audio preserves ' + key, final[key], initial[key])
    for path, digest in ((fixture_path,result['fixture_sha256']), (source_wav,result['source_wav_sha256'])):
        same('synthetic source unchanged', sha(path), digest)
    save()
    retain(fixture_path)
    return result
