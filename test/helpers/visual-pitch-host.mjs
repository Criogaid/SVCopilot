import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { DirectHostSession } from "../../server/dist/host/direct/direct-session.js";
import { encodeLuaLiteral } from "../../server/dist/host/direct/lua-literal.js";
import { listenFakeDirectHost } from "./fake-direct-host.mjs";
import { visualPhrase } from "../../tools/lib/visual-pitch-phrase.mjs";

const harness = fileURLToPath(new URL("../direct-lua-harness.lua", import.meta.url));
const fixture = readFileSync(new URL("../direct-pitch-fixture.lua", import.meta.url), "utf8").replaceAll("\r\n", "\n");
const toolNames = ["sv_host_info", "sv_eval"];
const toolResult = (value, luaExecuted, isError = false) => ({
  content: [{ type: "text", text: JSON.stringify(value) }], isError,
  _meta: { "sv-mcp/luaExecuted": luaExecuted },
});

// state 是每次 Lua 调用的输入。selectedNoteIndices 使用宿主原生的一基索引。
export async function openVisualPitchHost() {
  const luaBin = process.env.LUA_BIN ? resolve(process.env.LUA_BIN)
    : fileURLToPath(new URL("../../../scripts/SynthVCopilotResearch/unsafe-experiment/lua.exe", import.meta.url));
  const quarter = 705600000;
  const offset = 2 * quarter, pitchOffset = 2;
  const { notes, existing, selectedNativeIndices } = visualPhrase;
  const state = {
    quarter, offset, pitchOffset, uuid: "uuid-visual-pitch", fileName: "", sampleShift: 0,
    notes: notes.map(({ beat, duration, midi, detuneCents }) => ({
      onset: beat * quarter - offset, duration: duration * quarter, pitch: midi - pitchOffset, detune: detuneCents,
    })),
    selectedNoteIndices: [...selectedNativeIndices],
    controls: [{
      kind: "curve", position: existing.beat * quarter - offset, pitch: existing.midi - pitchOffset,
      points: existing.points.map(([time, value]) => [time * quarter, value]), scriptData: { external: true },
    }],
  };

  const fake = await listenFakeDirectHost(({ json: { method, params } }) => {
    if (method === "initialize") return {
      result: { protocolVersion: "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } },
    };
    if (method === "tools/list") return { result: { tools: toolNames.map((name) => ({ name })) } };
    if (method !== "tools/call") return { error: { code: -32601, message: "Unknown fixture method" } };
    if (params.name === "sv_host_info") return {
      result: toolResult({ pid: 123, imageBase: "0x1000", productVersion: "2.3.0.0" }, false),
    };
    if (params.name !== "sv_eval" || typeof params.arguments?.source !== "string") {
      return { error: { code: -32602, message: "Invalid fixture tool call" } };
    }

    const { source } = params.arguments;
    try {
      const fixtureInput = "local state = " + encodeLuaLiteral(state) + "\n" + fixture;
      const run = spawnSync(luaBin, [harness], {
        input: Buffer.from(Buffer.byteLength(source) + "\n" + source + fixtureInput),
        encoding: "utf8", windowsHide: true, timeout: 5000,
      });
      if (run.error) throw run.error;
      if (run.status !== 0) throw new Error(run.stderr || `Lua exited with status ${run.status}`);
      const { result, controls } = JSON.parse(run.stdout);
      if (result.version === 1 && result.program === "commitPitchControlsV1" && result.kind === "write") {
        // Lua 将空表输出为数组。保留 scriptData 的对象形状，便于回传生成控件的标识。
        state.controls = controls.map(({ points, scriptData, ...row }) => ({
          ...row, ...(row.kind === "curve" ? { points } : {}),
          scriptData: Object.fromEntries(Object.entries(scriptData)),
        }));
      }
      return { result: toolResult(result, true) };
    } catch (error) {
      return { result: toolResult(String(error), true, true) };
    }
  });

  const session = new DirectHostSession({ testEndpoint: fake.endpoint });
  return {
    session, endpoint: fake.endpoint, state,
    async close() {
      await session.close();
      await fake.close();
    },
  };
}
