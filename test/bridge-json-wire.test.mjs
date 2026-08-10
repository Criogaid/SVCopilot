import "./helpers/pipe-namespace.mjs";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import path from "node:path";
import { spawn, spawnSync } from "node:child_process";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { PipeRelay } from "../server/dist/host/protocol/transport-pipe.js";

// Bridge JSON wire 一致性：Node <-> 真实 Lua 桥的双向编解码。
//
// 为什么必须跑真实脚本而不是把 Lua 的 JSON 复制进测试：三个 staging 脚本必须各自
// 独立可分发（SV 不支持跨脚本 require），复制一份到测试里只会变成第四份实现，
// 而且它一旦漂移，测试反而会为错误行为背书。
//
// 有意的差异，本文件不试图统一（记录在此以免被误当 bug 修掉）：
//
//   1. Bridge 的对象键顺序不稳定（Lua pairs 是哈希序），协议因此**按语义**解析，
//      键序不是 runtime 契约。所有 egress 断言都在 JSON.parse 之后比较结构。
//   2. Probe 排序键是 evidence 的要求（跨 capture 逐字节可比），与 runtime 桥
//      刻意不同 —— 见 test/probe-json-determinism.test.mjs。
//   3. 空数组/空对象在 Lua 侧同为 `{}`，无法自行区分。协议靠调用方显式的
//      resultShape/resultLength 恢复类型，而不是靠 JSON 形状猜测。
//
// 所以本文件测的是「协议真实承诺的东西」，不是任意 JSON 的无损互转。

const testDir = path.dirname(fileURLToPath(import.meta.url));
const productDir = path.resolve(testDir, "..", "..");
const luaBin =
  process.env.LUA_BIN ||
  path.join(productDir, "scripts", "SynthVCopilotResearch", "unsafe-experiment", "lua.exe");
const bridgeScript = path.join(testDir, "..", "staging", "StartSynthVCopilotPipe.lua");
const harnessScript = path.join(testDir, "json_wire_harness.lua");
const dispatcherTest = path.join(testDir, "dispatcher_test.lua");
const repoRoot = path.resolve(testDir, "..");

async function withBridge(t, run) {
  const relay = new PipeRelay({ timeoutMs: 5000 });
  await relay.init();
  const child = spawn(luaBin, [harnessScript, bridgeScript], {
    env: process.env,
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true,
  });
  let stderr = "";
  child.stderr.on("data", (chunk) => (stderr += chunk));
  child.stdout.resume();

  t.after(async () => {
    if (child.exitCode === null) child.kill();
    await relay.close();
    if (stderr.trim()) console.error(`[lua stderr] ${stderr.trim()}`);
  });

  const roots = await relay.call({ op: "root" });
  const wire = await relay.call({
    op: "call",
    handle: roots.project.__handle__,
    method: "getWire",
    args: [],
  });
  return run(relay, wire.__handle__);
}

// ---------------------------------------------------------------- Ingress

test(
  "ingress: Node request values arrive at Lua with the intended type and shape",
  { timeout: 20000 },
  async (t) => {
    if (!existsSync(luaBin)) {
      t.skip(`Lua interpreter not found: ${luaBin}`);
      return;
    }
    await withBridge(t, async (relay, handle) => {
      const echo = (value) =>
        relay.call({ op: "call", handle, method: "echo", args: [value] });
      const describe = () =>
        relay.call({ op: "call", handle, method: "describe", args: [] });

      // 嵌套对象：Lua 侧必须看到一个 table，键数正确。
      await echo({ a: { b: { c: 1 } }, d: [1, 2, 3] });
      let observed = await describe();
      assert.equal(observed.kind, "table");
      assert.equal(observed.keyCount, 2);
      assert.deepEqual(observed.keys, ["a", "d"]);

      // 嵌套数组：Lua 侧的 # 长度必须与 Node 发出的元素数一致。
      await echo([1, [2, [3, 4]], 5]);
      observed = await describe();
      assert.equal(observed.kind, "table");
      assert.equal(observed.arrayLength, 3);

      // 空参数数组：args:[] 本身是协议最常见的形状，必须不报错。
      assert.equal(
        await relay.call({ op: "call", handle, method: "emit", args: ["plain"] }),
        "hello"
      );

      // 短控制转义（\n \t \\ \" /）与 \u00XX 形式：Node 的 JSON.stringify 对
      // <0x20 一律发 \u00XX，桥的 parse_str_val 必须都能还原。
      for (const [label, text] of [
        ["named escapes", 'a\nb\tc\\d"e/f'],
        ["u00XX control", "abc"],
        ["DEL", "xy"],
        ["BMP unicode", "あ中é"],
        // 注意：Node 的 JSON.stringify 把星平面字符按原始 UTF-8 字节发出，不发
        // \uD83C\uDFB5 代理对转义。所以这一行走的是"原始 UTF-8 透传"路径，
        // **不覆盖** parse_str_val 里的代理对合并分支。那条分支只有在手工注入
        // 原始帧时才可达，由 test/dispatcher_test.lua 的
        // "\u escapes round-trip" 用例覆盖（实测：破坏合并逻辑会让它失败）。
        ["astral raw utf-8", "🎵"],
        ["empty string", ""],
      ]) {
        const back = await echo(text);
        assert.equal(back, text, `ingress round-trip failed for ${label}`);
        observed = await describe();
        assert.equal(observed.kind, "string", `${label} did not arrive as a Lua string`);
        assert.equal(observed.value, text, `${label} differs on the Lua side`);
      }

      // 安全整数边界：Lua 5.4 有独立整数子类型，边界必须仍是 integer 而非 float。
      //
      // isInteger 这一格不是冗余装饰。实测：把 parse_num_val 与 unmarshal 两处同时改成
      // 产出 float 后，echo 的**值**仍精确往返 9007199254740991，只有 isInteger 变
      // false——所以按值断言单独放不住这条契约，子类型必须单独断言。
      // 另外，桥有两层整数处理（parse_num_val 的 tonumber 已返回 integer，unmarshal:323
      // 的整型浮点收窄因此对本输入不可达）。两层互为冗余：只改一层，断言仍通过。
      for (const value of [0, -42, 9007199254740991, -9007199254740991]) {
        assert.equal(await echo(value), value, `ingress integer ${value}`);
        observed = await describe();
        assert.equal(observed.kind, "number");
        assert.equal(observed.isInteger, true, `${value} lost its integer subtype`);
      }

      // 浮点：必须以 float 到达，且值可往返。
      for (const value of [0.1, 1.5e-7, 1e21, -0.5]) {
        assert.equal(await echo(value), value, `ingress float ${value}`);
        observed = await describe();
        assert.equal(observed.kind, "number");
        assert.equal(observed.isInteger, false, `${value} arrived as an integer`);
      }

      assert.equal(await echo(true), true);
      assert.equal(await echo(false), false);
    });
  }
);

// ----------------------------------------------------------------- Egress

test(
  "egress: Lua results parse as valid JSON and match semantically in Node",
  { timeout: 20000 },
  async (t) => {
    if (!existsSync(luaBin)) {
      t.skip(`Lua interpreter not found: ${luaBin}`);
      return;
    }
    await withBridge(t, async (relay, handle) => {
      const emit = (name) => relay.call({ op: "call", handle, method: "emit", args: [name] });

      // 字符串类：PipeRelay 已用 JSON.parse 解过帧，所以能取到值本身就证明
      // 桥写出的是合法 JSON。逐项再比语义。
      assert.equal(await emit("plain"), "hello");
      assert.equal(await emit("control"), 'abc\nd\te\\f"g/h');
      assert.equal(await emit("del"), "xy");
      assert.equal(await emit("bmp"), "あ中é");
      assert.equal(await emit("astral"), "🎵");
      assert.equal(await emit("emptyString"), "");
      assert.equal(await emit("solidus"), "a/b");

      // 数字类：安全整数边界不得丢精度，浮点按值比较。
      assert.equal(await emit("maxSafe"), 9007199254740991);
      assert.equal(await emit("minSafe"), -9007199254740991);
      assert.equal(await emit("zero"), 0);
      assert.equal(await emit("negative"), -42);
      assert.equal(await emit("float"), 0.1);
      assert.equal(await emit("smallFloat"), 1.5e-7);
      assert.equal(await emit("bigFloat"), 1e21);
      assert.equal(await emit("boolTrue"), true);
      assert.equal(await emit("boolFalse"), false);

      // 嵌套纯数据表必须内联展开，不能退化成 handle。
      const nested = await relay.call({ op: "call", handle, method: "nested", args: [] });
      assert.deepEqual(nested, {
        outer: { inner: { leaf: "deep" }, list: [1, 2, 3] },
        flag: true,
      });

      // tuple：宿主惯用的定长数组（Automation 的 {blick, value}）。
      assert.deepEqual(await relay.call({ op: "call", handle, method: "tuple", args: [] }), [
        705600000, 0.5,
      ]);
      assert.deepEqual(await relay.call({ op: "call", handle, method: "tupleList", args: [] }), [
        [0, 0],
        [705600000, 0.5],
      ]);

      // 键名含控制字符/引号/非 ASCII：桥必须转义键，否则帧不合法。
      const oddKeys = await relay.call({ op: "call", handle, method: "oddKeys", args: [] });
      assert.equal(oddKeys["a\nb"], 1);
      assert.equal(oddKeys['quote"key'], 2);
      assert.equal(oddKeys["あ"], 3);

      // legacy 路径的特殊数字：降级为 null，绝不写出裸 nan/inf（那不是合法 JSON）。
      // 这三个是宿主替身上的独立方法，不在 emit 的素材表里。
      for (const method of ["nan", "posInf", "negInf"]) {
        assert.equal(
          await relay.call({ op: "call", handle, method, args: [] }),
          null,
          `legacy ${method} must degrade to null`
        );
      }

      // typed-v2 路径：同样的特殊数字用 $sv 信封无损承载。
      const typedNan = await relay.call({
        op: "call",
        handle,
        method: "nan",
        args: [],
        resultFormat: "typed-v2",
      });
      assert.deepEqual(typedNan, { $sv: "number", value: "nan" });

      // 空容器：Lua 侧 {} 的类型由调用方的 resultShape 显式恢复，而不是猜测。
      assert.deepEqual(
        await relay.call({
          op: "call",
          handle,
          method: "emptyTable",
          args: [],
          resultFormat: "typed-v2",
          resultShape: "array",
          resultLength: 0,
        }),
        { $sv: "array", length: 0, entries: {} }
      );
      // 同一个 Lua 值，不声明 shape 时按对象解析 —— 这正是为什么协议不能依赖
      // JSON 形状来判断空容器类型。
      assert.deepEqual(
        await relay.call({ op: "call", handle, method: "emptyTable", args: [] }),
        {}
      );
    });
  }
);

// -------------------------------------------------------------- Handshake

test(
  "the handshake frame the bridge writes is valid JSON with the negotiated fields",
  { timeout: 20000 },
  async (t) => {
    if (!existsSync(luaBin)) {
      t.skip(`Lua interpreter not found: ${luaBin}`);
      return;
    }
    // 握手也走 json.stringify（staging/StartSynthVCopilotPipe.lua 的 hello 帧），
    // 因此它同样属于 egress 契约。PipeRelay 解析成功即证明它是合法 JSON。
    await withBridge(t, async (relay) => {
      const status = relay.getStatus();
      assert.equal(status.state, "attached", "handshake must have completed");
      assert.ok(
        Array.isArray(status.hostOps) && status.hostOps.includes("read_note_fingerprints_v1"),
        `handshake must advertise negotiated opcodes, got ${JSON.stringify(status.hostOps)}`
      );
    });
  }
);

// ------------------------------------------------- dispatcher regression

test(
  "the Lua dispatcher regression suite passes against the shipped bridge",
  { timeout: 60000 },
  (t) => {
    if (!existsSync(luaBin)) {
      t.skip(`Lua interpreter not found: ${luaBin}`);
      return;
    }

    // test/dispatcher_test.lua 拥有这 42 项检查的全部逻辑，Node 只负责启动与汇报。
    // 它此前只能手工运行，因此这批针对真实桥的回归从未进入 npm test。
    const result = spawnSync(luaBin, [dispatcherTest, bridgeScript], {
      encoding: "utf8",
      cwd: repoRoot,
      windowsHide: true,
    });

    const stdout = result.stdout ?? "";
    const stderr = result.stderr ?? "";
    // 成功时不回显 42 行 PASS；失败时才把两个流附上。
    const detail = () =>
      `exit=${result.status}\n--- stdout ---\n${stdout}\n--- stderr ---\n${stderr}`;

    assert.equal(result.status, 0, `dispatcher_test.lua failed: ${detail()}`);
    // 只看退出码不够：脚本若在建立检查之前就提前 os.exit(0)，退出码仍是 0。
    // 汇总行把"真的跑完了 43 项"变成断言的一部分。
    assert.match(
      stdout,
      /\b43 passed, 0 failed\b/,
      `dispatcher_test.lua did not report a full clean run: ${detail()}`
    );
  }
);
