import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const SERVER = path.join(ROOT, "server");
const BASELINE = readJson("docs/operations/evidence/typescript-migration-0.11-baseline.json");

function readJson(relativePath) {
  return JSON.parse(readFileSync(path.join(ROOT, relativePath), "utf8"));
}

function sha256(relativePath) {
  return `sha256:${createHash("sha256")
    .update(readFileSync(path.join(ROOT, relativePath)))
    .digest("hex")}`;
}

function walk(directory, predicate) {
  const output = [];
  for (const entry of readdirSync(directory, { withFileTypes: true })) {
    const full = path.join(directory, entry.name);
    if (entry.isDirectory()) output.push(...walk(full, predicate));
    else if (predicate(full)) output.push(full);
  }
  return output;
}

function relativeToServer(file) {
  let relative = path.relative(SERVER, file).replace(/\\/g, "/");
  if (!relative.startsWith(".")) relative = `./${relative}`;
  return relative;
}

test("the package test manifest exactly covers every test file", () => {
  const packageJson = readJson("server/package.json");
  const onDisk = [
    ...walk(path.join(ROOT, "test"), (file) => file.endsWith(".test.mjs")),
    ...walk(
      path.join(ROOT, "docs", "pitch-techniques", "reference"),
      (file) => file.endsWith(".test.mjs")
    ),
  ].map(relativeToServer).sort();
  const declared = [...packageJson.scripts.test.matchAll(/\.\.\/[^ ]+\.test\.mjs/g)]
    .map((match) => match[0])
    .sort();

  assert.ok(onDisk.length >= BASELINE.tests.explicitPathCount);
  assert.deepEqual(declared, onDisk);
});

test("the mixed build emits every server module and preserves the MCP contract", async () => {
  const packageJson = readJson("server/package.json");
  const packageLock = readJson("server/package-lock.json");
  assert.equal(packageJson.version, "0.11.0");
  assert.equal(packageLock.version, "0.11.0");
  assert.equal(packageLock.packages[""].version, "0.11.0");
  assert.equal(packageJson.engines.node, ">=22.0.0");
  assert.deepEqual(packageJson.files, ["dist", "host-profiles"]);

  const sourceModules = walk(
    path.join(SERVER, "src"),
    (file) => file.endsWith(".js") || file.endsWith(".ts")
  );
  const emittedModules = walk(path.join(SERVER, "dist"), (file) => file.endsWith(".js"));
  assert.equal(sourceModules.length, BASELINE.source.fileCount);
  assert.equal(emittedModules.length, BASELINE.source.fileCount);

  const index = await import(pathToFileURL(path.join(SERVER, "dist", "index.js")));
  const { createCompactFacade } = await import(
    pathToFileURL(path.join(SERVER, "dist", "mcp", "compact-facade.js"))
  );
  assert.equal(index.INTERFACE_VERSION, "0.11.0");
  const facade = createCompactFacade(index.TOOLS);
  assert.equal(facade.tools.length, BASELINE.surface.facadeCount);
  assert.equal(facade.operationCount, BASELINE.surface.operationCount);

  const oldVersionCatalog = facade.catalog("0.10.0");
  const currentCatalog = facade.catalog(index.INTERFACE_VERSION);
  assert.equal(oldVersionCatalog.catalogHash, BASELINE.surface.catalogHash);
  assert.equal(currentCatalog.catalogHash, BASELINE.surface.expectedCatalogHashAt011);
  const hashes = Object.fromEntries(
    currentCatalog.facades
      .flatMap((entry) => entry.operations.map((operation) => [operation.operation, operation.schemaHash]))
      .sort(([left], [right]) => left.localeCompare(right))
  );
  assert.deepEqual(hashes, BASELINE.surface.operationSchemaHashes);
});

test("the corrected 0.10 T20 release record remains byte-for-byte frozen", () => {
  assert.equal(
    sha256("docs/pitch-techniques/evidence/T20-release-evidence.json"),
    BASELINE.provenance.t20ReleaseEvidenceSha256
  );
  const release = readJson("docs/pitch-techniques/evidence/T20-release-evidence.json");
  assert.equal(release.interfaceVersion, "0.10.0");
  assert.equal(
    release.dependencyProvenance.packageLockSha256,
    BASELINE.provenance.packageLockSha256
  );
});
