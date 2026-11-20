import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import process from "node:process";

import {
  compileHostBehaviorProfile,
  diffHostBehaviorProfiles,
  summarizeHostSemanticStatuses,
  validateHostBehaviorProfile,
} from "./lib/host-behavior-profile.mjs";
import { evaluateTimeAxisProbe } from "./lib/time-axis-evidence.mjs";
import { normalizeTempoMarks } from "../dist/foundation/musical-time.js";
import { terminologyDictionary } from "../dist/mcp/terminology.js";

function main(args = process.argv.slice(2)) {
  const options = parseArgs(args);
  const capture = readDirectEvidence(options.directEvidence);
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
    directEvidence: null,
    force: false,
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
    if (["--output", "--baseline", "--direct-evidence"].includes(arg)) {
      const value = args[index + 1];
      if (!value) throw new Error(`${arg} requires a value`);
      options[arg.slice(2).replace(/-([a-z])/g, (_, letter) => letter.toUpperCase())] = value;
      index += 1;
      continue;
    }
    throw new Error(`unknown argument: ${arg}`);
  }
  if (!options.directEvidence) throw new Error("--direct-evidence is required");
  return options;
}

try {
  main();
} catch (error) {
  console.error(`[host-profile] ${error.message}`);
  process.exitCode = 1;
}
