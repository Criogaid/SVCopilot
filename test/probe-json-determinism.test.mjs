import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import test from "node:test";
import { fileURLToPath } from "node:url";

// SVApiSurfaceProbe 的 evidence 编码规则。
//
// 与 runtime bridge 刻意不同的一点：探针**排序对象键**。理由是 evidence 契约——
// 同一宿主两次采集必须能逐字节比对，而 Lua 的 pairs 是哈希序。runtime bridge 不排序，
// 因为它的消费者按语义解析，键序不是协议的一部分（见 bridge-json-wire.test.mjs）。
//
// 因此这里断言的不是 stringify(x) === stringify(x)（那几乎是空断言），而是：
// **插入顺序不同、语义等价**的 capture 编码成同一组精确字节，且结果能被 Node 解析。
//
// 另外设一道值域门禁。探针的 escapeString 只处理 \\ " \b \f \n \r \t，**不**把其余
// 控制字符转成 \u00XX。目前之所以仍产出合法 JSON，靠的是输入约束：采集到的字符串只有
// 标识符、点分名和短状态码。这不是"无害的差异"，而是一条未被代码保证的前提——
// 一旦控制字符进入 capture，写出的 evidence 就不是合法 JSON。门禁把这条前提变成
// 可执行的断言：若探针开始接受控制字符，测试失败，而不是把非法 JSON 记作 quirk。

const testDir = path.dirname(fileURLToPath(import.meta.url));
const productDir = path.resolve(testDir, "..", "..");
const luaBin =
  process.env.LUA_BIN ||
  path.join(productDir, "scripts", "SynthVCopilotResearch", "unsafe-experiment", "lua.exe");
const probeScript = path.join(testDir, "..", "staging", "SVApiSurfaceProbe.lua");
const harnessScript = path.join(testDir, "probe_json_harness.lua");
const repoRoot = path.resolve(testDir, "..");

function runHarness() {
  const result = spawnSync(luaBin, [harnessScript, probeScript], {
    encoding: "utf8",
    cwd: repoRoot,
    windowsHide: true,
  });
  assert.equal(
    result.status,
    0,
    `probe harness failed: ${result.stderr || result.stdout || "no output"}`
  );
  // 夹具以 hex 传输每段被测输出：被测内容本身可能不是合法 JSON（值域门禁要证明这点），
  // 所以传输层不能依赖 JSON 转义。
  const raw = JSON.parse(result.stdout);
  const decode = (map) =>
    Object.fromEntries(
      Object.entries(map).map(([key, hex]) => [key, Buffer.from(hex, "hex").toString("utf8")])
    );
  return { captures: decode(raw.captures), scalars: decode(raw.scalars) };
}

test("probe encoding is byte-identical across different insertion orders", (t) => {
  if (!existsSync(luaBin)) {
    t.skip(`Lua interpreter not found: ${luaBin}`);
    return;
  }
  const { captures } = runHarness();

  // A / B 键插入顺序完全相反；C 先插入再删除 40 个临时键以扰乱哈希布局。
  assert.equal(captures.A, captures.B, "reversed insertion order changed the bytes");
  assert.equal(captures.A, captures.C, "hash-layout churn changed the bytes");

  // 排序是可见的：classes 之前、host 之后，键必须按字典序出现。
  const keyOrder = [...captures.A.matchAll(/"(classes|host|probe|semanticProbes)":/g)].map(
    (match) => match[1]
  );
  assert.deepEqual(
    keyOrder,
    ["classes", "host", "probe", "semanticProbes"],
    "top-level keys must be sorted, which is what makes captures comparable"
  );
});

test("probe output parses as valid JSON and preserves the capture shape", (t) => {
  if (!existsSync(luaBin)) {
    t.skip(`Lua interpreter not found: ${luaBin}`);
    return;
  }
  const { captures } = runHarness();

  const parsed = JSON.parse(captures.A);
  assert.deepEqual(parsed, {
    classes: [
      { members: ["getPitch", "setPitch"], name: "Note" },
      { members: ["getFileName"], name: "Project" },
    ],
    host: { platform: "win32", version: "2.2.1", versionNumber: 131585 },
    probe: { readOnly: true, version: 2 },
    semanticProbes: [{ key: "a", status: "confirmed" }],
  });

  // 数组顺序绝不能被排序影响：classes 的次序承载语义。
  assert.equal(parsed.classes[0].name, "Note");
  assert.equal(parsed.classes[1].name, "Project");
});

test("every value the probe declares as safe encodes to valid JSON", (t) => {
  if (!existsSync(luaBin)) {
    t.skip(`Lua interpreter not found: ${luaBin}`);
    return;
  }
  const { scalars } = runHarness();

  // 声明的安全值域：标识符、点分名、短状态码、数字、布尔、空串。
  for (const key of [
    "identifier",
    "dottedName",
    "statusCode",
    "integer",
    "float",
    "boolTrue",
    "emptyString",
    "namedEscape",
  ]) {
    assert.doesNotThrow(
      () => JSON.parse(scalars[key]),
      `probe output for ${key} must be valid JSON: ${scalars[key]}`
    );
  }

  assert.equal(JSON.parse(scalars.identifier), "getPitch");
  assert.equal(JSON.parse(scalars.dottedName), "Note.getPitch");
  assert.equal(JSON.parse(scalars.statusCode), "confirmed");
  assert.equal(JSON.parse(scalars.integer), 131585);
  assert.equal(JSON.parse(scalars.float), 0.5);
  assert.equal(JSON.parse(scalars.boolTrue), true);
  assert.equal(JSON.parse(scalars.emptyString), "");
  // 具名转义在安全值域内，必须正确往返。
  assert.equal(JSON.parse(scalars.namedEscape), 'line\nbreak\ttab\\slash"quote');
});

test("GATE: raw control characters would break the probe's output, so they must never enter a capture", (t) => {
  if (!existsSync(luaBin)) {
    t.skip(`Lua interpreter not found: ${luaBin}`);
    return;
  }
  const { scalars } = runHarness();

  // 这两项证明前提是真的未被代码保证：探针把裸 C0 控制字符原样写出，结果不是合法
  // JSON（0x7F DEL 在 JSON 字符串里合法，所以 rawDel 不在断言内）。
  assert.throws(
    () => JSON.parse(scalars.rawControl),
    SyntaxError,
    "rawControl unexpectedly parsed; if the probe started escaping C0 control " +
      "characters, delete this gate and assert the stronger guarantee instead"
  );
  // DEL 是合法 JSON 字符串内容，探针不转义它并无问题——记录以免被误当缺陷。
  assert.equal(JSON.parse(scalars.rawDel), "x\u007Fy");

  // 因此门禁的真实内容是：capture 里出现的每个字符串都必须落在安全值域内。
  // 采集端只产出成员名、类名、点分名与固定状态码；下面锁定这条约束的形状。
  const SAFE_STRING = /^[A-Za-z0-9_.\- ]*$/;
  const capture = JSON.parse(runHarness().captures.A);
  const offenders = [];
  const walk = (value, keyPath) => {
    if (typeof value === "string") {
      if (!SAFE_STRING.test(value)) offenders.push(`${keyPath} = ${JSON.stringify(value)}`);
      return;
    }
    if (Array.isArray(value)) {
      value.forEach((item, index) => walk(item, `${keyPath}[${index}]`));
      return;
    }
    if (value && typeof value === "object") {
      for (const [key, item] of Object.entries(value)) {
        if (!SAFE_STRING.test(key)) offenders.push(`key ${keyPath}.${JSON.stringify(key)}`);
        walk(item, `${keyPath}.${key}`);
      }
    }
  };
  walk(capture, "$");
  assert.deepEqual(
    offenders,
    [],
    `capture strings must stay inside the probe's safe value domain: ${offenders.join(", ")}`
  );
});
