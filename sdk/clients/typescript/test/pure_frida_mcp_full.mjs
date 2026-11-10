import { spawn } from "node:child_process";
import { once } from "node:events";

const root = new URL("../../../..", import.meta.url).pathname.replace(/^\//, "").replaceAll("/", "\\");
const python = "C:\\Python312\\python.exe";
const child = spawn(python, ["-X", "utf8", "tools/pure_frida_mcp.py", "--spawn-business", "--business-seconds", "180"], { cwd: root, stdio: ["pipe", "pipe", "pipe"] });
let buffer = Buffer.alloc(0);
const pending = new Map();
let parseError;

child.stdout.on("data", (chunk) => {
  buffer = Buffer.concat([buffer, chunk]);
  for (;;) {
    const crlf = buffer.indexOf("\r\n\r\n");
    const lf = buffer.indexOf("\n\n");
    const headerEnd = crlf >= 0 ? crlf : lf;
    if (headerEnd < 0) return;
    const separatorLength = crlf >= 0 ? 4 : 2;
    const header = buffer.subarray(0, headerEnd).toString("ascii");
    const match = header.match(/content-length:\s*(\d+)/i);
    if (!match) {
      parseError = new Error(`invalid MCP header: ${header}`);
      return;
    }
    const length = Number(match[1]);
    const start = headerEnd + separatorLength;
    if (buffer.length < start + length) return;
    const message = JSON.parse(buffer.subarray(start, start + length).toString("utf8"));
    buffer = buffer.subarray(start + length);
    const resolve = pending.get(message.id);
    if (resolve) {
      pending.delete(message.id);
      resolve(message);
    }
  }
});

function request(id, method, params) {
  return new Promise((resolve, reject) => {
    pending.set(id, resolve);
    child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, ...(params ? { params } : {}) })}\n`, (error) => {
      if (error) reject(error);
    });
  });
}

function textResult(message) {
  const text = message.result?.content?.[0]?.text;
  if (typeof text !== "string") throw new Error(`MCP error: ${JSON.stringify(message)}`);
  return JSON.parse(text);
}

try {
  const initialize = await request(1, "initialize");
  const ping = await request(2, "ping");
  const tools = (await request(3, "tools/list")).result.tools;
  const invalid = textResult(await request(4, "tools/call", { name: "note.write", arguments: { pitch: 128 } }));
  const project = textResult(await request(5, "tools/call", { name: "project.read", arguments: {} }));
  const write = textResult(await request(6, "tools/call", {
    name: "note.write",
    arguments: { pitch: 61, onset: 0, duration: 705600, lyrics: "TypeScript Frida" },
  }));
  const result = {
    status: initialize.result && ping.result && tools.length === 12 && invalid.status === "invalid_input" &&
      project.status === "passed" && project.business?.ok === true &&
      write.status === "passed" && write.business?.ok === true &&
      write.business?.attachedNotes === 1 && write.business?.attached?.pitch === 61 ? "passed" : "failed",
    client: "typescript",
    protocol: { initialize: initialize.result, ping: ping.result, toolCount: tools.length },
    invalidInput: invalid,
    projectRead: project,
    noteWrite: write,
  };
  console.log(JSON.stringify(result));
  if (result.status !== "passed") process.exitCode = 1;
} catch (error) {
  console.error(parseError ?? error);
  process.exitCode = 1;
} finally {
  child.stdin.end();
  await Promise.race([once(child, "exit"), new Promise((resolve) => setTimeout(resolve, 5000))]);
  if (!child.killed) child.kill();
}
