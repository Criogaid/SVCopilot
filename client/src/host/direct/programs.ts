import { readFileSync } from "node:fs";
import { isPlainRecord, isRecord } from "../../contracts/value-shape.js";
import { classifyDirectFailure } from "../protocol/host-outcome.js";
import { decodeWireValue } from "../protocol/wire-codec.js";
import { NOTE_FIELD_FLOAT_TOLERANCE, NOTE_FIELD_SPECS } from "../../domains/notes/note-fields.js";
import { decodeNoteCommit, decodeNoteEdit, encodeNoteCommitInput, isNoteCommitInput, isNoteEditInput, type NoteCommitInput, type NoteCommitReport, type NoteEditCapture, type NoteEditInput } from "./note-edit-programs.js";
import { decodePitchCapture, decodeSelectedPitch, decodePitchCommit, isPitchCommitInput, isPitchReadInput, PITCH_LOCALS, type PitchCapture, type PitchCommitInput, type PitchCommitReport, type PitchReadInput, type SelectedPitchCapture } from "./pitch-control-programs.js";
import { decodeAutomationCommit, decodeAutomationRead, isAutomationCommitInput, isAutomationReadInput, type AutomationCommitInput, type AutomationCommitReport, type AutomationRead, type AutomationReadInput } from "./automation-programs.js";
import { uiReadPrograms, uiWritePrograms, type UiReadInputs, type UiReadOutputs, type UiWriteInputs, type UiWriteOutputs } from "./ui-music-programs.js";
import { musicalReadPrograms, musicalWritePrograms, type MusicalReadInputs, type MusicalReadOutputs, type MusicalWriteInputs, type MusicalWriteOutputs } from "./musical-edit-programs.js";
import { encodeLuaLiteral } from "./lua-literal.js";
import { decodeRange, isRangeInput, type RangeCapture, type RangeInput, decodeProcessing, decodeSnapshot, isProcessingInput, isSnapshotInput, type ProcessingCapture, type ProcessingInput, type SnapshotCapture, type SnapshotInput } from "./read-captures.js";
import type { DirectHttpTransport } from "./transport-http.js";

export type ProjectWitness = Readonly<{
  fileName: string;
  mainGroups: readonly Readonly<{ trackIndex: number; uuid: string }>[];
}>;

interface ReadInput extends UiReadInputs, MusicalReadInputs {
  hostIdentityV1: Readonly<Record<string, never>>;
  readNoteEditV1: NoteEditInput;
  readAutomationV1: AutomationReadInput;
  readPitchControlsV1: PitchReadInput;
  readSelectedPitchV1: Readonly<Record<string, never>>;
  snapshotV1: SnapshotInput;
  rangeV1: RangeInput;
  observeProcessingV1: ProcessingInput;
}

interface ReadOutput extends UiReadOutputs, MusicalReadOutputs {
  hostIdentityV1: Readonly<{ hostName: string; hostVersion: string }>;
  readNoteEditV1: NoteEditCapture;
  readAutomationV1: AutomationRead;
  readPitchControlsV1: PitchCapture;
  readSelectedPitchV1: SelectedPitchCapture;
  snapshotV1: SnapshotCapture;
  rangeV1: RangeCapture;
  observeProcessingV1: ProcessingCapture;
}

export type ReadProgramId = keyof ReadInput;
export type { ReadInput, ReadOutput };

type ReadResult<K extends ReadProgramId> = Readonly<{ project: ProjectWitness; data: ReadOutput[K] }>;

export interface WriteInput extends UiWriteInputs, MusicalWriteInputs { commitNotePatchV1: NoteCommitInput; commitAutomationV1: AutomationCommitInput; commitPitchControlsV1: PitchCommitInput }
export interface WriteOutput extends UiWriteOutputs, MusicalWriteOutputs { commitNotePatchV1: NoteCommitReport; commitAutomationV1: AutomationCommitReport; commitPitchControlsV1: PitchCommitReport }
export type WriteProgramId = keyof WriteInput;

const AUTOMATION_CAPTURE_ASSET = "automation-capture-v1.lua";
const COMMON_ASSET = "common-v1.lua";
const TARGET_ASSET = "target-v1.lua";
const PITCH_SHAPE_ASSET = "pitch-control-shape-v1.lua";
const PITCH_FACTS_ASSET = "pitch-control-facts-v1.lua";
const PITCH_READ_ASSETS = [TARGET_ASSET, PITCH_SHAPE_ASSET, PITCH_FACTS_ASSET, "pitch-group-read-v1.lua"];
const NOTE_FIELDS_SOURCE = "local NOTE_FIELDS = " + encodeLuaLiteral(Object.fromEntries(
  NOTE_FIELD_SPECS.map(({ field, ...spec }) => [field, spec])
)) + "\nlocal NOTE_FLOAT_TOLERANCE = " + encodeLuaLiteral(NOTE_FIELD_FLOAT_TOLERANCE) + "\n";

const writePrograms: { [K in WriteProgramId]: {
  assets: readonly string[];
  staticLocals: string;
  version: number;
  encode: (input: WriteInput[K]) => string;
  validate: (raw: unknown, input: WriteInput[K]) => WriteOutput[K] | null;
  accepts: (value: unknown) => boolean;
} } = {
  ...uiWritePrograms,
  ...musicalWritePrograms(NOTE_FIELDS_SOURCE),
  commitAutomationV1: {
    assets: [TARGET_ASSET, "compare-v1.lua", "transaction-v1.lua", AUTOMATION_CAPTURE_ASSET, "automation-mutation-v1.lua", "automation-v1.lua"],
    staticLocals: "", encode: (input) => encodeLuaLiteral(structuredClone(input)),
    version: 1, validate: decodeAutomationCommit, accepts: isAutomationCommitInput,
  },
  commitNotePatchV1: {
    assets: [TARGET_ASSET, "compare-v1.lua", "transaction-v1.lua", "note-patch-v1.lua"],
    staticLocals: NOTE_FIELDS_SOURCE,
    encode: encodeNoteCommitInput,
    version: 1, validate: decodeNoteCommit, accepts: isNoteCommitInput,
  },
  commitPitchControlsV1: {
    assets: [TARGET_ASSET, "compare-v1.lua", "transaction-v1.lua", PITCH_SHAPE_ASSET, PITCH_FACTS_ASSET, "pitch-controls-v1.lua"],
    staticLocals: PITCH_LOCALS,
    encode: encodeLuaLiteral,
    version: 1, validate: decodePitchCommit, accepts: isPitchCommitInput,
  },
};
const programs: { [K in ReadProgramId]: { asset: string; dependencies?: readonly string[]; staticLocals?: string; version: number;
  validate: (value: unknown) => ReadOutput[K] | null; accepts: (value: unknown) => boolean } } = {
  ...uiReadPrograms,
  ...musicalReadPrograms(NOTE_FIELDS_SOURCE),
  hostIdentityV1: { asset: "host-identity-v1.lua", version: 1, validate: validateHostIdentity,
    accepts: (value) => isPlainRecord(value) && Reflect.ownKeys(value).length === 0 },
  readAutomationV1: { asset: "read-automation-v1.lua", dependencies: [TARGET_ASSET, "compare-v1.lua", AUTOMATION_CAPTURE_ASSET], version: 1, validate: decodeAutomationRead, accepts: isAutomationReadInput },
  readNoteEditV1: { asset: "read-note-edit-v1.lua", dependencies: [TARGET_ASSET], version: 1, validate: decodeNoteEdit, accepts: isNoteEditInput },
  readPitchControlsV1: { asset: "read-pitch-controls-v1.lua", dependencies: PITCH_READ_ASSETS, staticLocals: PITCH_LOCALS, version: 1, validate: decodePitchCapture, accepts: isPitchReadInput },
  readSelectedPitchV1: { asset: "read-selected-pitch-v1.lua", dependencies: PITCH_READ_ASSETS, staticLocals: PITCH_LOCALS, version: 1,
    validate: decodeSelectedPitch, accepts: (value) => isPlainRecord(value) && Reflect.ownKeys(value).length === 0 },
  rangeV1: { asset: "range-v1.lua", dependencies: [PITCH_SHAPE_ASSET, AUTOMATION_CAPTURE_ASSET], version: 1, validate: decodeRange, accepts: isRangeInput },
  snapshotV1: { asset: "snapshot-v1.lua", version: 1, validate: decodeSnapshot, accepts: isSnapshotInput },
  observeProcessingV1: { asset: "processing-v1.lua", version: 1, validate: decodeProcessing, accepts: isProcessingInput },
};

export const directLuaAssets = Object.freeze([...new Set([
  COMMON_ASSET,
  ...Object.values(programs).flatMap(({ asset, dependencies = [] }) => [...dependencies, asset]),
  ...Object.values(writePrograms).flatMap(({ assets }) => assets),
])]);
const sourceCache = new Map<ReadProgramId | WriteProgramId, string>();

function programSource(id: ReadProgramId | WriteProgramId, assets: readonly string[]): string {
  let source = sourceCache.get(id);
  if (source === undefined) {
    source = [COMMON_ASSET, ...assets]
      .map((asset) => readFileSync(new URL("./lua/" + asset, import.meta.url), "utf8").replaceAll("\r\n", "\n"))
      .join("\n");
    sourceCache.set(id, source);
  }
  return source;
}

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
  const { asset, dependencies = [], staticLocals = "" } = programs[id];
  return "local ARGS = " + encodeLuaLiteral(input) + "\n" + staticLocals + programSource(id, [...dependencies, asset]);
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

export async function runCommit<K extends WriteProgramId>(
  transport: DirectHttpTransport, id: K, input: WriteInput[K], deadline: number,
): Promise<WriteOutput[K]> {
  if (!Object.hasOwn(writePrograms, id) || !isPlainRecord(input) || !writePrograms[id].accepts(input)) {
    throw classifyDirectFailure({ kind: "local", code: "INVALID_ARGUMENTS", detail: "无效的直连提交程序或参数" }, "write");
  }
  const program = writePrograms[id];
  let literal: string;
  try {
    literal = program.encode(input);
  } catch (error) {
    throw classifyDirectFailure({ kind: "local", code: "INVALID_ARGUMENTS", detail: String(error) }, "write");
  }
  const source = "local ARGS = " + literal + "\n" + program.staticLocals + programSource(id, program.assets);
  const raw = await transport.callTool("sv_eval", { source }, deadline, "write");
  if (isRecord(raw) && Object.keys(raw).length === 4
    && raw.version === program.version && raw.program === id && raw.kind === "write") {
    try {
      const report = program.validate(raw.data, input);
      if (report) return report;
    } catch {
      // 写入可能已执行，格式或解码预算错误也属于回包不确定。
    }
  }
  throw classifyDirectFailure({ kind: "response", detail: "直连提交程序回包不符合契约" }, "write");
}
