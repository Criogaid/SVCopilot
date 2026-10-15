#!/usr/bin/env node
// rea_batch_session.mjs — 长驻 REA/Ghidra 会话批量反编译。
//
// 为什么存在：REA CLI 每次调用都 -import + 全分析 + -deleteProject（46.9MB PE 约 40 分钟/次），
// 20 个函数不可行。本脚本用 createBinarySession 长驻（CLI/MCP 共用的生产组合根），
// open 一次付 40 分钟分析成本，之后 procedure_pseudo_code 秒级连发。
//
// 用法: node tools/rea_batch_session.mjs
// 前置: captures/ghidra-seeds.txt（gen_ghidra_seeds.py 产物，REA_GHIDRA_SEED_FILE）
// 产物: captures/ghidra-decompile/<name>_<va>.json + run-summary.json
//
// shortcut: 直接 import rea-agents 的 dist/（npx 缓存路径硬编码）；
//           REA 升级挪走缓存时会 ImportError，届时用 `npm root -g` 或重装 rea-agents 换路径。

import { writeFileSync, mkdirSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import { dirname, join } from "node:path";
import { Console } from "node:console";

const PKG = "C:/Users/Kripto/AppData/Local/npm-cache/_npx/af752b90495482d7/node_modules/rea-agents/dist";
const imp = (rel) => import(pathToFileURL(PKG + "/" + rel).href);
const { parseConfig } = await imp("config/parseConfig.js");
const { createBinarySession } = await imp("composition/binary.js");
const { createLogger } = await imp("logger.js");

const repo = join(dirname(fileURLToPath(import.meta.url)), "..");
const BIN = join(repo, "captures", "synthv-unpacked-fixed.exe");
const OUT = join(repo, "captures", "ghidra-decompile");
const SEEDS = join(repo, "captures", "ghidra-seeds.txt");

// 目标：核心链 + 五注册器 + setCurrentGroup 六槽 + 共享 impl（见 WORKLOG 会话 2）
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
  scg_slot2: "0x140b91b30",
  scg_slot3: "0x140b91b60",
  scg_slot4: "0x140b91b80",
  scg_slot5: "0x140b91b70",
};

const environment = {
  ...process.env,
  GHIDRA_INSTALL_DIR: "C:/Users/Kripto/tools/ghidra_12.1.4_PUBLIC",
  JAVA_HOME: "C:/Program Files/Java/GraalVM JDK 25",
  REA_GHIDRA_SEED_FILE: SEEDS,
  REA_GHIDRA_STARTUP_TIMEOUT_MS: "3600000",
  REA_ANALYSIS_PROVIDER: "ghidra",
};
const parsed = parseConfig(environment);
if (!parsed.ok) {
  console.error("config error:", parsed.error?.message ?? parsed.error);
  process.exit(1);
}
const logger = createLogger("batch", "warn");
const session = createBinarySession(parsed.value, logger, environment);

mkdirSync(OUT, { recursive: true });
const opened = await session.open(BIN, {});
if (!opened.ok) {
  console.error("open failed:", JSON.stringify(opened.error, null, 1).slice(0, 2000));
  process.exit(1);
}
console.error(`open ok: ${BIN}`);

const summary = [];
for (const [name, va] of Object.entries(TARGETS)) {
  const outFile = join(OUT, `${name}_${va}.json`);
  try {
    const r = await session.execute("procedure_pseudo_code", { procedure: va });
    if (r.ok) {
      writeFileSync(outFile, JSON.stringify(r.value, null, 1));
      summary.push({ name, va, ok: true });
      console.error(`ok: ${name}`);
    } else {
      writeFileSync(outFile + ".err", JSON.stringify(r.error ?? r, null, 1));
      summary.push({ name, va, ok: false });
      console.error(`fail: ${name}`);
    }
  } catch (e) {
    writeFileSync(outFile + ".err", String(e?.stack ?? e));
    summary.push({ name, va, ok: false, thrown: true });
    console.error(`throw: ${name}:`, String(e?.message ?? e).slice(0, 200));
  }
}
writeFileSync(join(OUT, "run-summary.json"), JSON.stringify(summary, null, 1));
await session.close({});
const ok = summary.filter((s) => s.ok).length;
console.error(`done: ${ok}/${summary.length}`);
process.exit(ok === summary.length ? 0 : 1);
