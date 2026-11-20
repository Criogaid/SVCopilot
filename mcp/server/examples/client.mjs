// 从 Node（18 以上，无依赖）调用宿主内 MCP 服务器的最小示例。
// 用法：先启动装了 mcp/server/dwmapi.dll 的 Synthesizer V，再运行
//   node mcp/server/examples/client.mjs            只读：读出第一条轨道的音符
//   node mcp/server/examples/client.mjs --write    读、算、写：把第一条轨道的音符全部升高一个半音（会修改当前工程，可撤销）
//
// 做法：碰宿主数据和计算分开。
//   读：一次调用把需要的数据取出来（在宿主界面线程上，几十毫秒）；
//   算：在这边的进程里算，不占用宿主，算多久界面都不卡；
//   写：一次调用把结果写回去，一步撤销。
// 不要每读写一个字段就往返一次，也不要把耗时的计算写进 Lua。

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

// 读：一次调用取出某条轨道的所有音符。reference 和 index 是写回时用来找到同一个音符的位置。
const READ_NOTES = `
local track = SV:getProject():getTrack(ARGS.track)
local notes = {}
for r = 1, track:getNumGroups() do
  local reference = track:getGroupReference(r)
  local group, offset = reference:getTarget(), reference:getTimeOffset()
  for n = 1, group:getNumNotes() do
    local note = group:getNote(n)
    notes[#notes + 1] = { reference = r, index = n, onset = note:getOnset() + offset,
                          duration = note:getDuration(), pitch = note:getPitch(), lyrics = note:getLyrics() }
  end
end
return { track = track:getName(), notes = notes }
`;

// 写：一次调用写回新音高。计算期间用户可能改过工程，所以先核对每个音符还是读到时的样子，
// 全部对得上才开始修改；对不上就报错，什么都不改。
const WRITE_PITCHES = `
local project = SV:getProject()
local track = project:getTrack(ARGS.track)
local targets = {}
for i, change in ipairs(ARGS.changes) do
  local reference = change.reference <= track:getNumGroups() and track:getGroupReference(change.reference)
  local group = reference and reference:getTarget()
  local note = group and change.index <= group:getNumNotes() and group:getNote(change.index)
  if not note or note:getPitch() ~= change.from then
    error("the project changed since it was read; read it again", 0)
  end
  targets[i] = note
end
project:newUndoRecord()
for i, change in ipairs(ARGS.changes) do targets[i]:setPitch(change.to) end
return #targets
`;

/** 算：纯计算，不碰宿主。这里只是升高一个半音；真实的调校算法放在这个位置。 */
function transpose(notes, semitones) {
  return notes.map((note) => ({ reference: note.reference, index: note.index, from: note.pitch, to: note.pitch + semitones }));
}

if (process.argv[1]?.endsWith("client.mjs")) {
  await rpc("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "example", version: "0" } });
  console.log("tools:", (await rpc("tools/list")).tools.map((tool) => tool.name));
  console.log("overview:", JSON.stringify(await callTool("sv_project_overview")));

  let started = performance.now();
  const result = await evalLua(READ_NOTES, { track: 1 });
  console.log(`read: track "${result.track}", ${result.notes.length} notes in ${(performance.now() - started).toFixed(1)} ms`);

  if (process.argv.includes("--write")) {
    const changes = transpose(result.notes, 1);
    started = performance.now();
    const written = await evalLua(WRITE_PITCHES, { track: 1, changes });
    console.log(`write: ${written} notes in ${(performance.now() - started).toFixed(1)} ms, one undo step`);
    // 用同一份旧数据再写一次：工程已经变了，应当被拒绝。
    const stale = await evalLua(WRITE_PITCHES, { track: 1, changes }).then(() => "accepted", (error) => error.message);
    console.log("write with stale data:", stale);
  }
}
