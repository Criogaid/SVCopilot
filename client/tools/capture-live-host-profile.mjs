import { execFile } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import process from "node:process";
import { promisify } from "node:util";

import {
  compileHostBehaviorProfile,
  diffHostBehaviorProfiles,
  summarizeHostSemanticStatuses,
  validateHostBehaviorProfile,
} from "./lib/host-behavior-profile.mjs";
import { evaluateTimeAxisProbe } from "./lib/time-axis-evidence.mjs";
import { normalizeTempoMarks } from "../dist/foundation/musical-time.js";
import { terminologyDictionary } from "../dist/mcp/terminology.js";

const execFileAsync = promisify(execFile);
const DEFAULT_PROBE_CLI = process.env.APPDATA
  ? path.join(process.env.APPDATA, "Dreamtonics", "Synthesizer V Studio 2", "scripts", "SVLiveProbe", "sv-live-probe.mjs")
  : null;

async function main(args = process.argv.slice(2)) {
  const options = parseArgs(args);
  const capture = options.directEvidence ? readDirectEvidence(options.directEvidence) : await runLegacyProbes(options);
  const timeAxisReports = options.timeAxisEvidence.map((input) =>
    JSON.parse(readFileSync(path.resolve(input), "utf8"))
  );
  const profile = compileHostBehaviorProfile({
    ...capture,
    timeAxisReports: [...(capture.timeAxisReports ?? []), ...timeAxisReports],
  });

  const outputPath = resolveOutputPath(options.output, profile.profileId);
  if (existsSync(outputPath) && options.force !== true) {
    throw new Error(`output already exists: ${outputPath}; pass --force to replace it`);
  }
  mkdirSync(path.dirname(outputPath), { recursive: true });
  writeFileSync(outputPath, `${JSON.stringify(profile, null, 2)}\n`, "utf8");

  let comparison = null;
  if (options.baseline) {
    const baseline = validateHostBehaviorProfile(
      JSON.parse(readFileSync(path.resolve(options.baseline), "utf8"))
    );
    comparison = diffHostBehaviorProfiles(baseline, profile);
  }
  const semanticSummary = summarizeHostSemanticStatuses(profile);
  console.log(
    JSON.stringify(
      {
        ok: true,
        output: outputPath,
        profileId: profile.profileId,
        hostSelector: profile.hostSelector,
        semanticSummary,
        terms: terminologyDictionary(Object.keys(semanticSummary)),
        comparison,
      },
      null,
      2
    )
  );
}

function readDirectEvidence(input) {
  const lines = readFileSync(path.resolve(input), "utf8").trim().split(/\r?\n/);
  const reports = lines.map((line) => JSON.parse(line)).filter((line) => line.readEvidence);
  if (reports.length !== 1) throw new Error("expected one direct host read evidence record");
  const { identity, timeAxis, occurrence, processing, mainGroupWitnessStable } = reports[0].readEvidence;
  if (mainGroupWitnessStable !== true || !Array.isArray(processing?.pitchAttempts)
    || processing.pitchAttempts.length < 2 || !Array.isArray(timeAxis?.probes)) {
    throw new Error("incomplete direct host evidence");
  }
  const envelope = (result) => ({ ok: true, result });
  const summarize = (sample, requestedFrames) => ({
    requestedFrames,
    rawNumericKeyCount: sample.observedItems,
    numericCount: sample.finiteItems,
    // 补齐的洞只能算缺失，不能作为宿主实际返回 null 的证据。
    nullCount: sample.nullItems,
    firstNumericIndex: sample.firstFiniteIndex,
    lastNumericIndex: sample.lastFiniteIndex,
    min: sample.min,
    max: sample.max,
  });
  return {
    hostEnvelope: envelope({ readOnly: true, protocolVersion: 1, hostInfo: identity, quarterBlick: timeAxis.quarterBlick }),
    groupsEnvelope: envelope({ groups: [occurrence] }),
    pitchEnvelope: { observations: processing.pitchAttempts.map((item) => envelope({
      startsAreEqual: occurrence.timeOffsetBlick === 0,
      officialAbsolute: summarize(item.officialAbsolute, item.requestedFrames),
      legacySubtractOffset: summarize(item.legacySubtractOffset, item.requestedFrames),
    })) },
    timeAxisReports: timeAxis.tempoMarks.length === 1 ? [evaluateTimeAxisProbe({
      scenario: "constant", quarterBlick: timeAxis.quarterBlick,
      durationBlick: Math.max(...timeAxis.probes.map((probe) => probe.blick)),
      tempoMarks: normalizeTempoMarks(timeAxis.tempoMarks),
      samples: timeAxis.probes.map((probe) => ({
        blick: probe.blick, hostSeconds: probe.seconds, hostBlickFromSeconds: probe.roundTripBlick,
      })),
    })] : [],
  };
}

async function runLegacyProbes(options) {
  const selectedProbe = options.probeCli ?? DEFAULT_PROBE_CLI;
  if (!selectedProbe) throw new Error("SV Live Probe CLI not specified and APPDATA is unavailable; pass --probe-cli");
  const probeCli = path.resolve(selectedProbe);
  if (!existsSync(probeCli)) {
    throw new Error(`SV Live Probe CLI not found: ${probeCli}`);
  }

  const hostEnvelope = await runProbe(probeCli, ["host"]);
  const groupsEnvelope = await runProbe(probeCli, ["groups", "--max-groups", "2048"]);
  const selected = selectPitchOccurrence(groupsEnvelope);
  const pitchEnvelope = await runProbe(probeCli, [
    "pitch",
    "--track",
    String(selected.trackIndex),
    "--group",
    String(selected.groupIndex),
    "--frames",
    String(options.frames),
    "--repeat",
    String(options.repeat),
    "--delay-ms",
    String(options.delayMs),
  ]);
  return { hostEnvelope, groupsEnvelope, pitchEnvelope };
}

async function runProbe(probeCli, args) {
  const { stdout } = await execFileAsync(process.execPath, [probeCli, ...args], {
    encoding: "utf8",
    maxBuffer: 2 * 1024 * 1024,
    windowsHide: true,
  });
  return JSON.parse(stdout);
}

function selectPitchOccurrence(groupsEnvelope) {
  const groups = groupsEnvelope?.result?.groups;
  if (!Array.isArray(groups)) throw new Error("SV Live Probe groups response is malformed");
  const candidates = groups.filter(
    (item) =>
      item &&
      item.instrumental !== true &&
      Number.isSafeInteger(item.noteCount) &&
      item.noteCount > 0 &&
      Number.isSafeInteger(item.trackIndex) &&
      Number.isSafeInteger(item.groupIndex)
  );
  candidates.sort((a, b) => scorePitchCandidate(b) - scorePitchCandidate(a));
  if (candidates.length === 0) {
    throw new Error("no non-empty vocal occurrence is available for computed-pitch observation");
  }
  return candidates[0];
}

function scorePitchCandidate(item) {
  let score = 0;
  if (item.timeOffsetBlick !== 0) score += 4;
  if (item.pitchOffset !== 0) score += 2;
  if (
    Number.isSafeInteger(item.referenceOnsetBlick) &&
    Number.isSafeInteger(item.targetFirstNoteOnsetBlick) &&
    item.referenceOnsetBlick !== item.timeOffsetBlick + item.targetFirstNoteOnsetBlick
  ) {
    score += 1;
  }
  return score;
}

function resolveOutputPath(explicit, profileId) {
  if (explicit) return path.resolve(explicit);
  const root =
    process.env.LOCALAPPDATA ||
    path.join(os.tmpdir(), "SVCopilot-local");
  return path.join(
    root,
    "SVCopilot",
    "host-profiles",
    "candidates",
    `${profileId}-${Date.now()}.json`
  );
}

function parseArgs(args) {
  const options = {
    output: null,
    baseline: null,
    probeCli: null,
    force: false,
    frames: 160,
    repeat: 3,
    delayMs: 250,
    timeAxisEvidence: [],
  };
  for (let index = 0; index < args.length; index += 1) {
    const arg = args[index];
    if (arg === "--force") {
      options.force = true;
      continue;
    }
    if (arg === "--time-axis-evidence") {
      const value = args[index + 1];
      if (!value) throw new Error(`${arg} requires a value`);
      options.timeAxisEvidence.push(value);
      index += 1;
      continue;
    }
    if (["--output", "--baseline", "--probe-cli", "--direct-evidence"].includes(arg)) {
      const value = args[index + 1];
      if (!value) throw new Error(`${arg} requires a value`);
      options[arg.slice(2).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase())] = value;
      index += 1;
      continue;
    }
    if (["--frames", "--repeat", "--delay-ms"].includes(arg)) {
      const value = Number(args[index + 1]);
      const minimum = arg === "--delay-ms" ? 0 : arg === "--repeat" ? 2 : 1;
      if (!Number.isSafeInteger(value) || value < minimum) {
        throw new Error(`${arg} requires an integer >= ${minimum}`);
      }
      const key = arg === "--delay-ms" ? "delayMs" : arg.slice(2);
      options[key] = value;
      index += 1;
      continue;
    }
    throw new Error(`unknown argument: ${arg}`);
  }
  return options;
}

main().catch((error) => {
  console.error(`[host-profile] ${error.message}`);
  process.exitCode = 1;
});
