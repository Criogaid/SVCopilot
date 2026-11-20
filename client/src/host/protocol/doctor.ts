import { DIRECT_ENDPOINT } from "../direct/transport-http.js";
import type { DirectHostStatus } from "../direct/direct-session.js";
import fs from "node:fs";
import path from "node:path";
import { isRecord } from "../../contracts/value-shape.js";

interface DoctorDeps {
  interfaceVersion: string;
  host: DirectHostStatus;
  manifest: Readonly<Record<string, unknown>> & { available?: unknown };
  surface: unknown;
  stores: unknown;
  hostProfiles?: unknown[];
  runtimeHostProfile?: unknown;
}

interface DoctorFinding {
  severity: "error" | "info";
  code: string;
  message: string;
}

/**
 * 采集已提交 host profile 的摘要（只读，不采集新证据）。
 *
 * @param {string} profileDir 运行时 host profile 目录（服务自带，随包分发）。
 * @returns {object[]}
 */
export function summarizeHostProfiles(profileDir: string): Array<Record<string, unknown>> {
  let names: string[];
  try {
    names = fs.readdirSync(profileDir).filter((name) => name.endsWith(".json"));
  } catch {
    return [];
  }
  return names.sort().map((name) => {
    try {
      const parsed = JSON.parse(fs.readFileSync(path.join(profileDir, name), "utf8")) as unknown;
      if (!isRecord(parsed)) return { file: name, status: "unreadable" };
      const semantics = isRecord(parsed.semantics) ? parsed.semantics : {};
      const statusCounts: Record<string, number> = {};
      for (const entry of Object.values(semantics)) {
        const status =
          isRecord(entry) && typeof entry.status === "string" ? entry.status : "unknown";
        statusCounts[status] = (statusCounts[status] ?? 0) + 1;
      }
      return {
        file: name,
        schemaVersion: parsed.schemaVersion ?? null,
        profileId: parsed.profileId ?? null,
        // hostSelector 是去身份化的宿主标识（版本/平台），不含工程或用户信息。
        hostSelector: parsed.hostSelector ?? null,
        capturedAt: parsed.capturedAt ?? null,
        // 只有 confirmed 能驱动严格模拟；把计数摊开是为了让"离线测试冒充真机保证"
        // 这件事在诊断输出里显而易见。
        semanticStatusCounts: statusCounts,
      };
    } catch {
      return { file: name, status: "unreadable" };
    }
  });
}

export function collectDirectDoctorReport(options: DoctorDeps) {
  const { interfaceVersion, host, manifest, surface, stores, hostProfiles = [], runtimeHostProfile = null } = options;
  const findings: DoctorFinding[] = [];
  if (!manifest.available) findings.push({ severity: "error", code: "API_MANIFEST_UNAVAILABLE", message: "Generate the official API catalog for API search and describe." });
  if (host.state !== "attached") findings.push({ severity: "info", code: "HOST_NOT_ATTACHED", message: "No active direct SynthV session." });
  return {
    status: "succeeded" as const,
    kind: "svcopilot-doctor", installationHealthy: !findings.some((finding) => finding.severity === "error"),
    generatedAt: new Date().toISOString(), versions: { interfaceVersion, node: process.version, platform: process.platform },
    transport: { type: "http", endpoint: DIRECT_ENDPOINT, hostState: host.state, epoch: host.epoch },
    host, manifest, surface, stores, hostProfiles, runtimeHostProfile, findings,
  };
}
