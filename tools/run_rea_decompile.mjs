#!/usr/bin/env node
// run_rea_decompile.mjs — 用 REA CLI（Ghidra provider）批量反编译 SV2 目标函数并落盘。
//
// 为什么不经 MCP：REA MCP 桥每次工具调用 60s 超时，46.9MB PE 的 Ghidra 全分析约 30 分钟，
// 每次重试都重启导入被杀。CLI 无此限制；REA_GHIDRA_STARTUP_TIMEOUT_MS 控制 import+analysis 全程预算。
//
// 用法: node tools/run_rea_decompile.mjs
// 产物: captures/ghidra-decompile/<name>_<va>.json（每函数一个 REA Evidence JSON）+ run-summary.json
// 前置: GHIDRA_INSTALL_DIR / JAVA_HOME(JDK21+)（脚本内已设默认值，可用环境变量覆盖）

import { spawnSync } from "node:child_process";
import { mkdirSync, writeFileSync, existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const repo = join(dirname(fileURLToPath(import.meta.url)), "..");
const REA = "C:/Users/Kripto/AppData/Local/npm-cache/_npx/af752b90495482d7/node_modules/rea-agents/scripts/rea.mjs";
const BIN = join(repo, "captures", "synthv-unpacked-fixed.exe"); // 修正过 raw 指针的 file==RVA 版本，Ghidra 才能对齐 .text
const OUT = join(repo, "captures", "ghidra-decompile");

// 目标函数：注册 helpers/原语/闭包链 + setCurrentGroup 闭包表六槽 + 直挂族共享实现
const TARGETS = {
  helper_objfactory: "0x140eee270",
  helper_view: "0x140805450",
  register_primitive: "0x140f43900",
  binding_vector_push: "0x140f2dc40",
  ctor_userdata: "0x140f360e0",
  static_init_getter: "0x140f08af0",
  reg_maineditorview: "0x140b972f0",
  reg_trackmixer: "0x140ba7dd0",
  reg_pitchcurve: "0x140bb2b40",
  reg_objectfactory: "0x140bca890",
  reg_sv_namespace: "0x140bcf0b0",
  shared_construct_dispatch: "0x140761330",
  formb_impl_b824f0: "0x140b824f0",
  formb_impl_b96010: "0x140b96010",
  scg_slot0: "0x140b91af0",
  scg_slot1: "0x140b91b10",
  scg_slot2: "0x140b91b30",
  scg_slot3: "0x140b91b60",
  scg_slot4: "0x140b91b80",
  scg_slot5: "0x140b91b70",
};

// 系统 JAVA_HOME 指向 JDK 17（REA 拒绝，需 21+）；GraalVM 25 在 PATH 上，强制优先。
const env = {
  ...process.env,
  GHIDRA_INSTALL_DIR: process.env.GHIDRA_INSTALL_DIR ?? "C:/Users/Kripto/tools/ghidra_12.1.4_PUBLIC",
  JAVA_HOME: process.env.SV2_JAVA_HOME ?? "C:/Program Files/Java/GraalVM JDK 25",
  // 46.9MB PE 全分析实测 ~30 分钟（Decompiler Switch Analysis 独占 25 分钟）。
  // 60 分钟预算给足余量；首个函数付全成本，后续函数走已分析项目（秒级）。
  REA_GHIDRA_STARTUP_TIMEOUT_MS: process.env.REA_GHIDRA_STARTUP_TIMEOUT_MS ?? "3600000",
};

mkdirSync(OUT, { recursive: true });
const summary = [];
for (const [name, va] of Object.entries(TARGETS)) {
  const outFile = join(OUT, `${name}_${va}.json`);
  if (existsSync(outFile) && readFileSync(outFile, "utf8").includes('"pseudocode"')) {
    console.log(`skip (done): ${name}`);
    continue;
  }
  console.log(`decompile: ${name} @ ${va} ...`);
  const r = spawnSync("node", [REA, "decompile", BIN, va, "--provider", "ghidra", "--format", "json"], {
    env,
    encoding: "utf8",
    maxBuffer: 512 * 1024 * 1024,
    timeout: 70 * 60 * 1000,
  });
  const text = (r.stdout || "") + (r.stderr ? "" : "");
  let ok = false;
  try {
    const j = JSON.parse(r.stdout);
    ok = !j.error;
    writeFileSync(outFile, r.stdout);
  } catch {
    writeFileSync(outFile + ".err", r.stdout || r.stderr || "no output");
  }
  summary.push({ name, va, ok });
  console.log(`  -> ${ok ? "ok" : "FAILED (see .err)"}`);
}
writeFileSync(join(OUT, "run-summary.json"), JSON.stringify(summary, null, 1));
const failed = summary.filter((s) => !s.ok);
console.log(`done: ${summary.length - failed.length}/${summary.length} ok`);
if (failed.length) {
  console.log("failed:", failed.map((f) => f.name).join(", "));
  process.exitCode = 1;
}
