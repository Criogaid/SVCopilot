import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import test from "node:test";

import { sha256ColonFromText, stableStringify } from "../tools/lib/stable-json.mjs";

// evidence 工具链的稳定序列化黄金测试。
//
// 这些断言的作用是**冻结既有行为**，包括几处刻意保留的瑕疵：该实现在若干输入下输出
// 非合法 JSON，并且不调用 toJSON。受版本控制的 evidence 文件里的 sha256: 值就是用它
// 算出来的，所以任何"顺手修正"都会让历史证据不可复现。
//
// 要更严格的规范化请用 server/src/foundation/canonical-json.js（不同前缀、不同消费者）。

test("object keys are sorted recursively, arrays keep their order", () => {
  assert.equal(stableStringify({ b: 1, a: { d: 2, c: 3 } }), '{"a":{"c":3,"d":2},"b":1}');
  assert.equal(stableStringify([3, 1, 2]), "[3,1,2]");
  assert.equal(stableStringify({ z: [2, 1], a: [1, 2] }), '{"a":[1,2],"z":[2,1]}');
});

test("key order is byte-order on the JS string, not locale-aware", () => {
  // Array.prototype.sort 的默认比较是 UTF-16 码元序：大写字母在小写之前，
  // 带音标字符排在 ASCII 之后。locale 感知的排序会给出不同结果，从而改变 hash。
  assert.equal(
    stableStringify({ "ü": 1, a: 2, Z: 3, "é": 4 }),
    '{"Z":3,"a":2,"é":4,"ü":1}'
  );
});

test("numeric-like keys follow JS property enumeration then string sort", () => {
  // 整数样式的 key 在 Object.keys 里已按数值升序排列，随后被当作字符串再排一次，
  // 于是 "10" 落在 "9" 之前。
  assert.equal(stableStringify({ 10: 1, 9: 2, 1: 3 }), '{"1":3,"10":1,"9":2}');
});

test("unicode values pass through as JSON.stringify emits them", () => {
  assert.equal(stableStringify({ k: "日本語ü" }), '{"k":"日本語ü"}');
});

test("empty containers and the empty-string key", () => {
  assert.equal(stableStringify({}), "{}");
  assert.equal(stableStringify([]), "[]");
  assert.equal(stableStringify({ "": 1 }), '{"":1}');
});

test("negative zero collapses to 0", () => {
  assert.equal(stableStringify(-0), "0");
  assert.equal(stableStringify([-0, 0]), "[0,0]");
  assert.equal(stableStringify({ a: -0 }), '{"a":0}');
});

test("floats keep their shortest round-trip form", () => {
  assert.equal(stableStringify(0.1 + 0.2), "0.30000000000000004");
  assert.equal(stableStringify(1e21), "1e+21");
  assert.equal(stableStringify(1.5), "1.5");
});

test("non-finite numbers become null, as JSON.stringify does", () => {
  assert.equal(stableStringify(NaN), "null");
  assert.equal(stableStringify(Infinity), "null");
  assert.equal(stableStringify(-Infinity), "null");
});

test("unsafe integers lose precision silently", () => {
  // 9007199254740993 无法用 double 表示，落到 ...992。canonical-json 会拒绝这种值，
  // 这里保持沉默——是既有行为。
  assert.equal(stableStringify(9007199254740993), "9007199254740992");
});

test("null and top-level undefined", () => {
  assert.equal(stableStringify(null), "null");
  // JSON.stringify(undefined) 返回 undefined 而不是字符串，于是模板拼接出 "undefined"。
  assert.equal(stableStringify(undefined), undefined);
});

test("KNOWN QUIRK: undefined inside an object emits invalid JSON", () => {
  // 既有行为，刻意不修：JSON.stringify 会丢掉这类键，本实现保留它并写出裸 undefined。
  const out = stableStringify({ a: undefined, b: 1 });
  assert.equal(out, '{"a":undefined,"b":1}');
  assert.throws(() => JSON.parse(out), SyntaxError, "output is intentionally not valid JSON");
});

test("KNOWN QUIRK: undefined and holes inside an array emit invalid JSON", () => {
  assert.equal(stableStringify([1, undefined, 2]), "[1,,2]");
  // eslint-disable-next-line no-sparse-arrays
  assert.equal(stableStringify([1, , 3]), "[1,,3]");
  assert.throws(() => JSON.parse(stableStringify([1, undefined, 2])), SyntaxError);
});

test("KNOWN QUIRK: toJSON is never consulted", () => {
  // JSON.stringify(new Date(0)) 会给出 ISO 字符串；本实现先按对象展开，Date 没有可枚举
  // 自有属性，于是变成 {}。任何依赖 Date 的 evidence 都会丢失时间信息。
  assert.equal(stableStringify(new Date(0)), "{}");
  assert.equal(stableStringify({ d: new Date(0) }), '{"d":{}}');
  assert.equal(stableStringify({ toJSON: () => ({ z: 1 }) }), '{"toJSON":undefined}');
});

test("KNOWN QUIRK: Map and Set degrade to empty objects", () => {
  assert.equal(stableStringify(new Map([["a", 1]])), "{}");
  assert.equal(stableStringify(new Set([1, 2])), "{}");
});

test("KNOWN QUIRK: function values and symbol keys are dropped or emitted as undefined", () => {
  assert.equal(stableStringify({ f() {}, a: 1 }), '{"a":1,"f":undefined}');
  assert.equal(stableStringify({ [Symbol("s")]: 1, a: 2 }), '{"a":2}');
});

test("KNOWN QUIRK: cyclic input overflows the stack instead of erroring cleanly", () => {
  const cyclic = { a: 1 };
  cyclic.self = cyclic;
  assert.throws(() => stableStringify(cyclic), RangeError);
});

test("sha256ColonFromText uses the colon prefix and hex digest", () => {
  const text = '{"a":1}';
  const expected = `sha256:${createHash("sha256").update(text).digest("hex")}`;
  assert.equal(sha256ColonFromText(text), expected);
  assert.match(sha256ColonFromText(text), /^sha256:[a-f0-9]{64}$/);
});

test("sha256ColonFromText is stable for a known input", () => {
  // 固定向量：防止有人改了编码或前缀。
  assert.equal(
    sha256ColonFromText(""),
    "sha256:e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
  );
});

test("the prefix is deliberately NOT canonical-json's underscore form", async () => {
  // evidence 侧是 sha256:，server content hash 是 sha256_。两种格式都已对外可见，
  // 不能择一统一。
  const { contentHash } = await import("../server/dist/foundation/canonical-json.js");
  assert.match(contentHash({ a: 1 }), /^sha256_/);
  assert.match(sha256ColonFromText('{"a":1}'), /^sha256:/);
});

test("stableStringify differs from canonicalize, so the two must not be swapped", async () => {
  // 具体的分歧证据：canonicalize 拒绝 undefined 值，stableStringify 把它写出来。
  const { canonicalize } = await import("../server/dist/foundation/canonical-json.js");
  assert.equal(stableStringify({ a: undefined, b: 1 }), '{"a":undefined,"b":1}');
  assert.throws(() => canonicalize({ a: undefined, b: 1 }));
});
