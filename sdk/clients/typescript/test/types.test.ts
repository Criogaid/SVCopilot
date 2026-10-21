import { BridgeClient, type NativeHandle, type JsonValue } from '../src/index.js';

async function signatures(client: BridgeClient, note: NativeHandle) {
  const pitch: number | bigint = await client.call('Note.getPitch', [], note);
  const nothing: null = await client.call('Note.setPitch', [60n], note);
  const points: JsonValue[] = await client.call('PitchControlCurve.getPoints', [], note);
  const parent: NativeHandle | null = await client.call('Note.getParent', [], note);
  const root: NativeHandle | null = await client.call('NestedObject.getParent', [], note);
  const baseParent: NativeHandle | null = await client.call('ScriptableNestedObject.getParent', [], note);
  const samples: number | number[] = await client.call('Automation.get', [[0n, 20n, 0n]], note);
  const linear: number | number[] = await client.call('Automation.getLinear', [[]], note);
  const point: NativeHandle = await client.call('SV.create', ['PitchControlPoint', false]);
  const computed: Array<number | null> = await client.call('SV.getComputedPitchForGroup', [note, 0n, 1n, 3n]);
  await client.call('Project.removeNoteGroup', [1n], note);
  await client.call('SV.print');
  await client.call('SV.print', [true, null, { text: '多言語' }, 9007199254740993n]);
  const dynamic: string = 'Note.getPitch';
  const unknown: JsonValue = await client.call(dynamic, [], note);
  // @ts-expect-error a known string parameter is not numeric
  await client.call('Note.setLyrics', [3], note);
  // @ts-expect-error two required int64 arguments
  await client.call('SV.blickRoundTo', [1]);
  // @ts-expect-error getter takes no arguments
  await client.call('Note.getPitch', [1], note);
  // @ts-expect-error known nonempty arguments cannot be omitted
  await client.call('Note.setPitch');
  // @ts-expect-error removal accepts a one-based index, not a UUID
  await client.call('Project.removeNoteGroup', ['56a3c470-ed6b-4797-aa5c-ae21aa352877'], note);
  void [pitch, nothing, points, parent, root, baseParent, samples, linear, point, computed, unknown];
}
void signatures;
