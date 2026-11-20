#!/usr/bin/env node
// MCP 入口负责组合工具、资源、直连宿主与进程生命周期。
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { DirectHostSession } from "./host/direct/direct-session.js";
import { registerMcpDispatch } from "./mcp/dispatch.js";
import { registerMcpResources } from "./mcp/resources.js";
import { createDirectServiceContainer } from "./mcp/service-container.js";
import { enabledTools } from "./mcp/tool-registry.js";
import { editSelectedPitchTool, handleEditSelectedPitch } from "./visual-pitch/mcp.js";
export { TOOLS } from "./mcp/tool-registry.js";
export const INTERFACE_VERSION = "0.11.0";

export function createMusicServer(session: DirectHostSession, source: "host" | "offline" = "host", ownedGroupUuid?: string) {
  const moduleDir = path.dirname(fileURLToPath(import.meta.url));
  const hostProfileDir = path.resolve(moduleDir, "../host-profiles");
  const container = createDirectServiceContainer(session, { hostProfileDir });
  const server = new Server({ name: "sv-copilot", version: INTERFACE_VERSION }, { capabilities: { tools: {}, resources: {} } });
  server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools: enabledTools }));
  const resources = registerMcpResources(server, { interfaceVersion: INTERFACE_VERSION, moduleDir, hostProfileDir, container });
  registerMcpDispatch(server, container, resources.doctorReport, {
    name: editSelectedPitchTool.name,
    call: (args) => handleEditSelectedPitch(session, args, source, ownedGroupUuid),
  });
  server.onclose = () => { void session.close(); };
  return server;
}

export async function main() {
  const pid = process.env.SVCOPILOT_OWNED_HOST_PID;
  const session = new DirectHostSession({ expectedPid: pid === undefined ? undefined : Number(pid) });
  const server = createMusicServer(session, "host", process.env.SVCOPILOT_VISUAL_FIXTURE_GROUP);
  let shuttingDown = false;
  const shutdown = async () => {
    if (shuttingDown) return;
    shuttingDown = true;
    await session.close();
  };
  process.once("SIGINT", () => void shutdown());
  process.once("SIGTERM", () => void shutdown());
  process.stdin.once("end", () => void shutdown());
  await server.connect(new StdioServerTransport());
  console.error("[sv-copilot] MCP server running on stdio");
}

if (import.meta.filename === path.resolve(process.argv[1] ?? "")) {
  main().catch((error) => { console.error("[sv-copilot] fatal:", error); process.exit(1); });
}
