/** Offline replay of captured wire frames through the shipped TypeScript codec. */
import { createHash } from 'node:crypto';
import { readFile, writeFile, mkdir, copyFile } from 'node:fs/promises';
import { resolve, dirname, basename } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs, isDeepStrictEqual } from 'node:util';
import { decodeJson, encodeJson } from '../dist/json.js';

const { values } = parseArgs({ options: {
  report: { type: 'string', multiple: true }, out: { type: 'string' },
} });
if (!values.report?.length || !values.out) {
  throw new Error('Usage: node replay_native_frames.mjs --report REPORT [--report REPORT] --out NEW_DIRECTORY');
}
const here = dirname(fileURLToPath(import.meta.url));
const root = resolve(here, '../../../..');
const out = resolve(values.out);
await mkdir(dirname(out), { recursive: true });
await mkdir(out); // An existing evidence directory must never be overwritten.
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const manifestPath = resolve(root, 'sdk/contracts/native_methods.json');
const manifestBytes = await readFile(manifestPath);
const manifest = decodeJson(manifestBytes.toString('utf8'));
const expected = Object.keys(manifest.methods).sort();
if (expected.length !== 275 || manifest.scope.methods !== 275) throw new Error('Expected the canonical 275-method manifest');
const allowed = new Set(expected);
const report = {
  status: 'running', scope: 'Offline wire-codec replay; no host calls or new business verification',
  codec: {}, manifest: { path: manifestPath, sha256: sha256(manifestBytes), methods: expected },
  inputs: [], frames: [], failures: [], coverage: {},
};
await mkdir(resolve(out, 'sources'));
for (const name of ['test/replay_native_frames.mjs', 'src/json.ts', 'dist/json.js', 'package.json', 'package-lock.json']) {
  const path = resolve(here, '..', name);
  const bytes = await readFile(path);
  const saved = resolve(out, 'sources', name.replaceAll('/', '__'));
  await copyFile(path, saved);
  report.codec[name] = { path, snapshot: saved, sha256: sha256(bytes) };
}
const requested = new Set(), succeeded = new Set();
for (const input of values.report) {
  const path = resolve(input), bytes = await readFile(path);
  // The outer evidence can contain wide integers too: use the same lossless codec.
  const captured = decodeJson(bytes.toString('utf8'));
  if (!Array.isArray(captured.calls)) throw new Error(`Missing calls array: ${path}`);
  const summary = { path, sha256: sha256(bytes), status: captured.status,
    rows: captured.calls.length, response_frames: 0, unanswered_rows: [],
    native_methods_requested: [], native_methods_succeeded: [], error_frames: 0 };
  const localRequested = new Set(), localSucceeded = new Set();
  for (let i = 0; i < captured.calls.length; ++i) {
    const row = captured.calls[i];
    if (typeof row.response !== 'string') { summary.unanswered_rows.push(i); continue; }
    ++summary.response_frames;
    const method = row.request?.method === 'bridge.call' ? row.request.params?.method : null;
    if (typeof method === 'string') { requested.add(method); localRequested.add(method); }
    const frame = { report: path, path: `$.calls[${i}].response`, row: i,
      operation: row.request?.method ?? null, native_method: method ?? null,
      http_status: row.http_status ?? null, raw_response: row.response,
      raw_utf8_sha256: sha256(Buffer.from(row.response, 'utf8')) };
    try {
      const decoded = decodeJson(row.response);
      const encoded = encodeJson(decoded);
      if (!isDeepStrictEqual(decoded, decodeJson(encoded))) throw new Error('Decoded tree changed after codec round-trip');
      frame.reencoded_response = encoded;
      frame.reencoded_utf8_sha256 = sha256(Buffer.from(encoded, 'utf8'));
      frame.decoded_response = decoded; // Written using encodeJson, including raw bigint tokens.
      frame.roundtrip = true;
      if (decoded && typeof decoded === 'object' && Object.hasOwn(decoded, 'error')) ++summary.error_frames;
      if (typeof method === 'string' && decoded && typeof decoded === 'object' && Object.hasOwn(decoded, 'result') && !Object.hasOwn(decoded, 'error')) {
        succeeded.add(method); localSucceeded.add(method);
      }
    } catch (error) {
      frame.roundtrip = false;
      frame.error = String(error);
      report.failures.push({ report: path, row: i, error: String(error) });
    }
    report.frames.push(frame);
  }
  summary.native_methods_requested = [...localRequested].sort();
  summary.native_methods_succeeded = [...localSucceeded].sort();
  report.inputs.push(summary);
}
report.coverage = {
  requested: [...requested].sort(), succeeded: [...succeeded].sort(),
  missing_requested: expected.filter(x => !requested.has(x)),
  missing_successful: expected.filter(x => !succeeded.has(x)),
  unexpected_requested: [...requested].filter(x => !allowed.has(x)).sort(),
  all_275_requested: expected.every(x => requested.has(x)),
  all_275_successful: expected.every(x => succeeded.has(x)),
};
report.response_frames = report.frames.length;
report.roundtripped_frames = report.frames.filter(x => x.roundtrip).length;
report.status = report.failures.length ? 'failed_native_frames_codec_replay' : 'passed_native_frames_codec_replay';
await writeFile(resolve(out, 'report.json'), encodeJson(report) + '\n', 'utf8');
console.log(encodeJson({ status: report.status, report: resolve(out, 'report.json'),
  frames: report.response_frames, roundtripped: report.roundtripped_frames,
  successful_methods: report.coverage.succeeded.length, all_275_successful: report.coverage.all_275_successful }));
if (report.failures.length) process.exitCode = 1;
