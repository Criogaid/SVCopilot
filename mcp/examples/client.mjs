// 从 Node（18 以上，无依赖）调用宿主内 MCP 服务器的最小示例。
// 用法：先启动装了 mcp/dwmapi.dll 的 Synthesizer V，再运行 node mcp/examples/client.mjs
//
// 要点：把一次业务操作需要的全部宿主访问写进一段 Lua，一次调用做完，只把结果带回来。
// 不要像逐个方法调用的桥那样，每读一个字段就往返一次。

const ENDPOINT = "http://127.0.0.1:28765/mcp";
let nextId = 1;

async function rpc(method, params = {}) {
  const response = await fetch(ENDPOINT, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: nextId++, method, params }),
  });
  const reply = await response.json();
  if (reply.error) throw new Error(`${method}: ${reply.error.message}`);
  return reply.result;
}

/** 调用工具并返回解析后的 JSON；工具报错时抛出，消息是宿主给出的错误文本。 */
export async function callTool(name, args = {}) {
  const result = await rpc("tools/call", { name, arguments: args });
  const text = result.content[0].text;
  if (result.isError) throw new Error(text);
  return JSON.parse(text);
}

/** 把 JS 值写成 Lua 字面量。字符串按字节转义，所以调用方的文本不会被当成 Lua 代码。 */
export function luaLiteral(value) {
  if (value === null || value === undefined) return "nil";
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new TypeError("number must be finite");
    return String(value);
  }
  if (typeof value === "boolean") return String(value);
  if (typeof value === "string") {
    const escaped = [...Buffer.from(value, "utf8")].map((byte) => "\\" + String(byte).padStart(3, "0"));
    return `"${escaped.join("")}"`;
  }
  if (Array.isArray(value)) return `{${value.map(luaLiteral).join(",")}}`;
  if (typeof value === "object") {
    return `{${Object.entries(value).map(([key, item]) => `[${luaLiteral(key)}]=${luaLiteral(item)}`).join(",")}}`;
  }
  throw new TypeError(`cannot pass a ${typeof value} to Lua`);
}

/** 执行 Lua；args 在源码里是局部变量 ARGS。 */
export function evalLua(source, args = {}) {
  return callTool("sv_eval", { source: `local ARGS = ${luaLiteral(args)}\n${source}` });
}

// 一次调用读出某条轨道所有音符。SVCopilot 里同类读取以前要几十次往返。
const READ_NOTES = `
local track = SV:getProject():getTrack(ARGS.track)
local notes = {}
for r = 1, track:getNumGroups() do
  local reference = track:getGroupReference(r)
  local group, offset = reference:getTarget(), reference:getTimeOffset()
  for n = 1, group:getNumNotes() do
    local note = group:getNote(n)
    notes[#notes + 1] = { onset = note:getOnset() + offset, duration = note:getDuration(),
                          pitch = note:getPitch(), lyrics = note:getLyrics() }
  end
end
return { track = track:getName(), notes = notes }
`;

if (process.argv[1]?.endsWith("client.mjs")) {
  await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "example", version: "0" } });
  console.log("tools:", (await rpc("tools/list")).tools.map((tool) => tool.name));
  console.log("overview:", JSON.stringify(await callTool("sv_project_overview")));

  const started = performance.now();
  const result = await evalLua(READ_NOTES, { track: 1 });
  console.log("echo:", JSON.stringify(await evalLua("return ARGS", { text: `a"b]]中文`, list: [1, 2.5, true] })));
  console.log(`track "${result.track}": ${result.notes.length} notes in ${(performance.now() - started).toFixed(1)} ms, one call`);
}
