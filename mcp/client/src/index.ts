#!/usr/bin/env node
// MCP 入口只负责组合工具、资源、宿主服务与进程生命周期。

import path from "node:path";
import { fileURLToPath } from "node:url";

import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";

import { resolvePipePaths } from "./host/protocol/transport-pipe.js";
import { registerMcpDispatch } from "./mcp/dispatch.js";
import { registerMcpResources } from "./mcp/resources.js";
import { createServiceContainer } from "./mcp/service-container.js";
import { enabledTools } from "./mcp/tool-registry.js";
export { TOOLS } from "./mcp/tool-registry.js";

// 单一接口版本来源：server info、capabilities、schema 资源和指南资源都引用它。
export const INTERFACE_VERSION = "0.11.0";
const moduleDir = path.dirname(fileURLToPath(import.meta.url));
const hostProfileDir = path.resolve(moduleDir, "../host-profiles");

const container = createServiceContainer(hostProfileDir);
const server = new Server(
  { name: "sv-copilot", version: INTERFACE_VERSION },
  { capabilities: { tools: {}, resources: {} } }
);

server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools: enabledTools }));
const resources = registerMcpResources(server, {
  interfaceVersion: INTERFACE_VERSION,
  moduleDir,
  hostProfileDir,
  container,
});
registerMcpDispatch(server, container, resources.doctorReport);

const { bridge } = container;

async function main() {
  await bridge.init();
  const paths = resolvePipePaths();
  console.error("[sv-copilot] IO PIPE relay listening");
  console.error(`[sv-copilot] to-sv: ${paths.toSv}`);
  console.error(`[sv-copilot] from-sv: ${paths.fromSv}`);
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("[sv-copilot] MCP server running on stdio");
}

let shuttingDown = false;
async function shutdown(reason: string): Promise<void> {
  if (shuttingDown) return;
  shuttingDown = true;
  console.error(`[sv-copilot] shutting down: ${reason}`);
  await bridge.close();
}

process.once("SIGINT", () => void shutdown("SIGINT"));
process.once("SIGTERM", () => void shutdown("SIGTERM"));
process.stdin.once("end", () => void shutdown("stdin closed"));

// 只有直接作为主模块启动时才运行 server；作为库导入时不应初始化网络资源。
if (import.meta.filename === path.resolve(process.argv[1] ?? "")) {
  main().catch((error) => {
    console.error("[sv-copilot] fatal:", error);
    process.exit(1);
  });
}
