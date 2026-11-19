import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { encodeLuaLiteral } from "../server/dist/host/direct/lua-literal.js";
import { buildReadProgram } from "../server/dist/host/direct/programs.js";

const testDir = path.dirname(fileURLToPath(import.meta.url));
const luaBin = process.env.LUA_BIN
  ? path.resolve(process.env.LUA_BIN)
  : path.resolve(testDir, "../../scripts/SynthVCopilotResearch/unsafe-experiment/lua.exe");
const harness = path.join(testDir, "direct-lua-harness.lua");

function runProgramInHarness(source, fixture) {
  // Windows Lua 在文本模式下读取 stdin，长度前缀必须对应 LF 源码。
  source = source.replaceAll("\r\n", "\n");
  const result = spawnSync(luaBin, [harness], {
    input: Buffer.from(Buffer.byteLength(source) + "\n" + source + fixture),
    encoding: "utf8",
    windowsHide: true,
    timeout: 5000,
  });
  assert.ifError(result.error);
  assert.equal(result.status, 0, result.stderr);
  assert.equal(Number(result.stdout), 2);
}

test("hostIdentityV1 captures zero-based vocal main groups and only uses read APIs", () => {
  runProgramInHarness(buildReadProgram("hostIdentityV1", {}), String.raw`
return {
  newSV = function()
    local function track(reference)
      return {
        getNumGroups = function() return reference and 2 or 0 end,
        getGroupReference = function(_, i) assert(i == 1); return reference end,
      }
    end
    local function vocal(uuid)
      return {
        isInstrumental = function() return false end,
        getTarget = function() return { getUUID = function() return uuid end } end,
      }
    end
    local tracks = {
      track(vocal("main-a")),
      track({ isInstrumental = function() return true end }),
      track(vocal("")),
      track(),
      track(vocal("main-b")),
    }
    local project = {
      getFileName = function() return "" end,
      getNumTracks = function() return #tracks end,
      getTrack = function(_, i) return tracks[i] end,
    }
    return {
      getHostInfo = function() return { hostName = "mock", hostVersion = "2.3.0" } end,
      getProject = function() return project end,
    }
  end,
  check = function(result)
    assert(result.version == 1 and result.program == "hostIdentityV1" and result.kind == "read")
    assert(result.data.hostName == "mock" and result.data.hostVersion == "2.3.0")
    assert(result.project.fileName == "")
    local groups = result.project.mainGroups
    assert(groups["$sv"] == "array" and groups.length == 2 and #groups.entries == 2)
    assert(groups.entries[1][1] == 0 and groups.entries[1][2].trackIndex == 0)
    assert(groups.entries[1][2].uuid == "main-a")
    assert(groups.entries[2][1] == 1 and groups.entries[2][2].trackIndex == 4)
    assert(groups.entries[2][2].uuid == "main-b")
  end,
}
`);
});

test("Lua literals preserve UTF-8 bytes, punctuation, numeric values and empty shapes", () => {
  const literal = encodeLuaLiteral({
    "键": "中🎵\0\n\t\x1f'\"\\[=[ ]=]; _G.injected=true --42",
    sequence: [true, false, null, [], {}, { $sv: "nil" }, 0.125, 9007199254740991, 90071992547409920, -0],
  });
  runProgramInHarness("return " + literal, String.raw`
return {
  newSV = function() return {} end,
  check = function(result)
    local expected = "中🎵" .. string.char(0, 10, 9, 31) .. "'\"\\[=[ ]=]; _G.injected=true --42"
    assert(result["键"] == expected and _G.injected == nil)
    local seq = result.sequence
    assert(#seq == 10 and seq[1] == true and seq[2] == false)
    assert(seq[3]["$sv"] == "nil" and seq[4]["$sv"] == "array" and seq[4].length == 0)
    assert(seq[5]["$sv"] == "map" and next(seq[5].entries) == nil)
    assert(seq[6]["$sv"] == "map" and seq[6].entries[1][1] == "$sv" and seq[6].entries[1][2] == "nil")
    assert(seq[7] == 0.125 and math.type(seq[8]) == "integer" and seq[8] == 9007199254740991)
    assert(math.type(seq[9]) == "float" and seq[9] == 90071992547409920.0)
    assert(1 / seq[10] == -math.huge)
  end,
}
`);
});

test("the literal encoder rejects invalid data without invoking property getters", () => {
  const cycle = {};
  cycle.inner = cycle;
  let getterCalled = false;
  const accessor = { get text() { getterCalled = true; return "called"; } };
  const deep = Array.from({ length: 33 }).reduce((value) => [value], 1);
  for (const input of [cycle, accessor, deep, [1, , 3], ["\uD800"], { ["\uDC00"]: 1 },
    undefined, NaN, Infinity, new Date(), Object.create({ key: true }), new (class extends Array {})(),
    { [Symbol("key")]: 1 }]) {
    assert.throws(() => encodeLuaLiteral(input), TypeError);
  }
  assert.equal(getterCalled, false);
  assert.doesNotThrow(() => encodeLuaLiteral(Object.assign(Object.create(null), { ok: true })));
});

test("registry rejects unregistered programs and extra inputs", () => {
  for (const [id, input] of [["constructor", {}], ["hostIdentityV1", { text: "return os.execute('x')" }],
    ["hostIdentityV1", []]]) {
    assert.throws(() => buildReadProgram(id, input), { code: "INVALID_ARGUMENTS" });
  }
});

test("common wire sequence preserves actual sparse indices, absent nil and special numbers", () => {
  const common = readFileSync(new URL("../server/dist/host/direct/lua/common-v1.lua", import.meta.url), "utf8");
  runProgramInHarness(common + '\nreturn encodeSequence({ [1] = false, [3] = 0/0, [4] = math.huge, [5] = -math.huge, [6] = {["$sv"]="nil"} }, 7)',
    String.raw`
return {
  newSV = function() return {} end,
  check = function(seq)
    assert(seq["$sv"] == "sparse-array" and seq.length == 7 and #seq.entries == 5)
    assert(seq.entries[1][1] == 0 and seq.entries[1][2] == false)
    assert(seq.entries[2][1] == 2 and seq.entries[2][2].value == "nan")
    assert(seq.entries[3][1] == 3 and seq.entries[3][2].value == "+inf")
    assert(seq.entries[4][1] == 4 and seq.entries[4][2].value == "-inf")
    assert(seq.entries[5][1] == 5 and seq.entries[5][2]["$sv"] == "nil")
  end,
}
`);
});

test("emitted registry loads assets with a working directory outside the repository", () => {
  const programUrl = new URL("../server/dist/host/direct/programs.js", import.meta.url);
  const command = 'import { buildReadProgram } from ' + JSON.stringify(programUrl.href)
    + '; process.stdout.write(buildReadProgram("hostIdentityV1", {}));';
  const result = spawnSync(process.execPath, ["--input-type=module", "-e", command], {
    cwd: tmpdir(),
    encoding: "utf8",
    windowsHide: true,
  });
  assert.ifError(result.error);
  assert.equal(result.status, 0, result.stderr);
  assert.equal(result.stdout, buildReadProgram("hostIdentityV1", {}));
});
