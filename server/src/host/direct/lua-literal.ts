import { isPlainRecord } from "../../contracts/value-shape.js";

const MAX_LITERAL_DEPTH = 32;

function encodeString(value: string): string {
  // Unicode 模式下，此范围只会匹配不成对的代理项。
  if (/[\uD800-\uDFFF]/u.test(value)) throw new TypeError("Lua 字符串包含非法 UTF-16");
  let out = '"';
  for (const byte of Buffer.from(value, "utf8")) {
    out += "\\" + String(byte).padStart(3, "0");
  }
  return out + '"';
}

function dataProperty(object: object, key: string): unknown {
  const descriptor = Object.getOwnPropertyDescriptor(object, key);
  if (!descriptor?.enumerable || !Object.hasOwn(descriptor, "value")) {
    throw new TypeError("Lua 输入只允许自有可枚举数据属性");
  }
  return descriptor.value;
}

/** 将纯数据编码成 Lua 表达式。nil 和空容器用 $sv 信封区分。 */
export function encodeLuaLiteral(value: unknown): string {
  const active = new Set<object>();
  function encode(value: unknown, depth: number): string {
    if (depth > MAX_LITERAL_DEPTH) throw new TypeError("Lua 输入嵌套超限");
    if (value === null) return '{["$sv"]="nil"}';
    if (typeof value === "boolean") return String(value);
    if (typeof value === "string") return encodeString(value);
    if (typeof value === "number") {
      if (!Number.isFinite(value)) throw new TypeError("Lua 输入只允许有限数");
      if (Object.is(value, -0)) return "-0.0";
      const text = String(value);
      // 避免 Lua 将双精度数的最短十进制写法读成不同的 64 位整数。
      return Number.isInteger(value) && !Number.isSafeInteger(value) && !text.includes("e") ? text + ".0" : text;
    }
    if (typeof value !== "object") throw new TypeError("Lua 输入不是纯数据");
    if (active.has(value)) throw new TypeError("Lua 输入含循环引用");
    active.add(value);
    try {
      if (Array.isArray(value) && Object.getPrototypeOf(value) === Array.prototype) {
        if (Reflect.ownKeys(value).length !== value.length + 1) throw new TypeError("Lua 输入数组必须密集");
        if (value.length === 0) return '{["$sv"]="array",length=0,entries={}}';
        const items: string[] = [];
        for (let i = 0; i < value.length; i++) items.push(encode(dataProperty(value, String(i)), depth + 1));
        return "{" + items.join(",") + "}";
      }
      if (!isPlainRecord(value)) throw new TypeError("Lua 输入只允许普通对象");
      const keys = Reflect.ownKeys(value);
      const entries: [string, string][] = [];
      for (const key of keys) {
        if (typeof key !== "string") throw new TypeError("Lua 输入对象只允许字符串键");
        entries.push([encodeString(key), encode(dataProperty(value, key), depth + 1)]);
      }
      // 含保留键的业务对象也经 map 信封，避免被误识别成协议标记。
      if (entries.length === 0 || Object.hasOwn(value, "$sv")) {
        return '{["$sv"]="map",entries={' + entries.map(([key, item]) => "{" + key + "," + item + "}").join(",") + "}}";
      }
      return "{" + entries.map(([key, item]) => "[" + key + "]=" + item).join(",") + "}";
    } finally {
      active.delete(value);
    }
  }
  return encode(value, 0);
}
