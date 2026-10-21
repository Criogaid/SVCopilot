/** Root runs this only after exact-process admission through a recording proxy.
 * No process launch, project open, UI, voice query, or caller Lua is performed. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { BridgeClient, decodeJson, encodeJson, type JsonObject, type JsonValue, type NativeHandle } from '../src/index.js';

const options = parseArgs({ options: { url: { type: 'string' }, fixture: { type: 'string' }, out: { type: 'string' } } }).values;
if (!options.url || !options.fixture || !options.out) throw Error('Required: --url local-recording-proxyURL --fixture sample.svp --out fresh-directory');
const output = resolve(options.out), fixturePath = resolve(options.fixture);
await mkdir(output, { recursive: false });
const packageRoot = dirname(dirname(fileURLToPath(import.meta.url)));
const client = new BridgeClient({ url: options.url, timeoutMs: 30000 });
const checks: JsonValue[] = [];
const report: JsonObject = {
  status: 'incomplete', scope: 'TypeScript selected native business integration; not all275 business cases',
  fixture: fixturePath, url: options.url, checks, sources: {}, pending_remote_completion: false,
};
const sha = (data: Uint8Array) => createHash('sha256').update(data).digest('hex');
const save = async () => {
  report.pending_remote_completion = client.pendingRemoteCompletion;
  report.remaining_owners = [...client.ownedHandles]; report.remaining_results = [...client.ownedResults];
  await writeFile(resolve(output, 'report.json'), encodeJson(report) + '\n', 'utf8');
};
async function same(label: string, actual: JsonValue, expected: JsonValue) {
  let passed = true;
  try { assert.deepStrictEqual(actual, expected); } catch { passed = false; }
  checks.push({ label, actual, expected, passed }); await save();
  assert.ok(passed, label);
}
async function closeTo(label: string, actual: number, expected: number, tolerance = 1e-9) {
  const passed = Number.isFinite(actual) && Math.abs(actual - expected) <= tolerance;
  checks.push({ label, actual, expected, tolerance, passed }); await save(); assert.ok(passed, label);
}
function dictionary(value: JsonValue): JsonObject {
  assert.ok(value && typeof value === 'object' && !Array.isArray(value)); return value;
}
function list(value: JsonValue | undefined): JsonValue[] { assert.ok(Array.isArray(value)); return value; }
function handle(value: JsonValue): NativeHandle {
  const model = dictionary(value); assert.equal(typeof model.__handle__, 'number'); return model as NativeHandle;
}
const numericOverrides = ['rTone', 'rIntonation', 'dF0VbrMod', 'expValueX', 'expValueY', 'cTimeDispersion', 'cPhraseTailDispersion', 'cPitchDispersion'];
function canonicalAttributes(note: JsonObject): JsonObject {
  const source = dictionary(note.attributes ?? {}), result: JsonObject = {
    muted: source.muted ?? false, evenSyllableDuration: source.evenSyllableDuration ?? false,
    languageOverride: source.languageOverride ?? '', phonesetOverride: source.phonesetOverride ?? '',
    phonemes: list(source.phonemes ?? []).map(p => {
      const record = dictionary(p), converted: JsonObject = {};
      for (const key of ['leftOffset', 'position', 'activity', 'strength']) {
        const value = record[key] ?? (key === 'strength' ? 0 : undefined);
        if (value !== undefined) { assert.equal(typeof value, 'number'); converted[key] = Math.fround(Number(value)); }
      }
      return converted;
    }),
  };
  for (const key of numericOverrides) if (source[key] !== undefined) {
    assert.equal(typeof source[key], 'number'); result[key] = Math.fround(Number(source[key]));
  }
  return result;
}
function secondsAt(blick: number, tempos: JsonObject[]): number {
  assert.equal(tempos[0]!.position, 0); let seconds = 0;
  for (let i = 0; i < tempos.length; ++i) {
    const start = Number(tempos[i]!.position), end = Math.min(blick, Number(tempos[i + 1]?.position ?? blick));
    if (end > start) seconds += (end - start) * 60 / (Number(tempos[i]!.bpm) * 705600000);
    if (end === blick) break;
  }
  return seconds;
}

try {
  const fixtureBytes = await readFile(fixturePath);
  report.fixture_sha256 = sha(fixtureBytes);
  const fixture = dictionary(decodeJson(fixtureBytes.toString('utf8').replace(/^\uFEFF/, '').replace(/\0+$/, '')));
  // dist-test/test -> package root. Freeze the actual JavaScript used by this run.
  const sources = dictionary(report.sources!);
  for (const path of ['test/live_business.js', 'src/index.js', 'src/json.js', 'src/native-methods.js'])
    sources[path] = sha(await readFile(resolve(packageRoot, path)));
  const groups = list(fixture.library).map(dictionary), tracks = list(fixture.tracks);
  const noteGroupIndex = groups.findIndex(g => list(g.notes).length > 0);
  assert.ok(noteGroupIndex >= 0);
  const noteGroupFile = groups[noteGroupIndex]!, fileNote = dictionary(list(noteGroupFile.notes)[0]!);
  const curveCandidates = groups.flatMap((group, gi) => list(group.pitchControls ?? []).map((control, ci) =>
    ({ group, gi, curve: dictionary(control), ci }))).filter(x => x.curve.type === 'curve' && list(x.curve.points).length === 416);
  assert.equal(curveCandidates.length, 1);
  const sourceCurve = curveCandidates[0]!;
  const flatPoints = list(sourceCurve.curve.points), expectedPoints: JsonValue[] = [];
  for (let i = 0; i < flatPoints.length; i += 2) expectedPoints.push([flatPoints[i]!, Math.fround(Number(flatPoints[i + 1]))]);
  report.selected = { noteGroupUUID: noteGroupFile.uuid!, noteOrdinal: 0, curveGroupUUID: sourceCurve.group.uuid!,
    curveOrdinal: sourceCurve.ci, curvePairs: expectedPoints.length };
  const initialSession = dictionary(await client.rpc('session.status'));
  assert.equal(typeof initialSession.active, 'boolean'); report.initial_session = initialSession;
  await client.session(async bridge => {
    const project = handle(await bridge.call('SV.getProject'));
    await same('Project track count from original fixture', await bridge.call('Project.getNumTracks', [], project), tracks.length);
    await same('Project library count from original fixture', await bridge.call('Project.getNumNoteGroupsInLibrary', [], project), groups.length);
    await same('signed64 exact value and bigint type', await bridge.call('SV.blickRoundTo', [9007199254740993n, 1]), 9007199254740993n);
    await same('quarter conversion integer', await bridge.call('SV.quarter2Blick', [1.25]), 882000000);
    await same('blick conversion', await bridge.call('SV.blick2Quarter', [705600000]), 1);
    await closeTo('equal temperament A4 frequency', await bridge.call('SV.pitch2Freq', [69]), 440);
    await closeTo('equal temperament A4 pitch', await bridge.call('SV.freq2Pitch', [440]), 69);
    const group = handle(await bridge.call('Project.getNoteGroup', [String(noteGroupFile.uuid)], project));
    await same('file selected group UUID', await bridge.call('NoteGroup.getUUID', [], group), noteGroupFile.uuid!);
    const note = handle(await bridge.call('NoteGroup.getNote', [1], group));
    const clone = handle(await bridge.call('Note.clone', [], note));
    const originalAttrs = canonicalAttributes(fileNote);
    const original: Record<string, JsonValue> = {
      getOnset: fileNote.onset!, getDuration: fileNote.duration!, getEnd: Number(fileNote.onset) + Number(fileNote.duration),
      getPitch: fileNote.pitch!, getDetune: fileNote.detune ?? 0, getLyrics: fileNote.lyrics!, getPhonemes: fileNote.phonemes ?? '',
      getRapAccent: fileNote.accent ?? '', getMusicalType: fileNote.musicalType === 'rap' ? 'rap' : 'sing',
      getLanguageOverride: originalAttrs.languageOverride!, getPitchAutoMode: true, getAttributes: originalAttrs,
    };
    for (const [method, expected] of Object.entries(original)) {
      await same(`source Note.${method} fixture oracle`, await bridge.call(`Note.${method}`, [], note), expected);
      await same(`cloned Note.${method} fixture oracle`, await bridge.call(`Note.${method}`, [], clone), expected);
    }
    await same('Note clone detached parent', await bridge.call('Note.getParent', [], clone), null);
    await same('setPitch VOID', await bridge.call('Note.setPitch', [Number(fileNote.pitch) + 1], clone), null);
    await same('setPitch exact readback', await bridge.call('Note.getPitch', [], clone), Number(fileNote.pitch) + 1);
    const onset = Number(fileNote.onset) + 2, duration = Number(fileNote.duration) + 2;
    await same('setTimeRange VOID', await bridge.call('Note.setTimeRange', [onset, duration], clone), null);
    await same('time range onset', await bridge.call('Note.getOnset', [], clone), onset);
    await same('time range duration', await bridge.call('Note.getDuration', [], clone), duration);
    await same('time range end', await bridge.call('Note.getEnd', [], clone), onset + duration);
    await same('setLyrics Unicode VOID', await bridge.call('Note.setLyrics', ['独立コピー🎵\nTS'], clone), null);
    await same('Unicode lyrics exact', await bridge.call('Note.getLyrics', [], clone), '独立コピー🎵\nTS');
    await same('setPhonemes VOID', await bridge.call('Note.setPhonemes', ['l a'], clone), null);
    await same('phonemes independent text', await bridge.call('Note.getPhonemes', [], clone), 'l a');
    await same('setAttributes VOID', await bridge.call('Note.setAttributes', [{ muted: true, rTone: 0.25, phonemes: [] }], clone), null);
    await same('sparse canonical attrs preserve omitted fields', await bridge.call('Note.getAttributes', [], clone),
      { ...originalAttrs, muted: true, rTone: 0.25, phonemes: [] });
    const metadata: JsonObject = { label: '日本語😀', missing: null, integer: 9007199254740993n,
      pendingRemoteCompletion: true,
      nested: { pending_remote_completion: true, list: [true, false, null, -3.5, { text: 'é\n' }] } };
    await same('metadata clear VOID', await bridge.call('Note.clearScriptData', [], clone), null);
    await same('metadata set VOID', await bridge.call('Note.setScriptData', ['ts-native', metadata], clone), null);
    await same('metadata keys exact', await bridge.call('Note.getScriptDataKeys', [], clone), ['ts-native']);
    await same('metadata presence', await bridge.call('Note.hasScriptData', ['ts-native'], clone), true);
    await same('metadata nested null Unicode wide exact', await bridge.call('Note.getScriptData', ['ts-native'], clone), metadata);
    await same('metadata remove VOID', await bridge.call('Note.removeScriptData', ['ts-native'], clone), null);
    await same('metadata final empty keys', await bridge.call('Note.getScriptDataKeys', [], clone), []);
    for (const [method, expected] of Object.entries(original))
      await same(`original Note.${method} preserved`, await bridge.call(`Note.${method}`, [], note), expected);

    const curveGroup = handle(await bridge.call('Project.getNoteGroup', [String(sourceCurve.group.uuid)], project));
    const curve = handle(await bridge.call('NoteGroup.getPitchControl', [sourceCurve.ci + 1], curveGroup));
    await same('complete208 Curve file points', await bridge.call('PitchControlCurve.getPoints', [], curve), expectedPoints);
    await same('Curve file position', await bridge.call('PitchControlCurve.getPosition', [], curve), sourceCurve.curve.pos!);
    await same('Curve file float32 pitch', await bridge.call('PitchControlCurve.getPitch', [], curve), Math.fround(Number(sourceCurve.curve.pitch)));
    const curveClone = handle(await bridge.call('PitchControlCurve.clone', [], curve));
    await same('complete208 Curve clone points', await bridge.call('PitchControlCurve.getPoints', [], curveClone), expectedPoints);
    const selected = [expectedPoints[0]!, expectedPoints[5]!, expectedPoints[207]!];
    await same('Curve setPoints VOID', await bridge.call('PitchControlCurve.setPoints', [selected], curveClone), null);
    await same('Curve explicit three stored keys', await bridge.call('PitchControlCurve.getPoints', [], curveClone), selected);
    await same('original208 Curve preserved', await bridge.call('PitchControlCurve.getPoints', [], curve), expectedPoints);

    const axis = handle(await bridge.call('Project.getTimeAxis', [], project));
    const time = dictionary(fixture.time!), tempos = list(time.tempo).map(dictionary);
    for (const blick of [0, 705600000, Number(fileNote.onset), Number(fileNote.onset) + Number(fileNote.duration)]) {
      const expected = secondsAt(blick, tempos);
      await closeTo(`TimeAxis seconds at${blick} file integration`, await bridge.call('TimeAxis.getSecondsFromBlick', [blick], axis), expected);
      const inverse = await bridge.call('TimeAxis.getBlickFromSeconds', [expected], axis);
      await closeTo(`TimeAxis blick at${expected} inverse`, Number(inverse), blick, 1);
    }
    const callback = await bridge.createCallback();
    await same('fixed collector timeout native VOID', await bridge.call('SV.setTimeout', [1, callback]), null);
    let events: JsonValue[] = [];
    for (let attempt = 0; attempt < 25; ++attempt) {
      const poll = dictionary(await bridge.pollCallback(callback));
      await same(`timer dropped${attempt}`, poll.dropped!, 0);
      events = list(poll.events);
      if (events.length) break;
      await new Promise(resolve => setTimeout(resolve, 20));
    }
    await same('timer actual single zero-argument event', events, [{ argc: 0 }]);
    await same('timer acknowledged once', dictionary(await bridge.pollCallback(callback)).events!, []);
    await bridge.free(callback);
  });
  await same('all model owners released after scope', [...client.ownedHandles], []);
  await same('all result cursors released after scope', [...client.ownedResults], []);
  const finalSession = dictionary(await client.rpc('session.status')); report.final_session = finalSession;
  await same('session state restored', finalSession.active!, initialSession.active!);
  if (initialSession.active === false) {
    await client.session(async bridge => {
      await same('explicit native finish within owned scope', await bridge.call('SV.finish'), null);
    });
    await same('native finish scope stays inactive without a second finish',
      dictionary(await client.rpc('session.status')).active!, false);
    await same('native finish cursor released', [...client.ownedResults], []);
  }
  await client.close(); report.status = 'passed_typescript_native_business'; report.completed = true;
} catch (error) {
  report.status = 'failed'; report.error = error instanceof Error ? { name: error.name, message: error.message, stack: error.stack ?? '' } : String(error);
  if (!client.pendingRemoteCompletion) {
    try { await client.close(); } catch (cleanup) { report.cleanup_error = String(cleanup); }
  }
  process.exitCode = 1;
} finally { await save(); }
