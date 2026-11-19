import { readFileSync } from "node:fs";
import { isPlainRecord, isRecord } from "../../contracts/value-shape.js";
import { classifyDirectFailure } from "../protocol/host-outcome.js";
import { decodeWireValue } from "../protocol/wire-codec.js";
import { encodeLuaLiteral } from "./lua-literal.js";
import { decodeRange, isRangeInput, type RangeCapture, type RangeInput, decodeProcessing, decodeSnapshot, isProcessingInput, isSnapshotInput, type ProcessingCapture, type ProcessingInput, type SnapshotCapture, type SnapshotInput } from "./read-captures.js";
import type { DirectHttpTransport } from "./transport-http.js";

export type ProjectWitness = Readonly<{
  fileName: string;
  mainGroups: readonly Readonly<{ trackIndex: number; uuid: string }>[];
}>;

interface ReadInput {
  hostIdentityV1: Readonly<Record<string, never>>;
  snapshotV1: SnapshotInput;
  rangeV1: RangeInput;
  observeProcessingV1: ProcessingInput;
}

interface ReadOutput {
  hostIdentityV1: Readonly<{ hostName: string; hostVersion: string }>;
  snapshotV1: SnapshotCapture;
  rangeV1: RangeCapture;
  observeProcessingV1: ProcessingCapture;
}

export type ReadProgramId = keyof ReadInput;
export type { ReadInput, ReadOutput };

type ReadResult<K extends ReadProgramId> = Readonly<{ project: ProjectWitness; data: ReadOutput[K] }>;

const COMMON_ASSET = "common-v1.lua";
const programs: { [K in ReadProgramId]: { asset: string; version: number;
  validate: (value: unknown) => ReadOutput[K] | null; accepts: (value: unknown) => boolean } } = {
  hostIdentityV1: { asset: "host-identity-v1.lua", version: 1, validate: validateHostIdentity,
    accepts: (value) => isPlainRecord(value) && Reflect.ownKeys(value).length === 0 },
  rangeV1: { asset: "range-v1.lua", version: 1, validate: decodeRange, accepts: isRangeInput },
  snapshotV1: { asset: "snapshot-v1.lua", version: 1, validate: decodeSnapshot, accepts: isSnapshotInput },
  observeProcessingV1: { asset: "processing-v1.lua", version: 1, validate: decodeProcessing, accepts: isProcessingInput },
};

export const directLuaAssets = Object.freeze([COMMON_ASSET, ...Object.values(programs).map(({ asset }) => asset)]);
const sourceCache = new Map<ReadProgramId, string>();

function validateHostIdentity(value: unknown): ReadOutput["hostIdentityV1"] | null {
  if (!isRecord(value) || Object.keys(value).length !== 2
    || typeof value.hostName !== "string" || value.hostName.length === 0
    || typeof value.hostVersion !== "string" || value.hostVersion.length === 0) return null;
  return Object.freeze({ hostName: value.hostName, hostVersion: value.hostVersion });
}

function isMainGroup(value: unknown): value is ProjectWitness["mainGroups"][number] {
  return isRecord(value) && Object.keys(value).length === 2
    && typeof value.trackIndex === "number" && Number.isSafeInteger(value.trackIndex) && value.trackIndex >= 0
    && typeof value.uuid === "string" && value.uuid.length > 0;
}

function validateProject(value: unknown): ProjectWitness | null {
  if (!isRecord(value) || Object.keys(value).length !== 2 || typeof value.fileName !== "string") return null;
  const { mainGroups } = value;
  if (!isRecord(mainGroups) || mainGroups.$sv !== "array" || Object.keys(mainGroups).length !== 3
    || !Array.isArray(mainGroups.entries) || mainGroups.entries.length !== mainGroups.length) return null;
  const entries: unknown[] = mainGroups.entries;
  if (!entries.every((entry, index) =>
    Array.isArray(entry) && entry.length === 2 && entry[0] === index && isMainGroup(entry[1]))) return null;

  const decoded: unknown = decodeWireValue(mainGroups);
  if (!Array.isArray(decoded) || !decoded.every(isMainGroup)) return null;
  const groups: ProjectWitness["mainGroups"][number][] = [];
  let previousIndex = -1;
  for (const group of decoded) {
    if (group.trackIndex <= previousIndex) return null;
    previousIndex = group.trackIndex;
    groups.push(Object.freeze({ trackIndex: group.trackIndex, uuid: group.uuid }));
  }
  return Object.freeze({ fileName: value.fileName, mainGroups: Object.freeze(groups) });
}

export function assertReadInput<K extends ReadProgramId>(id: K, input: ReadInput[K]): void {
  if (typeof id !== "string" || !Object.hasOwn(programs, id)
    || !isPlainRecord(input) || !programs[id].accepts(input)) {
    throw classifyDirectFailure({ kind: "local", code: "INVALID_ARGUMENTS", detail: "无效的直连读取程序或参数" }, "read");
  }
}

export function buildReadProgram<K extends ReadProgramId>(id: K, input: ReadInput[K]): string {
  assertReadInput(id, input);
  let source = sourceCache.get(id);
  if (source === undefined) {
    const readAsset = (asset: string) => readFileSync(new URL("./lua/" + asset, import.meta.url), "utf8");
    source = readAsset(COMMON_ASSET) + "\n" + readAsset(programs[id].asset);
    sourceCache.set(id, source);
  }
  return "local ARGS = " + encodeLuaLiteral(input) + "\n" + source;
}

export async function runProgram<K extends ReadProgramId>(
  transport: DirectHttpTransport,
  id: K,
  input: ReadInput[K],
  deadline: number,
): Promise<ReadResult<K>> {
  const raw = await transport.callTool("sv_eval", { source: buildReadProgram(id, input) }, deadline, "read");
  const program = programs[id];
  if (isRecord(raw) && Object.keys(raw).length === 5
    && raw.version === program.version && raw.program === id && raw.kind === "read") {
    try {
      const data = program.validate(raw.data);
      const project = validateProject(raw.project);
      if (project && data) return { project, data };
    } catch {
      // wire codec 的分配预算也适用于直连回包。
    }
  }
  throw classifyDirectFailure({ kind: "response", detail: "直连读取程序回包不符合契约" }, "read");
}
