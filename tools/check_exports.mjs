// check_exports.mjs — 验证 rea-agents 内部模块的导出面（rea_batch_session.mjs 前置自检）。
import { pathToFileURL } from "node:url";

const PKG = "C:/Users/Kripto/AppData/Local/npm-cache/_npx/af752b90495482d7/node_modules/rea-agents/dist";
for (const mod of [
  "config/parseConfig.js",
  "composition/binary.js",
  "domain/analysisErrorProjection.js",
]) {
  const url = pathToFileURL(PKG + "/" + mod).href;
  try {
    const m = await import(url);
    console.log(mod, "->", Object.keys(m).join(","));
  } catch (e) {
    console.log(mod, "IMPORT FAIL:", String(e.message).slice(0, 120));
  }
}
