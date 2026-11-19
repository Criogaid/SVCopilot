import { Buffer } from "node:buffer";

export const jsonBytes = (value) => Buffer.byteLength(JSON.stringify(value), "utf8");

function category({ op, method }) {
  if (op === "free") return "release";
  if (op === "root" || method === "getHostInfo") return "roots";
  if (op === "ping") return "health";
  if (op === "read_note_fingerprints_v1") return "bulk_read";
  if (method === "newUndoRecord") return "undo";
  if (/^(set|add|remove|clear|select|unselect|seek|play|loop|stop|simplify)/.test(method ?? "")) {
    return "write";
  }
  if (method === "clone" || method === "create") return "allocate";
  return "read";
}

// 在 HostBridge.call 边界测量模拟 PIPE JSON 帧，不含 LF、轮询和握手。只保留方法和字节数。
export function traceHostBridge(bridge) {
  const requests = [];
  let sequence = 0;
  const call = async (command) => {
    const id = ++sequence;
    const { op, method } = command;
    const entry = {
      op, method, category: category(command),
      requestBytes: jsonBytes({ type: "command", id, ...command }),
      responseBytes: 0,
      failed: false,
    };
    requests.push(entry);
    try {
      const result = await bridge.call(command);
      entry.responseBytes = jsonBytes({ type: "result", id, ok: true, result });
      return result;
    } catch (error) {
      entry.failed = true;
      // 模拟宿主抛出错误时 Lua 返回错误帧。传输丢回执的场景由独立 transport 测试覆盖。
      entry.responseBytes = jsonBytes({ type: "result", id, ok: false, error: error.message });
      throw error;
    }
  };
  const proxy = new Proxy(bridge, {
    get(target, key) {
      if (key === "call") return call;
      const value = Reflect.get(target, key);
      return typeof value === "function" ? value.bind(target) : value;
    },
  });
  return { proxy, requests };
}
