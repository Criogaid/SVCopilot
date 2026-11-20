import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { StdioClientTransport } from "../node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js";
import { Client } from "../node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { InMemoryTransport } from "../node_modules/@modelcontextprotocol/sdk/dist/esm/inMemory.js";
import { createMusicServer } from "../dist/index.js";
import { DirectHostSession } from "../dist/host/direct/direct-session.js";
import { DirectHttpTransport } from "../dist/host/direct/transport-http.js";
import { encodeLuaLiteral } from "../dist/host/direct/lua-literal.js";
import { verifyOwnedProcess } from "./direct-host-evidence.mjs";
import { visualPhrase } from "./lib/visual-pitch-phrase.mjs";
import { acceptMusic } from "./lib/visual-pitch-music-acceptance.mjs";

const groupGuard = `
local project = SV:getProject()
assert(SV:getHostInfo().hostVersion == ARGS.version and project:getFileName() == "" and project:getNumTracks() == 1)
local track = project:getTrack(1)
local main = track:getGroupReference(1):getTarget()
assert(main:getUUID() == ARGS.mainUuid and main:getNumNotes() == 0)
local editor, Q = SV:getMainEditor(), SV.QUARTER
local selection = editor:getSelection()
`;
const seed = groupGuard + `
assert(track:getNumGroups() == 1 and project:getNumNoteGroupsInLibrary() == 0)
local group = SV:create("NoteGroup")
group:setName("Visual pitch fixture")
local ref = SV:create("NoteGroupReference", group)
ref:setTimeOffset(2 * Q)
ref:setPitchOffset(2)
for _, spec in ipairs(ARGS.phrase.notes) do
  local note = SV:create("Note")
  note:setOnset(math.floor(spec.beat * Q) - ref:getTimeOffset())
  note:setDuration(math.floor(spec.duration * Q))
  note:setPitch(spec.midi - ref:getPitchOffset())
  note:setDetune(spec.detuneCents)
  note:setLyrics("la")
  group:addNote(note)
end
local curve = SV:create("PitchControlCurve")
local existing = ARGS.phrase.existing
curve:setPosition(math.floor(existing.beat * Q) - ref:getTimeOffset())
curve:setPitch(existing.midi - ref:getPitchOffset())
local pts = {}
for i, point in ipairs(existing.points) do pts[i] = { math.floor(point[1] * Q), point[2] } end
curve:setPoints(pts)
curve:setScriptData("visual-pitch-fixture", "middle")
group:addPitchControl(curve)
project:addNoteGroup(group)
track:addGroupReference(ref)
SV:getArrangement():getSelection():selectGroup(ref)
return { uuid = group:getUUID(), notes = group:getNumNotes(), controls = group:getNumPitchControls() }
`;
const fixtureGuard = groupGuard + `
assert(track:getNumGroups() == 2 and project:getNumNoteGroupsInLibrary() == 1)
local ref = track:getGroupReference(2)
local group = ref:getTarget()
assert(group:getUUID() == ARGS.uuid and project:getNoteGroup(1):getUUID() == ARGS.uuid)
`;
const select = fixtureGuard + `
selection:clearNotes()
for _, index in ipairs(ARGS.phrase.selectedNativeIndices) do selection:selectNote(group:getNote(index)) end
local indices = {}
for _, note in ipairs(selection:getSelectedNotes()) do
  assert(note:getParent():getUUID() == ARGS.uuid)
  indices[#indices + 1] = note:getIndexInParent()
end
table.sort(indices)
return { indices = indices, editingFixture = editor:getCurrentGroup():getTarget():getUUID() == ARGS.uuid }
`;
const cleanup = fixtureGuard + `
local playbackStopped, stopped = pcall(function()
  local playback = SV:getPlayback()
  if playback:getStatus() ~= "stopped" then playback:stop() end
  return playback:getStatus() == "stopped"
end)
selection:clearAll()
SV:getArrangement():getSelection():clearAll()
track:removeGroupReference(2)
project:removeNoteGroup(1)
return { references = track:getNumGroups(), libraryGroups = project:getNumNoteGroupsInLibrary(),
  mainNotes = main:getNumNotes(), playbackStopped = playbackStopped and stopped }
`;

async function openOwnedPhrase() {
  const pid = Number(process.env.SVCOPILOT_OWNED_HOST_PID);
  const dllSha256 = process.env.SVCOPILOT_HOST_DLL_SHA256;
  if (!Number.isSafeInteger(pid) || pid <= 0 || !/^[a-f0-9]{64}$/.test(dllSha256 ?? "")) {
    throw new Error("请用 tools/direct-host-session.py 启动专用宿主。");
  }
  const session = new DirectHostSession({ expectedPid: pid });
  const transport = new DirectHttpTransport();
  const check = () => verifyOwnedProcess(pid, transport, true);
  const close = async () => { transport.close(); await session.close(); };
  let uuid;
  let clean;
  try {
    const baseline = await session.withExclusive((lease) => lease.read("hostIdentityV1", {}));
    const { hostName, hostVersion } = baseline.data;
    assert.equal(hostVersion, "2.3.0");
    assert.equal(baseline.project.fileName, "");
    assert.equal(baseline.project.mainGroups.length, 1);
    const { uuid: mainUuid, trackIndex } = baseline.project.mainGroups[0];
    assert.equal(trackIndex, 0);
    const evaluate = async (program, extra = {}) => {
      await check();
      const args = encodeLuaLiteral({ version: hostVersion, mainUuid, phrase: visualPhrase, ...extra });
      return transport.callTool("sv_eval", { source: "local ARGS = " + args + "\n" + program }, performance.now() + 10000, "write");
    };
    const seeded = await evaluate(seed);
    uuid = seeded.uuid;
    assert.ok(typeof uuid === "string" && uuid.length > 0);
    clean = async () => {
      const observed = await evaluate(cleanup, { uuid });
      assert.deepEqual(observed, { references: 1, libraryGroups: 0, mainNotes: 0, playbackStopped: true });
      return observed;
    };
    assert.deepEqual([seeded.notes, seeded.controls], [4, 1]);
    const selection = await evaluate(select, { uuid });
    assert.deepEqual(selection.indices, [1, 3, 4], JSON.stringify(selection));
    return { session, uuid, check, close, clean, identity: { hostName, hostVersion, dllSha256 } };
  } catch (error) {
    try {
      await clean?.();
    } catch (cleanupError) {
      throw new AggregateError([error, cleanupError], "初始化验收夹具后清理失败");
    } finally {
      await close();
    }
    throw error;
  }
}

const steps = [
  { file: "01-tail", words: "把最后一个音的尾部轻轻往下收。", args: { gesture: "tail_fall" } },
  { file: "02-later-shallower", words: "再晚一点开始，幅度减半。", args: { gesture: "tail_fall", spanScale: 0.5, depthScale: 0.5 } },
  { file: "03-scoop", words: "给第一个音加一个短的上滑起音。", args: { gesture: "onset_scoop" } },
];

async function run(source, outDir, acceptance) {
  let f;
  const client = new Client({ name: "visual-pitch-demo", version: "1" });
  let offlineServer;
  const receipt = acceptance ? { source, startedAt: new Date().toISOString(), verified: [] } : null;
  const errors = [];
  let edits;
  if (receipt) await mkdir(outDir, { recursive: true });
  try {
    f = source === "host" ? await openOwnedPhrase() : await (await import("../test/helpers/visual-pitch-host.mjs")).openVisualPitchHost();
    if (receipt) Object.assign(receipt, f.identity);
    if (source === "host") {
      await client.connect(new StdioClientTransport({
        command: process.execPath,
        args: [fileURLToPath(new URL("../dist/index.js", import.meta.url))],
        env: { SVCOPILOT_OWNED_HOST_PID: process.env.SVCOPILOT_OWNED_HOST_PID, SVCOPILOT_VISUAL_FIXTURE_GROUP: f.uuid },
      }));
    } else {
      offlineServer = createMusicServer(f.session, source);
      const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
      await offlineServer.connect(serverTransport);
      await client.connect(clientTransport);
    }
    const published = (await client.listTools()).tools.map((tool) => tool.name);
    for (const name of ["edit_selected_pitch", "sv_read", "sv_edit"]) assert.ok(published.includes(name), name);
    if (receipt) {
      await acceptMusic(client, f, receipt);
    } else {
      await mkdir(outDir, { recursive: true });
      edits = [];
      for (const step of steps) {
        if (f.check) await f.check();
        const reply = await client.callTool({ name: "edit_selected_pitch", arguments: step.args });
        if (reply.isError) throw new Error(reply.content[0].text);
        const data = reply.structuredContent;
        assert.equal(data.chart.source, source);
        assert.deepEqual(data.chart.notes.map((n) => n.indexInGroup), [0, 2, 3]);
        const png = Buffer.from(reply.content.find((part) => part.type === "image").data, "base64");
        assert.equal(png.readUInt32BE(0), 0x89504e47);
        const image = step.file + ".png";
        await writeFile(path.join(outDir, image), png);
        edits.push({ instruction: step.words, image, ...data });
        console.log(reply.content[0].text + "\n" + path.join(outDir, image));
      }
      const [first, revised, head] = edits;
      assert.equal(first.target.indexInGroup, 3);
      assert.equal(first.current.fromBeat, 6.5);
      assert.ok(Math.abs(first.current.endCents + 40) < 0.01);
      assert.equal(first.preservedControls, 1);
      assert.equal(revised.operation, "update");
      assert.equal(revised.controlId, first.controlId);
      assert.equal(revised.preservedControls, first.preservedControls);
      assert.deepEqual(revised.chart.before, first.chart.after);
      assert.deepEqual(revised.chart.unchanged, first.chart.unchanged);
      assert.deepEqual(revised.chart.notes, first.chart.notes);
      assert.equal(revised.current.fromBeat, 6.75);
      assert.equal(revised.current.toBeat, first.current.toBeat);
      assert.ok(Math.abs(revised.current.endCents - first.current.endCents / 2) < 0.01);
      assert.equal(head.operation, "add");
      assert.notEqual(head.controlId, first.controlId);
      assert.equal(head.target.indexInGroup, 0);
      assert.deepEqual(head.chart.notes, first.chart.notes);
      assert.equal(head.current.fromBeat, 2);
      assert.equal(head.current.toBeat, 2.2);
      assert.ok(Math.abs(head.current.startCents + 50) < 0.01);
      assert.ok(Math.abs(head.current.endCents) < 0.01);
      assert.deepEqual(head.chart.unchanged, [...first.chart.unchanged, revised.chart.after]);
    }
  } catch (error) {
    errors.push(error);
  } finally {
    // 先关闭 stdio 客户端，避免超时后还有请求与清理交叠。
    for (const close of [() => client.close(), () => offlineServer?.close()]) {
      try { await close(); } catch (error) { errors.push(error); }
    }
    try {
      if (f?.clean) {
        const observed = await f.clean();
        if (receipt) receipt.cleanup = observed;
      }
    } catch (error) {
      errors.push(error);
      if (receipt) receipt.cleanupError = String(error);
    } finally {
      try { await f?.close(); } catch (error) { errors.push(error); }
    }
  }
  if (receipt) {
    receipt.ok = errors.length === 0;
    if (errors.length) receipt.errors = errors.map(String);
    const file = path.join(outDir, "acceptance.json");
    await writeFile(file, JSON.stringify(receipt, null, 2) + "\n");
    console.log(JSON.stringify({ ok: receipt.ok, verified: receipt.verified.length, receipt: file }));
  }
  if (errors.length === 1) throw errors[0];
  if (errors.length > 1) throw new AggregateError(errors, "验收或清理失败");
  if (!receipt) {
    await writeFile(path.join(outDir, "readback.json"), JSON.stringify({ source, capturedAt: new Date().toISOString(), ...f.identity, edits }, null, 2) + "\n");
  }
}

const [mode, directory, ...unexpected] = process.argv.slice(2);
if (!["--offline", "--owned", "--owned-acceptance"].includes(mode) || unexpected.length) {
  throw new Error("用法：node client/tools/visual-pitch-demo.mjs --offline|--owned|--owned-acceptance [输出目录]");
}
const source = mode === "--offline" ? "offline" : "host";
const acceptance = mode === "--owned-acceptance";
await run(source, path.resolve(directory ?? (acceptance ? "tools/out/music-acceptance" : `tools/out/visual-pitch/${source}`)), acceptance);
