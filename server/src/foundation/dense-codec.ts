import { codedError } from "./coded-error.js";
import { isRecord } from "../contracts/value-shape.js";

type DenseColumnType = "integer" | "number" | "string" | "boolean";
type DenseEncoding = "delta" | "qint" | "identity" | "dictionary";
type DenseScalar = number | string | boolean | null;
type UnknownRecord = Record<string, unknown>;

interface DenseColumn extends UnknownRecord {
  name: string;
  type: DenseColumnType;
  encoding: DenseEncoding;
  nullable?: boolean;
}

interface NormalizedProfile {
  schemaVersion: string;
  kind: string | undefined;
  columns: DenseColumn[];
  maxRows: number;
}

type Accumulators = Record<string, number>;
// Schema-described Dense Codec：只做有界结构转换，不解释音乐语义。
export const DENSE_COLUMN_TYPES = Object.freeze(["integer", "number", "string", "boolean"]);
export const DENSE_ENCODINGS = Object.freeze(["delta", "qint", "identity", "dictionary"]);
export const DENSE_CODEC_LIMITS = Object.freeze({
  columns: 64,
  rows: 100_000,
  cells: 2_000_000,
});
const ALLOWED_TYPES = new Set(DENSE_COLUMN_TYPES);
const ALLOWED_ENCODINGS = new Set(DENSE_ENCODINGS);
const PROFILE_KEYS = new Set(["schemaVersion", "kind", "columns", "maxRows"]);
const COLUMN_KEYS = new Set([
  "name",
  "unit",
  "type",
  "encoding",
  "scale",
  "maxError",
  "default",
  "dictionary",
  "nullable",
]);
const ENVELOPE_KEYS = new Set(["encoding", "schemaVersion", "kind", "columns", "points"]);

export const AUTOMATION_POINT_DENSE_PROFILE = Object.freeze({
  schemaVersion: "1",
  kind: "automation-points",
  columns: Object.freeze([
    Object.freeze({ name: "localBlick", unit: "blick", type: "integer", encoding: "delta" }),
    Object.freeze({ name: "absoluteBlick", unit: "blick", type: "integer", encoding: "delta" }),
    Object.freeze({ name: "value", type: "number", encoding: "identity" }),
    Object.freeze({ name: "bar", type: "integer", encoding: "delta" }),
    Object.freeze({ name: "beat", type: "integer", encoding: "identity" }),
    Object.freeze({ name: "tickInBeatBlick", unit: "blick", type: "integer", encoding: "identity" }),
    Object.freeze({ name: "numerator", type: "integer", encoding: "identity" }),
    Object.freeze({ name: "denominator", type: "integer", encoding: "identity" }),
  ]),
});

export const NOTE_DENSE_PROFILE = Object.freeze({
  schemaVersion: "1",
  kind: "notes",
  maxRows: 2_000,
  columns: Object.freeze(
    [
      { name: "occurrence", type: "integer" },
      { name: "trackIndex", type: "integer", encoding: "delta" },
      { name: "groupIndex", type: "integer", encoding: "delta" },
      { name: "groupUuid", type: "string", nullable: true },
      { name: "indexInGroup", type: "integer", encoding: "delta" },
      { name: "onsetBlick", unit: "blick", type: "integer", encoding: "delta" },
      { name: "durationBlick", unit: "blick", type: "integer" },
      { name: "endBlick", unit: "blick", type: "integer", encoding: "delta" },
      { name: "absoluteOnsetBlick", unit: "blick", type: "integer", encoding: "delta" },
      { name: "absoluteEndBlick", unit: "blick", type: "integer", encoding: "delta" },
      { name: "pitch", unit: "midi", type: "number" },
      { name: "lyrics", type: "string" },
      { name: "phonemesOverride", type: "string" },
      { name: "languageOverride", type: "string" },
      { name: "detuneCents", unit: "cent", type: "number" },
      { name: "musical.bar", type: "integer", encoding: "delta" },
      { name: "musical.beat", type: "integer" },
      { name: "musical.tickInBeatBlick", unit: "blick", type: "integer" },
      { name: "musical.numerator", type: "integer" },
      { name: "musical.denominator", type: "integer" },
      { name: "restBeforeBlick", unit: "blick", type: "integer", nullable: true },
      { name: "restAfterBlick", unit: "blick", type: "integer", nullable: true },
      { name: "prevLyrics", type: "string", nullable: true },
      { name: "nextLyrics", type: "string", nullable: true },
    ].map((column) => Object.freeze(column))
  ),
});

export function encodeDense(rows: unknown, profile: unknown) {
  const normalized = validateProfile(profile);
  if (!Array.isArray(rows)) throw codedError("INVALID_DENSE_ROWS", "rows must be an array");
  assertAllocation(rows.length, normalized.columns.length, normalized.maxRows);

  const accumulators: Accumulators = Object.create(null);
  const points = rows.map((row, rowIndex) => {
    if (!isRecord(row)) {
      throw codedError("INVALID_DENSE_ROWS", `rows[${rowIndex}] must be an object`);
    }
    const record = row as UnknownRecord;
    const allowed = new Set(normalized.columns.map((column) => column.name));
    const unknown = Object.keys(record).filter((name) => !allowed.has(name));
    if (unknown.length > 0) {
      throw codedError(
        "INVALID_DENSE_ROWS",
        `rows[${rowIndex}] contains fields outside the profile: ${unknown.join(", ")}`
      );
    }
    return normalized.columns.map((column) => {
      const value = Object.hasOwn(record, column.name) ? record[column.name] : column.default;
      if (value === undefined) {
        throw codedError(
          "INVALID_DENSE_VALUE",
          `row ${rowIndex} column ${column.name}: value is required`
        );
      }
      return encodeValue(value, column, rowIndex, accumulators);
    });
  });

  return {
    encoding: "dense-table-v1",
    schemaVersion: normalized.schemaVersion,
    ...(normalized.kind ? { kind: normalized.kind } : {}),
    columns: normalized.columns.map((column) => ({ ...column })),
    points,
  };
}

export function decodeDense(envelope: unknown): Array<Record<string, DenseScalar>> {
  if (!isRecord(envelope)) {
    throw codedError("INVALID_DENSE_ENVELOPE", "envelope must be an object");
  }
  const record = envelope as UnknownRecord;
  assertKnownKeys(record, ENVELOPE_KEYS, "envelope", "INVALID_DENSE_ENVELOPE");
  if (record.encoding !== "dense-table-v1") {
    throw codedError("INVALID_DENSE_ENVELOPE", `unsupported encoding: ${record.encoding}`);
  }
  const profile = validateProfile({
    schemaVersion: record.schemaVersion,
    ...(record.kind !== undefined ? { kind: record.kind } : {}),
    columns: record.columns,
  });
  validateTupleRows(record.points, profile);
  const accumulators: Accumulators = Object.create(null);
  return record.points.map((tuple, rowIndex) =>
    profile.columns.reduce<Record<string, DenseScalar>>((row, column, columnIndex) => {
      row[column.name] = decodeValue(tuple[columnIndex], column, rowIndex, accumulators);
      return row;
    }, {})
  );
}

function validateProfile(profile: unknown): NormalizedProfile {
  if (!isRecord(profile)) {
    throw codedError("INVALID_DENSE_PROFILE", "profile must be an object");
  }
  const record = profile as UnknownRecord;
  assertKnownKeys(record, PROFILE_KEYS, "profile", "INVALID_DENSE_PROFILE");
  if (typeof record.schemaVersion !== "string" || !record.schemaVersion) {
    throw codedError("INVALID_DENSE_PROFILE", "profile.schemaVersion must be a non-empty string");
  }
  if (record.kind !== undefined && (typeof record.kind !== "string" || !record.kind)) {
    throw codedError("INVALID_DENSE_PROFILE", "profile.kind must be a non-empty string");
  }
  if (
    !Array.isArray(record.columns) ||
    record.columns.length === 0 ||
    record.columns.length > DENSE_CODEC_LIMITS.columns
  ) {
    throw codedError(
      "INVALID_DENSE_PROFILE",
      `profile.columns must contain 1-${DENSE_CODEC_LIMITS.columns} columns`
    );
  }
  const names = new Set<string>();
  const columns = record.columns.map((column, index): DenseColumn => {
    if (!isRecord(column)) {
      throw codedError("INVALID_DENSE_PROFILE", `columns[${index}] must be an object`);
    }
    const columnRecord = column as UnknownRecord;
    assertKnownKeys(columnRecord, COLUMN_KEYS, `columns[${index}]`, "INVALID_DENSE_PROFILE");
    if (typeof columnRecord.name !== "string" || !columnRecord.name) {
      throw codedError("INVALID_DENSE_PROFILE", `columns[${index}].name must be non-empty`);
    }
    if (names.has(columnRecord.name)) {
      throw codedError("INVALID_DENSE_PROFILE", `duplicate column name: ${columnRecord.name}`);
    }
    names.add(columnRecord.name);
    if (!ALLOWED_TYPES.has(columnRecord.type as DenseColumnType)) {
      throw codedError("INVALID_DENSE_PROFILE", `unsupported type for ${columnRecord.name}`);
    }
    const encoding = columnRecord.encoding ?? "identity";
    if (!ALLOWED_ENCODINGS.has(encoding as DenseEncoding)) {
      throw codedError("INVALID_DENSE_PROFILE", `unsupported encoding for ${columnRecord.name}`);
    }
    const normalized = {
      ...columnRecord,
      name: columnRecord.name,
      type: columnRecord.type as DenseColumnType,
      encoding: encoding as DenseEncoding,
    };
    validateColumnEncoding(normalized);
    if (columnRecord.nullable !== undefined && typeof columnRecord.nullable !== "boolean") {
      throw codedError("INVALID_DENSE_PROFILE", `column ${columnRecord.name}: nullable must be boolean`);
    }
    if (columnRecord.default !== undefined) validateScalar(columnRecord.default, normalized, "default");
    return normalized;
  });
  const maxRows = record.maxRows ?? DENSE_CODEC_LIMITS.rows;
  if (
    typeof maxRows !== "number" ||
    !Number.isSafeInteger(maxRows) ||
    maxRows < 1 ||
    maxRows > DENSE_CODEC_LIMITS.rows
  ) {
    throw codedError("INVALID_DENSE_PROFILE", `profile.maxRows must be 1-${DENSE_CODEC_LIMITS.rows}`);
  }
  return {
    schemaVersion: record.schemaVersion,
    kind: record.kind as string | undefined,
    columns,
    maxRows,
  };
}

function validateColumnEncoding(column: DenseColumn): void {
  if (column.encoding === "delta" && column.type !== "integer") {
    throw codedError("INVALID_DENSE_PROFILE", `column ${column.name}: delta requires integer`);
  }
  if (column.encoding === "qint") {
    if (column.type !== "number") {
      throw codedError("INVALID_DENSE_PROFILE", `column ${column.name}: qint requires number`);
    }
    if (column.unit === "blick" || /(?:blick|index|count)$/i.test(column.name)) {
      throw codedError("INVALID_DENSE_PROFILE", `column ${column.name}: exact fields cannot use qint`);
    }
    if (typeof column.scale !== "number" || !Number.isFinite(column.scale) || column.scale <= 0) {
      throw codedError("INVALID_DENSE_PROFILE", `column ${column.name}: qint requires scale > 0`);
    }
    if (
      typeof column.maxError !== "number" ||
      !Number.isFinite(column.maxError) ||
      column.maxError < column.scale / 2
    ) {
      throw codedError(
        "INVALID_DENSE_PROFILE",
        `column ${column.name}: qint requires maxError >= scale/2`
      );
    }
  }
  if (column.encoding === "dictionary") {
    if (column.type !== "string") {
      throw codedError("INVALID_DENSE_PROFILE", `column ${column.name}: dictionary requires string`);
    }
    if (
      !Array.isArray(column.dictionary) ||
      column.dictionary.length === 0 ||
      !column.dictionary.every((value) => typeof value === "string") ||
      new Set(column.dictionary).size !== column.dictionary.length
    ) {
      throw codedError(
        "INVALID_DENSE_PROFILE",
        `column ${column.name}: dictionary must contain unique strings`
      );
    }
  }
}

function validateTupleRows(rows: unknown, profile: NormalizedProfile): asserts rows is unknown[][] {
  if (!Array.isArray(rows)) throw codedError("INVALID_DENSE_ROWS", "points must be an array");
  assertAllocation(rows.length, profile.columns.length, profile.maxRows);
  for (let index = 0; index < rows.length; index += 1) {
    if (!Array.isArray(rows[index]) || rows[index].length !== profile.columns.length) {
      throw codedError(
        "INVALID_DENSE_ROWS",
        `points[${index}] must be a tuple of length ${profile.columns.length}`
      );
    }
  }
}

function encodeValue(
  value: unknown,
  column: DenseColumn,
  rowIndex: number,
  accumulators: Accumulators
): DenseScalar {
  validateScalar(value, column, `row ${rowIndex}`);
  if (value === null) return null;
  if (column.encoding === "qint") {
    const encoded = Math.round((value as number) / (column.scale as number));
    if (!Number.isSafeInteger(encoded)) {
      throw codedError("INVALID_DENSE_VALUE", `row ${rowIndex} column ${column.name}: qint overflow`);
    }
    return encoded;
  }
  if (column.encoding === "delta") {
    const numericValue = value as number;
    const delta = numericValue - (accumulators[column.name] ?? 0);
    if (!Number.isSafeInteger(delta)) {
      throw codedError("INVALID_DENSE_VALUE", `row ${rowIndex} column ${column.name}: delta overflow`);
    }
    accumulators[column.name] = numericValue;
    return delta;
  }
  if (column.encoding === "dictionary") {
    const index = (column.dictionary as string[]).indexOf(value as string);
    if (index < 0) {
      throw codedError(
        "INVALID_DENSE_VALUE",
        `row ${rowIndex} column ${column.name}: value is not in dictionary`
      );
    }
    return index;
  }
  return value;
}

function decodeValue(
  value: unknown,
  column: DenseColumn,
  rowIndex: number,
  accumulators: Accumulators
): DenseScalar {
  if (value === null) {
    validateScalar(value, column, `row ${rowIndex}`);
    return null;
  }
  if (column.encoding === "qint") {
    if (!Number.isSafeInteger(value)) {
      throw codedError("INVALID_DENSE_VALUE", `row ${rowIndex} column ${column.name}: invalid qint`);
    }
    return (value as number) * (column.scale as number);
  }
  if (column.encoding === "delta") {
    if (!Number.isSafeInteger(value)) {
      throw codedError("INVALID_DENSE_VALUE", `row ${rowIndex} column ${column.name}: invalid delta`);
    }
    const current = (accumulators[column.name] ?? 0) + (value as number);
    if (!Number.isSafeInteger(current)) {
      throw codedError(
        "INVALID_DENSE_VALUE",
        `row ${rowIndex} column ${column.name}: delta accumulated overflow`
      );
    }
    accumulators[column.name] = current;
    return current;
  }
  if (column.encoding === "dictionary") {
    const dictionary = column.dictionary as string[];
    if (
      !Number.isSafeInteger(value) ||
      (value as number) < 0 ||
      (value as number) >= dictionary.length
    ) {
      throw codedError(
        "INVALID_DENSE_VALUE",
        `row ${rowIndex} column ${column.name}: dictionary index out of bounds`
      );
    }
    return dictionary[value as number];
  }
  validateScalar(value, column, `row ${rowIndex}`);
  return value;
}

function validateScalar(
  value: unknown,
  column: DenseColumn,
  label: string
): asserts value is DenseScalar {
  if (value === null && column.nullable === true) return;
  const valid =
    column.type === "integer"
      ? Number.isSafeInteger(value)
      : column.type === "number"
        ? typeof value === "number" && Number.isFinite(value)
        : typeof value === column.type;
  if (!valid) {
    throw codedError(
      "INVALID_DENSE_VALUE",
      `${label} column ${column.name}: expected ${column.type}`
    );
  }
}

function assertAllocation(rows: number, columns: number, maxRows: number): void {
  if (
    rows > maxRows ||
    rows > DENSE_CODEC_LIMITS.rows ||
    rows * columns > DENSE_CODEC_LIMITS.cells
  ) {
    throw codedError(
      "DENSE_ALLOCATION_LIMIT",
      `dense table ${rows}x${columns} exceeds configured allocation limits`
    );
  }
}

function assertKnownKeys(
  value: UnknownRecord,
  allowed: ReadonlySet<string>,
  label: string,
  code: string
): void {
  const unknown = Object.keys(value).filter((key) => !allowed.has(key));
  if (unknown.length > 0) {
    throw codedError(code, `${label} contains unknown fields: ${unknown.join(", ")}`);
  }
}
