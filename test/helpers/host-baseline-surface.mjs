import { Client } from "../../server/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { InMemoryTransport } from "../../server/node_modules/@modelcontextprotocol/sdk/dist/esm/inMemory.js";
import { Server } from "../../server/node_modules/@modelcontextprotocol/sdk/dist/esm/server/index.js";
import { ListToolsRequestSchema } from "../../server/node_modules/@modelcontextprotocol/sdk/dist/esm/types.js";
import { INTERFACE_VERSION } from "../../server/dist/index.js";
import { registerMcpDispatch } from "../../server/dist/mcp/dispatch.js";
import { registerMcpResources } from "../../server/dist/mcp/resources.js";
import { createServiceContainer } from "../../server/dist/mcp/service-container.js";
import { compactFacade, enabledTools } from "../../server/dist/mcp/tool-registry.js";
import { fileURLToPath } from "node:url";
import { traceHostBridge } from "./host-request-trace.mjs";
import { createPitchHostModel } from "./pitch-host.mjs";

const moduleDir = fileURLToPath(new URL("../../server/dist/", import.meta.url));
const hostProfileDir = fileURLToPath(new URL("../../server/host-profiles/", import.meta.url));
export const QUARTER = 705600000;

export function createSurfacePitchHost() {
  const model = createPitchHostModel({
    notes: Array.from({ length: 3 }, (_, index) => ({
      onset: index * QUARTER + QUARTER / 20, duration: QUARTER,
      pitch: 60 + 2 * index, lyrics: ["a", "i", "u"][index],
    })),
    automationPoints: [[0, 0], [QUARTER, 12], [QUARTER * 2, 0]],
    secondReference: { timeOffsetBlick: 4 * QUARTER },
  });
  const { handles, host, notes } = model;
  const call = host.call;
  const selection = { __handle__: 1800, __type__: "TrackInnerSelectionState" };
  const selected = new Set([notes[0].handle]);
  host.call = async (request) => {
    const { handle, method, args } = request;
    if (handle?.__handle__ === handles.mainEditor.__handle__) {
      if (method === "getCurrentTrack") return handles.track;
      if (method === "getCurrentGroup") return handles.reference;
      if (method === "getSelection") return selection;
    }
    if (handle?.__handle__ === selection.__handle__) {
      if (method === "getSelectedNotes") return [...selected];
      if (method === "clearNotes") selected.clear();
      else if (method === "selectNote") selected.add(notes.find(({ handle }) => handle.__handle__ === args[0].__handle__).handle);
      else throw new Error(`Unexpected selection method ${method}`);
      return false;
    }
    if (method === "getAttributes" && notes.some((note) => note.handle.__handle__ === handle?.__handle__)) return {};
    return call(request);
  };
  return model;
}

// 现有领域模型说 lease 契约。这层让真实 HostSession 对模型运行旧命令协议。
function toWire(value, typed = false) {
  if (value === null || value === undefined) return typed ? { $sv: "nil" } : value ?? undefined;
  if (Array.isArray(value)) {
    if (!typed) return value.map((item) => toWire(item));
    return { $sv: "array", length: value.length, entries: value.map((item, i) => [i, toWire(item, true)]) };
  }
  if (typeof value !== "object") return value;
  if (Object.hasOwn(value, "__handle__")) {
    const { __handle__: id, __type__: type } = value;
    return typed ? { $sv: "handle", id, type } : { __handle__: id, __type__: type };
  }
  const entries = Object.entries(value).map(([key, nested]) => [key, toWire(nested, typed)]);
  return typed ? { $sv: "map", entries } : Object.fromEntries(entries);
}

function modelBridge(host) {
  return {
    getStatus: () => ({ state: "attached", epoch: 1, proto: 2 }),
    supportsOp: (op) => host.supportsOp?.(op) === true,
    async call(command) {
      const { op, handle, method, field, args, resultFormat } = command;
      const target = handle === undefined ? undefined : { __handle__: handle };
      if (op === "root") return toWire(await host.roots());
      if (op === "ping") return "pong";
      if (op === "free") {
        await host.free(target);
        return true;
      }
      if (op === "index") return toWire(await host.index({ handle: target, field }));
      if (op === "call") {
        if (method === "getHostInfo") return {
          hostName: "Synthesizer V Studio 2 Pro", hostVersion: "2.2.1", hostVersionNumber: 131585,
        };
        return toWire(await host.call({ handle: target, method, args }), resultFormat === "typed-v2");
      }
      if (host.supportsOp?.(op)) return toWire(await host.bulk(command));
      throw new Error(`Unexpected bridge opcode ${op}`);
    },
  };
}

export async function openSurface(model) {
  const container = createServiceContainer(hostProfileDir);
  const trace = traceHostBridge(modelBridge(model.host));
  // PipeRelay 从未 init。真实容器仍使用同一个 HostSession、store、ledger 和 validators。
  Object.assign(container.bridge, trace.proxy);
  container.bridge.emit("attach", { epoch: 1 });
  const server = new Server({ name: "baseline", version: INTERFACE_VERSION }, {
    capabilities: { tools: {}, resources: {} },
  });
  server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools: enabledTools }));
  const resources = registerMcpResources(server, { container, interfaceVersion: INTERFACE_VERSION, moduleDir, hostProfileDir });
  registerMcpDispatch(server, container, resources.doctorReport);
  const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
  const client = new Client({ name: "baseline", version: "1" });
  await server.connect(serverTransport);
  await client.connect(clientTransport);
  return {
    client, container, requests: trace.requests,
    callTool(operation, args) {
      if (operation === "sv_describe") return client.callTool({ name: operation, arguments: args });
      const { facade: name } = compactFacade.catalog(INTERFACE_VERSION).facades.find((entry) =>
        entry.operations.some((member) => member.operation === operation)
      );
      return client.callTool({ name, arguments: { operation, arguments: args } });
    },
    async close() {
      await client.close();
      await server.close();
    },
  };
}
