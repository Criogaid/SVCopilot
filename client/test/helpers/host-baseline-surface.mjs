import { Client } from "../../node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { InMemoryTransport } from "../../node_modules/@modelcontextprotocol/sdk/dist/esm/inMemory.js";
import { Server } from "../../node_modules/@modelcontextprotocol/sdk/dist/esm/server/index.js";
import { ListToolsRequestSchema } from "../../node_modules/@modelcontextprotocol/sdk/dist/esm/types.js";
import { INTERFACE_VERSION } from "../../dist/index.js";
import { registerMcpDispatch } from "../../dist/mcp/dispatch.js";
import { registerMcpResources } from "../../dist/mcp/resources.js";
import { createDirectServiceContainer } from "../../dist/mcp/service-container.js";
import { compactFacade, enabledTools } from "../../dist/mcp/tool-registry.js";
import { fileURLToPath } from "node:url";
import { createPitchHostModel } from "./pitch-host.mjs";

const moduleDir = fileURLToPath(new URL("../../dist/", import.meta.url));
const hostProfileDir = fileURLToPath(new URL("../../host-profiles/", import.meta.url));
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

// 参考模型直接实现领域服务的 lease 契约。记录进入 lease 的次数，以验证缓存读取不访问宿主。
export async function openSurface({ host }) {
  const requests = [];
  let epoch = 1;
  const getStatus = () => ({
    state: "attached", epoch,
    identity: { hostName: "Synthesizer V Studio 2 Pro", hostVersion: "2.2.1" },
  });
  const lease = {
    roots: () => host.roots(),
    call: (request) => host.call(request),
    index: (request) => host.index(request),
    free: (handle) => host.free(handle),
    supportsOp: (operation) => host.supportsOp?.(operation) === true,
    bulk: (request) => host.bulk(request),
    status: getStatus,
    epoch: () => epoch,
  };
  const session = {
    getStatus,
    async withExclusive(work) {
      requests.push(epoch);
      return work(lease);
    },
  };
  const surface = await openDirectSurface(session);
  return Object.assign(surface, { requests, advanceEpoch: () => { epoch++; } });
}

// 与生产入口相同的 MCP dispatcher、资源和服务容器，宿主由调用方显式提供。
export async function openDirectSurface(session) {
  const container = createDirectServiceContainer(session, { hostProfileDir });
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
    client, container,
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
