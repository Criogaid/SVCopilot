import { isRecord } from "../../contracts/value-shape.js";
const MAX_ARRAY_LENGTH = 1_000_000;
// 单帧 ≤ 64 KiB，但 length 声明可把分配放大到远超帧体积：一个帧塞入数百个
// "length:1e6" 的稀疏数组兄弟节点即可让解码分配数 GB。整帧聚合预算封住该放大。
const MAX_TOTAL_ARRAY_ALLOCATION = 1_000_000;
const MAX_DECODE_DEPTH = 256;
const SPECIAL_NUMBER_VALUES = new Set(["nan", "+inf", "-inf"]);
const WIRE_ARRAY_METADATA = Symbol("svWireArrayMetadata");

type UnknownRecord = Record<string, unknown>;

interface DecodeContext {
  epoch: number;
  remainingAllocation: number;
  depth: number;
}

interface WireArrayMetadata {
  declaredLength: number;
  observedItems: number;
  observedIndices: readonly number[];
  sparse: boolean;
}

function isUnknownRecord(value: unknown): value is UnknownRecord {
  return isRecord(value);
}

export function decodeWireValue(
  value: unknown,
  { epoch = 0 }: { epoch?: number } = {}
): unknown {
  const context = { epoch, remainingAllocation: MAX_TOTAL_ARRAY_ALLOCATION, depth: 0 };
  return decodeValue(value, context);
}

function decodeValue(value: unknown, context: DecodeContext): unknown {
  if (context.depth >= MAX_DECODE_DEPTH) {
    throw new Error(`wire value nesting exceeds ${MAX_DECODE_DEPTH} levels`);
  }
  context.depth += 1;
  try {
    if (Array.isArray(value)) return value.map((item) => decodeValue(item, context));
    if (!isUnknownRecord(value)) return value;

    switch (value.$sv) {
      case "nil":
        return null;
      case "handle":
        return stampHandleEpoch(
          {
            __handle__: value.id,
            ...(typeof value.type === "string" ? { __type__: value.type } : {}),
          },
          context.epoch
        );
      case "number":
        return typeof value.value === "string" && SPECIAL_NUMBER_VALUES.has(value.value)
          ? { $sv: "number", value: value.value }
          : { $sv: "number", value: "invalid" };
      case "array":
      case "sparse-array":
        return decodeArrayEnvelope(value, context);
      case "tuple":
        return {
          $sv: "tuple",
          items: readSequence(value.items).map((item) => decodeValue(item, context)),
        };
      case "map":
        return decodeMapEnvelope(value, context);
      case "table":
        return {
          $sv: "table",
          shape: typeof value.shape === "string" ? value.shape : "unknown",
          entries: readSequence(value.entries).map((entry) => decodeEntry(entry, context)),
        };
      case "unsupported":
        return {
          $sv: "unsupported",
          luaType: typeof value.luaType === "string" ? value.luaType : "unknown",
        };
      default:
        break;
    }

    const decoded = Object.create(null);
    for (const [key, nested] of Object.entries(value)) {
      decoded[key] = decodeValue(nested, context);
    }
    return stampHandleEpoch(decoded, context.epoch);
  } finally {
    context.depth -= 1;
  }
}

export function getWireArrayMetadata(value: unknown): WireArrayMetadata | null {
  if (!Array.isArray(value)) return null;
  return (value as unknown[] & { [WIRE_ARRAY_METADATA]?: WireArrayMetadata })[WIRE_ARRAY_METADATA] ?? null;
}

export function stampHandleEpoch<T>(value: T, epoch: number): T {
  if (!isUnknownRecord(value) || !Number.isSafeInteger(value.__handle__)) return value;
  const record: UnknownRecord = value;
  if (Number.isSafeInteger(epoch) && epoch >= 0) record.__epoch__ = epoch;
  return value;
}

export function collectHandleRefs(
  value: unknown,
  output: Map<number, UnknownRecord> = new Map()
): Map<number, UnknownRecord> {
  if (Array.isArray(value)) {
    for (const item of value) collectHandleRefs(item, output);
    return output;
  }
  if (!isUnknownRecord(value)) return output;
  if (Number.isSafeInteger(value.__handle__)) {
    output.set(value.__handle__ as number, value);
    return output;
  }
  for (const nested of Object.values(value)) collectHandleRefs(nested, output);
  return output;
}

function decodeArrayEnvelope(value: UnknownRecord, context: DecodeContext): unknown[] {
  const length = normalizeLength(value.length);
  if (length > context.remainingAllocation) {
    throw new Error(
      `wire frame declares more than ${MAX_TOTAL_ARRAY_ALLOCATION} aggregate array slots`
    );
  }
  context.remainingAllocation -= length;
  const output = Array(length).fill(null);
  const observedIndices = new Set<number>();
  for (const rawEntry of readSequence(value.entries)) {
    const [rawIndex, rawValue] = decodeEntry(rawEntry, context);
    const index = Number(rawIndex);
    if (Number.isSafeInteger(index) && index >= 0 && index < output.length) {
      output[index] = rawValue;
      observedIndices.add(index);
    }
  }
  // lengthHint 会补齐数组形状；真实观测项必须从 envelope entries 单独保留。
  Object.defineProperty(output, WIRE_ARRAY_METADATA, {
    value: Object.freeze({
      declaredLength: length,
      observedItems: observedIndices.size,
      observedIndices: Object.freeze([...observedIndices].sort((left, right) => left - right)),
      sparse: value.$sv === "sparse-array",
    }),
    enumerable: false,
  });
  return output;
}

function decodeMapEnvelope(value: UnknownRecord, context: DecodeContext): unknown {
  const entries = readSequence(value.entries).map((entry) => decodeEntry(entry, context));
  if (!entries.every(([key]) => typeof key === "string")) {
    return { $sv: "map", entries };
  }
  const output: UnknownRecord = Object.create(null) as UnknownRecord;
  for (const [key, nested] of entries) {
    if (typeof key === "string") output[key] = nested;
  }
  return output;
}

function decodeEntry(entry: unknown, context: DecodeContext): [unknown, unknown] {
  const pair = readSequence(entry);
  return [decodeValue(pair[0], context), decodeValue(pair[1], context)];
}

function readSequence(value: unknown): unknown[] {
  if (Array.isArray(value)) return value;
  if (!isUnknownRecord(value)) return [];
  return Object.keys(value)
    .filter((key) => /^\d+$/.test(key))
    .sort((left, right) => Number(left) - Number(right))
    .map((key) => value[key]);
}

function normalizeLength(value: unknown): number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0 || value > MAX_ARRAY_LENGTH) {
    if (value === undefined) return 0;
    throw new Error(`Invalid wire array length: ${String(value)}`);
  }
  return value;
}
