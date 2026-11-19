import { copyFile, mkdir } from "node:fs/promises";
import { directLuaAssets } from "../server/dist/host/direct/programs.js";

export async function copyDirectLuaAssets() {
  const source = new URL("../server/src/host/direct/lua/", import.meta.url);
  const target = new URL("../server/dist/host/direct/lua/", import.meta.url);
  await mkdir(target, { recursive: true });
  await Promise.all(directLuaAssets.map((asset) => copyFile(new URL(asset, source), new URL(asset, target))));
}

await copyDirectLuaAssets();
