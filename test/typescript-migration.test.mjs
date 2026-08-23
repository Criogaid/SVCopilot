import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = fileURLToPath(new URL("../", import.meta.url));
const SERVER = path.join(ROOT, "server");
const BASELINE = readJson("test/fixtures/evidence/typescript-migration-0.11-baseline.json");
const MIGRATION = readJson("test/fixtures/evidence/typescript-migration-0.11.json");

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
  const onDisk = walk(
    path.join(ROOT, "test"),
    (file) => file.endsWith(".test.mjs")
  ).map(relativeToServer).sort();
  const declared = [...packageJson.scripts.test.matchAll(/\.\.\/[^ ]+\.test\.mjs/g)]
    .map((match) => match[0])
    .sort();

  assert.ok(onDisk.length >= BASELINE.tests.explicitPathCount);
  assert.deepEqual(declared, onDisk);
});

test("tracked sources do not reference the removed document directory", () => {
  const removedDirectory = ["do", "cs"].join("");
  const forbiddenPath = new RegExp(`(^|[^A-Za-z0-9_-])${removedDirectory}[\\\\/]`);
  const sourceFiles = [
    path.join(ROOT, "README.md"),
    path.join(ROOT, "THIRD_PARTY_NOTICES.md"),
    path.join(ROOT, ".gitattributes"),
    path.join(ROOT, "server", "package.json"),
    ...walk(path.join(ROOT, "server", "src"), () => true),
    ...walk(path.join(ROOT, "test"), () => true),
    ...walk(path.join(ROOT, "tools"), () => true)
      .filter((file) => !file.startsWith(path.join(ROOT, "tools", "out"))),
    ...walk(path.join(ROOT, "staging"), () => true),
  ];
  for (const file of sourceFiles) {
    assert.doesNotMatch(
      readFileSync(file, "utf8"),
      forbiddenPath,
      path.relative(ROOT, file).replace(/\\/g, "/"),
    );
  }
});

function collectPathReferences(files, segment) {
  const pattern = new RegExp(
    `server[\\\\/]${segment}|["']server["']\\s*,\\s*["']${segment}["']`,
    "g"
  );
  return files.flatMap((file) => {
    const relative = path.relative(ROOT, file).replace(/\\/g, "/");
    return [...readFileSync(file, "utf8").matchAll(pattern)].map((match, index) =>
      `${relative}\0${index}\0${match[0].replace(/\s+/g, " ")}`
    );
  }).sort();
}

function pathReferenceHash(references) {
  return `sha256:${createHash("sha256").update(JSON.stringify(references)).digest("hex")}`;
}

test("runtime consumers execute dist while policy checks keep reading src", () => {
  const consumerFiles = [
    ...walk(path.join(ROOT, "test"), (file) => file.endsWith(".mjs")),
    ...walk(path.join(ROOT, "tools"), (file) => file.endsWith(".mjs")),
  ].filter((file) => file !== fileURLToPath(import.meta.url));
  const expected = MIGRATION.validation.consumerCutover;
  const runtimeReferences = collectPathReferences(consumerFiles, "dist");
  const sourceReferences = collectPathReferences(consumerFiles, "src");

  assert.equal(runtimeReferences.length, expected.runtimeReferenceCount);
  assert.equal(pathReferenceHash(runtimeReferences), expected.runtimeReferenceHash);
  assert.equal(sourceReferences.length, expected.sourceReferenceCount);
  assert.equal(pathReferenceHash(sourceReferences), expected.sourceReferenceHash);

  const computedSourceImport = [
    "const runtimeRoot = path.join(ROOT, \"server\", \"src\");",
    "await import(pathToFileURL(path.join(runtimeRoot, \"index.js\")));",
  ].join("\n");
  const mutationFile = path.join(ROOT, "test", "computed-source-import.mjs");
  const mutationPattern = new RegExp(
    `server[\\\\/]src|["']server["']\\s*,\\s*["']src["']`,
    "g"
  );
  const mutationReferences = [...computedSourceImport.matchAll(mutationPattern)].map(
    (match, index) => `${path.relative(ROOT, mutationFile).replace(/\\/g, "/")}\0${index}\0${match[0]}`
  );
  assert.equal(mutationReferences.length, 1);
  assert.notEqual(
    pathReferenceHash([...sourceReferences, ...mutationReferences].sort()),
    expected.sourceReferenceHash
  );
});

test("concurrent lifecycle builds retry transient Windows dist swaps", () => {
  const buildSource = readFileSync(path.join(ROOT, "tools", "build-server.mjs"), "utf8");
  assert.match(buildSource, /renameWithRetry\(temporaryDist, distDir\)/);
  assert.match(buildSource, /\["EACCES", "EBUSY", "ENOTEMPTY", "EPERM"\]/);
  assert.match(buildSource, /Date\.now\(\) \+ 10_000/);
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
  const emittedSourceMaps = walk(path.join(SERVER, "dist"), (file) => file.endsWith(".js.map"));
  const entrySplitModules = [
    "mcp/dispatch.ts",
    "mcp/resources.ts",
    "mcp/service-container.ts",
    "mcp/tool-registry.ts",
  ];
  const sourcePaths = new Set(
    sourceModules.map((file) =>
      path.relative(path.join(SERVER, "src"), file).replace(/\\/g, "/")
    )
  );
  assert.ok(entrySplitModules.every((file) => sourcePaths.has(file)));
  assert.equal(MIGRATION.mixedBuild.baselineMigratedModuleCount, BASELINE.source.fileCount);
  assert.equal(MIGRATION.mixedBuild.entrySplitModuleCount, entrySplitModules.length);
  assert.equal(sourceModules.length, MIGRATION.mixedBuild.sourceModuleCount);
  assert.equal(emittedModules.length, MIGRATION.mixedBuild.emittedJavaScriptCount);
  assert.equal(emittedSourceMaps.length, MIGRATION.mixedBuild.sourceMapCount);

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

test("the relocated 0.10 T20 release record remains hash-pinned", () => {
  const currentHash = sha256("test/fixtures/evidence/T20-release-evidence.json");
  assert.equal(currentHash, BASELINE.provenance.t20ReleaseEvidenceSha256);
  assert.equal(
    BASELINE.provenance.t20PreRelocationSha256,
    "sha256:e75668696a1f976058091dae2cce7747240c169424df3faa2554006feac6db24",
  );
  assert.notEqual(currentHash, BASELINE.provenance.t20PreRelocationSha256);
  assert.equal(
    BASELINE.provenance.t20Policy,
    "relocated_fixture_with_frozen_release_semantics",
  );
  const release = readJson("test/fixtures/evidence/T20-release-evidence.json");
  assert.equal(release.interfaceVersion, "0.10.0");
  assert.equal(
    release.dependencyProvenance.packageLockSha256,
    BASELINE.provenance.packageLockSha256
  );
});
