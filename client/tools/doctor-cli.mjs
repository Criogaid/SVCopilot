#!/usr/bin/env node
import fs from "node:fs";
import { fileURLToPath } from "node:url";

import { DirectHostSession } from "../dist/host/direct/direct-session.js";
import { apiManifest, apiManifestAvailable } from "../dist/host/protocol/api-catalog.js";
import { collectDirectDoctorReport, summarizeHostProfiles } from "../dist/host/protocol/doctor.js";
import { DirectHostError } from "../dist/host/protocol/host-outcome.js";

const { version: interfaceVersion } = JSON.parse(fs.readFileSync(new URL("../package.json", import.meta.url), "utf8"));
const session = new DirectHostSession();
let probeCode;
let host;
try {
  await session.withExclusive((lease) => lease.read("hostIdentityV1", {}));
} catch (error) {
  if (!(error instanceof DirectHostError)) throw error;
  probeCode = error.code;
} finally {
  host = session.getStatus();
  await session.close();
}

const report = {
  ...collectDirectDoctorReport({
    interfaceVersion,
    host,
    manifest: {
      available: apiManifestAvailable,
      generatedAt: apiManifest.generatedAt,
      schemaVersion: apiManifest.schemaVersion ?? null,
    },
    surface: { facades: null, facadeCount: null, operationCount: null },
    stores: { artifacts: null, snapshotContexts: null },
    hostProfiles: summarizeHostProfiles(fileURLToPath(new URL("../host-profiles", import.meta.url))),
  }),
  ...(probeCode ? { probeCode } : {}),
};

if (process.argv.includes("--json")) {
  console.log(JSON.stringify(report, null, 2));
} else {
  console.log("SV Copilot 诊断");
  console.log(`  接口版本  ${report.versions.interfaceVersion}`);
  console.log(`  Node.js   ${report.versions.node} (${report.versions.platform})`);
  console.log(`  直连地址  ${report.transport.endpoint}`);
  console.log(`  宿主状态  ${report.transport.hostState}`);
  if (host.state === "attached") console.log(`  宿主版本  ${host.identity.hostName} ${host.identity.hostVersion}`);
  if (probeCode) console.log(`  连接诊断  ${probeCode}`);
  console.log(`  API 目录  ${report.manifest.available ? "可用" : "缺失"}`);
  for (const { severity, code, message } of report.findings) console.log(`  [${severity}] ${code}  ${message}`);
}

process.exitCode = report.installationHealthy ? 0 : 1;
