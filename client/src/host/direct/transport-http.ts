import { request, type ClientRequest } from "node:http";
import { isRecord } from "../../contracts/value-shape.js";
import {
  classifyDirectFailure,
  type DirectFailure,
  type DirectIntent,
  type DirectMethod,
  type DirectTool,
} from "../protocol/host-outcome.js";

export const DIRECT_ENDPOINT = "http://127.0.0.1:28765/mcp";
export const DIRECT_MAX_FRAME_BYTES = 16 * 1024 * 1024;
const LUA_EXECUTED_META_KEY = "sv-mcp/luaExecuted";

export type DirectResponseMetrics = Readonly<{ method: string; tool?: string; requestBytes: number; responseBytes: number }>;

export class DirectHttpTransport {
  private readonly endpoint: URL;
  private readonly active = new Set<ClientRequest>();
  private nextId = 1;
  private closed = false;
  private readonly onResponse?: (metrics: DirectResponseMetrics) => void;

  constructor({ testEndpoint, onResponse }: { testEndpoint?: string; onResponse?: (metrics: DirectResponseMetrics) => void } = {}) {
    this.onResponse = onResponse;
    this.endpoint = new URL(testEndpoint ?? DIRECT_ENDPOINT);
    if (this.endpoint.protocol !== "http:" || this.endpoint.hostname !== "127.0.0.1"
      || this.endpoint.username || this.endpoint.password
      || this.endpoint.pathname !== "/mcp" || this.endpoint.search || this.endpoint.hash) {
      throw new TypeError("直连宿主只支持本机 IPv4 HTTP /mcp 端点");
    }
  }

  async post(
    method: DirectMethod,
    params: Readonly<Record<string, unknown>>,
    deadline: number,
    intent: DirectIntent = "read",
  ): Promise<unknown> {
    const fail = (failure: DirectFailure) => classifyDirectFailure(failure, intent);
    if (this.closed) throw fail({ kind: "before-connect", detail: "直连宿主传输已关闭" });
    if (!Number.isFinite(deadline)) {
      throw fail({ kind: "local", code: "INVALID_ARGUMENTS", detail: "无效的直连请求截止时间" });
    }
    const id = this.nextId++;
    let body: string;
    try {
      body = JSON.stringify({ jsonrpc: "2.0", id, method, params });
    } catch {
      throw fail({ kind: "local", code: "INVALID_ARGUMENTS", detail: "直连请求参数不能编码为 JSON" });
    }
    const bodyBytes = Buffer.byteLength(body);
    const headers = {
      Host: this.endpoint.host,
      "Content-Type": "application/json",
      "Content-Length": String(bodyBytes),
      Connection: "close",
    };
    const headerBytes = Buffer.byteLength(
      "POST /mcp HTTP/1.1\r\n" + Object.entries(headers).map(([key, value]) => key + ": " + value + "\r\n").join("") + "\r\n",
    );
    if (bodyBytes + headerBytes > DIRECT_MAX_FRAME_BYTES) {
      throw fail({ kind: "local", code: "FRAME_TOO_LARGE", detail: "直连请求超过 16 MiB（含 HTTP 头）" });
    }
    const remainingMs = deadline - performance.now();
    if (remainingMs <= 0) throw fail({ kind: "before-connect", detail: "直连请求在连接前到期" });

    let responseBytes = 0;
    const reply = await new Promise<unknown>((resolve, reject) => {
      let connected = false;
      let settled = false;
      const finish = (failure: DirectFailure | null, value?: unknown) => {
        if (settled) return;
        settled = true;
        clearTimeout(timer);
        this.active.delete(req);
        if (failure) {
          req.destroy();
          reject(fail(failure));
        } else {
          resolve(value);
        }
      };

      const req = request(this.endpoint, { method: "POST", agent: false, headers }, (response) => {
        connected = true;
        const chunks: Buffer[] = [];
        let size = 0;
        const detached = () => finish({ kind: "detached", detail: "直连宿主在完整回包前断开" });
        response.on("error", detached);
        response.on("close", () => {
          if (!response.complete) detached();
        });
        if (response.statusCode !== 200) {
          // 上游在分派前发出的 413 固定为空正文。
          finish(response.statusCode === 413 && response.headers["content-length"] !== "0"
            ? { kind: "response", detail: "无效的直连宿主 413 回包" }
            : { kind: "http", status: response.statusCode ?? 0 });
          return;
        }
        if (response.headers["content-type"] !== "application/json") {
          finish({ kind: "response", detail: "直连宿主回包不是 JSON" });
          return;
        }
        if (Number(response.headers["content-length"]) > DIRECT_MAX_FRAME_BYTES) {
          finish({ kind: "response", detail: "直连宿主回包超过大小限制" });
          return;
        }
        response.on("data", (chunk: Buffer) => {
          size += chunk.length;
          if (size > DIRECT_MAX_FRAME_BYTES) {
            finish({ kind: "response", detail: "直连宿主回包超过大小限制" });
          } else {
            chunks.push(chunk);
          }
        });
        response.on("end", () => {
          if (!response.complete) {
            detached();
            return;
          }
          if (performance.now() >= deadline) {
            finish({ kind: "timeout", detail: "直连宿主请求超时" });
            return;
          }
          try {
            const text = new TextDecoder("utf-8", { fatal: true }).decode(Buffer.concat(chunks, size));
            const value: unknown = JSON.parse(text);
            responseBytes = size;
            finish(null, value);
          } catch {
            finish({ kind: "response", detail: "直连宿主回包不是有效的 UTF-8 JSON" });
          }
        });
      });
      this.active.add(req);
      req.once("socket", (socket) => {
        if (socket.connecting) socket.once("connect", () => { connected = true; });
        else connected = true;
      });
      req.on("error", (error) => {
        const kind = !connected ? "before-connect"
          : "code" in error && typeof error.code === "string" && error.code.startsWith("HPE_") ? "response"
          : "detached";
        finish({ kind, detail: error.message });
      });
      const timer = setTimeout(() => {
        finish({ kind: connected ? "timeout" : "before-connect", detail: "直连宿主请求超时" });
      }, remainingMs);
      req.end(body);
    });

    this.onResponse?.({ method, ...(typeof params.name === "string" ? { tool: params.name } : {}),
      requestBytes: bodyBytes, responseBytes });
    if (!isRecord(reply) || reply.jsonrpc !== "2.0" || reply.id !== id
      || Object.hasOwn(reply, "result") === Object.hasOwn(reply, "error")) {
      throw fail({ kind: "response", detail: "无效的直连宿主 JSON-RPC 信封" });
    }
    if (Object.hasOwn(reply, "error")) {
      if (!isRecord(reply.error) || typeof reply.error.code !== "number"
        || !Number.isInteger(reply.error.code) || typeof reply.error.message !== "string") {
        throw fail({ kind: "response", detail: "无效的直连宿主 JSON-RPC 错误" });
      }
      throw fail({ kind: "rpc", method, code: reply.error.code, detail: reply.error.message });
    }
    return reply.result;
  }

  async callTool(
    tool: DirectTool,
    args: Readonly<Record<string, unknown>>,
    deadline: number,
    intent: DirectIntent,
  ): Promise<unknown> {
    const result = await this.post("tools/call", { name: tool, arguments: args }, deadline, intent);
    const fail = (failure: DirectFailure) => classifyDirectFailure(failure, intent);
    if (!isRecord(result) || !Array.isArray(result.content) || result.content.length !== 1
      || typeof result.isError !== "boolean" || !isRecord(result._meta)) {
      throw fail({ kind: "response", detail: "无效的直连宿主工具结果" });
    }

    const [item]: unknown[] = result.content;
    const luaExecuted = result._meta[LUA_EXECUTED_META_KEY];
    if (!isRecord(item) || item.type !== "text" || typeof item.text !== "string"
      || typeof luaExecuted !== "boolean" || (!result.isError && luaExecuted !== (tool === "sv_eval"))) {
      throw fail({ kind: "response", detail: "无效的直连宿主工具内容或执行标记" });
    }
    if (result.isError) throw fail({ kind: "tool", tool, luaExecuted, detail: item.text });

    try {
      const value: unknown = JSON.parse(item.text);
      return value;
    } catch {
      throw fail({ kind: "response", detail: "直连宿主工具内容不是有效的 JSON" });
    }
  }

  close(): void {
    this.closed = true;
    for (const req of this.active) req.destroy(new Error("直连宿主传输已关闭"));
  }
}
