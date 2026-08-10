import fs from "node:fs";
import path from "node:path";
import { isRecord } from "../../contracts/value-shape.js";

const PROFILE_KIND = "svcopilot-host-profile";
const PROFILE_SCHEMA_VERSION = "2.0.0";

interface HostSelector {
  product: string;
  version: string;
  platform: string;
}

export interface RuntimeHostProfile extends Record<string, unknown> {
  kind: typeof PROFILE_KIND;
  schemaVersion: typeof PROFILE_SCHEMA_VERSION;
  hostSelector: HostSelector;
  semantics: Record<string, unknown>;
  evidenceSha256: string;
}

interface RuntimeHostIdentity {
  hostProduct?: unknown;
  hostVersion?: unknown;
  platform?: unknown;
}

function isUnknownRecord(value: unknown): value is Record<string, unknown> {
  return isRecord(value);
}

export function loadRuntimeHostProfiles(directory: string): readonly RuntimeHostProfile[] {
  let names: string[];
  try {
    names = fs.readdirSync(directory).filter((name) => name.endsWith(".json")).sort();
  } catch {
    return Object.freeze([]);
  }
  const profiles: RuntimeHostProfile[] = [];
  for (const name of names) {
    try {
      const parsed = JSON.parse(fs.readFileSync(path.join(directory, name), "utf8")) as unknown;
      const profile = normalizeRuntimeProfile(parsed);
      if (profile !== null) profiles.push(profile);
    } catch {
      // 单个损坏的证据文件不能解锁能力，也不能阻止其他精确匹配的 profile 生效。
    }
  }
  return Object.freeze(profiles);
}

export function selectRuntimeHostProfile(
  profiles: readonly RuntimeHostProfile[] | unknown,
  host: RuntimeHostIdentity | unknown
): RuntimeHostProfile | null {
  if (!Array.isArray(profiles) || !isUnknownRecord(host)) return null;
  const matches = profiles.filter((profile: unknown): profile is RuntimeHostProfile => (
    isUnknownRecord(profile) &&
    isUnknownRecord(profile.hostSelector) &&
    profile.hostSelector.product === host.hostProduct &&
    profile.hostSelector.version === host.hostVersion &&
    profile.hostSelector.platform === host.platform
  ));
  return matches.length === 1 ? matches[0] : null;
}

function normalizeRuntimeProfile(value: unknown): RuntimeHostProfile | null {
  if (!isUnknownRecord(value) || value.kind !== PROFILE_KIND || value.schemaVersion !== PROFILE_SCHEMA_VERSION) {
    return null;
  }
  if (!isUnknownRecord(value.hostSelector) || !isUnknownRecord(value.semantics)) return null;
  const { product, version, platform } = value.hostSelector;
  if (![product, version, platform].every((item) => typeof item === "string" && item.length > 0)) {
    return null;
  }
  if (typeof value.evidenceSha256 !== "string" || !/^sha256:[0-9a-f]{64}$/.test(value.evidenceSha256)) {
    return null;
  }
  return deepFreeze(structuredClone(value)) as RuntimeHostProfile;
}

function deepFreeze<T>(value: T): T {
  if (!value || typeof value !== "object" || Object.isFrozen(value)) return value;
  Object.freeze(value);
  for (const nested of Object.values(value as Record<string, unknown>)) deepFreeze(nested);
  return value;
}
