import { spawn } from "node:child_process";
import { mkdir, rename, rm, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const serverDir = fileURLToPath(new URL("../server/", import.meta.url));
const buildRoot = path.join(serverDir, ".build");
const token = `${process.pid}-${Date.now()}`;
const temporaryRoot = path.join(buildRoot, `emit-${token}`);
const temporaryDist = path.join(temporaryRoot, "dist");
const swapLock = path.join(buildRoot, "swap.lock");
const previousDist = path.join(buildRoot, `previous-${token}`);
const distDir = path.join(serverDir, "dist");
const tscBin = path.join(serverDir, "node_modules", "typescript", "bin", "tsc");
const tsconfig = path.join(serverDir, "tsconfig.json");

await mkdir(temporaryRoot, { recursive: true });
try {
  await runTsc();
  await acquireSwapLock();
  try {
    const hadDist = await moveIfPresent(distDir, previousDist);
    try {
      // 新编译树完整后才替换 dist，避免并发命令读到半套 emit。
      await rename(temporaryDist, distDir);
    } catch (error) {
      if (hadDist) await rename(previousDist, distDir);
      throw error;
    }
  } finally {
    await rm(swapLock, { recursive: true, force: true });
  }
} finally {
  await rm(previousDist, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 });
  await rm(temporaryRoot, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 });
}

function runTsc() {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [tscBin, "-p", tsconfig, "--outDir", temporaryDist], {
      cwd: serverDir,
      stdio: "inherit",
      windowsHide: true,
    });
    child.once("error", reject);
    child.once("exit", (code, signal) => {
      if (code === 0) resolve();
      else reject(new Error(`tsc failed with ${signal ? `signal ${signal}` : `exit code ${code}`}`));
    });
  });
}

async function acquireSwapLock() {
  const deadline = Date.now() + 60_000;
  while (true) {
    try {
      await mkdir(swapLock);
      return;
    } catch (error) {
      if (error?.code !== "EEXIST") throw error;
      const info = await stat(swapLock).catch(() => null);
      if (info && Date.now() - info.mtimeMs > 5 * 60_000) {
        await rm(swapLock, { recursive: true, force: true });
        continue;
      }
      if (Date.now() >= deadline) throw new Error("timed out waiting for the dist swap lock");
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
  }
}

async function moveIfPresent(from, to) {
  try {
    await rename(from, to);
    return true;
  } catch (error) {
    if (error?.code === "ENOENT") return false;
    throw error;
  }
}
