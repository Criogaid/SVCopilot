import { parse, stringify } from 'lossless-json';

export type JsonValue = null | boolean | number | bigint | string | JsonValue[] | { [key: string]: JsonValue };
export type JsonObject = { [key: string]: JsonValue };
const MIN_I64 = -(1n << 63n), MAX_I64 = (1n << 63n) - 1n;

function validate(value: unknown, ancestors = new Set<object>()): asserts value is JsonValue {
  if (value === null || typeof value === 'boolean' || typeof value === 'string') return;
  if (typeof value === 'bigint') {
    if (value < MIN_I64 || value > MAX_I64) throw new RangeError('Integer is outside signed64');
    return;
  }
  if (typeof value === 'number') {
    if (!Number.isFinite(value) || (Number.isInteger(value) && !Number.isSafeInteger(value)))
      throw new RangeError('Use bigint for wide integers; numbers must be finite and safe when integral');
    return;
  }
  if (typeof value !== 'object' || (!Array.isArray(value) &&
      Object.getPrototypeOf(value) !== Object.prototype && Object.getPrototypeOf(value) !== null))
    throw new TypeError('Only plain JSON values and signed64 bigint are supported');
  if (ancestors.has(value)) throw new TypeError('Cyclic JSON input');
  ancestors.add(value);
  if (Array.isArray(value)) {
    for (let i = 0; i < value.length; ++i) validate(value[i], ancestors);
  } else for (const key of Object.keys(value)) validate((value as Record<string, unknown>)[key], ancestors);
  ancestors.delete(value);
}

/** Wide integers are emitted as raw JSON integer tokens, never quoted strings. */
export function encodeJson(value: JsonValue): string {
  validate(value);
  const text = stringify(value);
  if (text === undefined) throw new TypeError('JSON serialization failed');
  return text;
}

/** Safe integer tokens become number; other signed64 integer tokens become bigint.
 * Decimal/exponent tokens follow native DOUBLE semantics. Duplicate keys fail. */
export function decodeJson(text: string): JsonValue {
  return parse(text, null, { parseNumber: (token: string) => {
    if (/^-?\d+$/.test(token)) {
      const value = BigInt(token);
      if (value < MIN_I64 || value > MAX_I64) throw new RangeError('Integer result is outside signed64');
      return value >= BigInt(Number.MIN_SAFE_INTEGER) && value <= BigInt(Number.MAX_SAFE_INTEGER) ? Number(value) : value;
    }
    const value = Number(token);
    if (!Number.isFinite(value)) throw new RangeError('Nonfinite numeric result');
    return value;
  } }) as JsonValue;
}
