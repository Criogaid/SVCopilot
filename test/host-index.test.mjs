import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import {
  requireExternalHostIndex,
  toExternalHostIndex,
} from "../server/dist/host/protocol/host-index.js";

const testDir = path.dirname(fileURLToPath(import.meta.url));
const sourceDir = path.resolve(testDir, "..", "server", "src");

test("native host indices convert from 1-based to external 0-based values", () => {
  assert.equal(toExternalHostIndex(1, "Note.getIndexInParent"), 0);
  assert.equal(
    toExternalHostIndex(Number.MAX_SAFE_INTEGER, "Note.getIndexInParent"),
    Number.MAX_SAFE_INTEGER - 1
  );
  assert.equal(requireExternalHostIndex(0, "bulk indexInGroup"), 0);
  assert.equal(
    requireExternalHostIndex(Number.MAX_SAFE_INTEGER, "bulk indexInGroup"),
    Number.MAX_SAFE_INTEGER
  );
});

test("invalid native host indices fail with structured evidence", () => {
  for (const value of [0, -1, 1.5, Number.MAX_SAFE_INTEGER + 1, null, undefined]) {
    assert.throws(
      () => toExternalHostIndex(value, "Note.getIndexInParent"),
      (error) =>
        error.code === "HOST_CALL_FAILED" &&
        error.message ===
          `Note.getIndexInParent returned an invalid native 1-based index: ${String(value)}`
    );
  }
});

test("invalid bridge-projected indices fail before entering public models", () => {
  for (const value of [-1, 1.5, Number.MAX_SAFE_INTEGER + 1, null, undefined]) {
    assert.throws(
      () => requireExternalHostIndex(value, "bulk indexInGroup"),
      (error) =>
        error.code === "HOST_CALL_FAILED" &&
        error.message ===
          `bulk indexInGroup returned an invalid external 0-based index: ${String(value)}`
    );
  }
});

test("host index projection has one Node owner", () => {
  for (const file of [
    "domains/notes/note-fingerprint-reader.js",
    "domains/notes/note-structure.js",
    "domains/pitch/parameter-curve.js",
    "domains/notes/phrase-edit.js",
    "domains/pitch/pitch-control-patch.js",
    "context/selection.js",
    "context/snapshot.js",
    "domains/voice/voice-profile.js",
  ]) {
    const source = readFileSync(path.join(sourceDir, file), "utf8");
    assert.match(source, /from "[^"]*host\/protocol\/host-index\.js"/);
  }

  const sourceFiles = [];
  const walk = (dir) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name.endsWith(".js") || entry.name.endsWith(".ts")) sourceFiles.push(full);
    }
  };
  walk(sourceDir);
  assert.ok(sourceFiles.length > 0);
  for (const file of sourceFiles) {
    const source = readFileSync(file, "utf8");
    const relative = path.relative(sourceDir, file).replace(/\\/g, "/");
    assert.doesNotMatch(source, /function\s+toExternalIndex\s*\(/, relative);
    assert.doesNotMatch(
      source,
      /\b(?:luaIndex|hostIndex|addedHostIndex|native)\s*-\s*1\b/,
      relative
    );
  }
});
