import { pathToFileURL } from "node:url";
import { DirectHostSession } from "../server/dist/host/direct/direct-session.js";

export async function readIdentity(expectedPid) {
  const session = new DirectHostSession({ expectedPid });
  try {
    return await session.withExclusive(async (lease) => {
      const { data } = await lease.read("hostIdentityV1", {});
      const status = session.getStatus();
      if (status.state !== "attached") throw new Error("直连宿主未连接");
      return {
        state: status.state,
        pid: status.identity.pid,
        productVersion: status.identity.productVersion,
        ...data,
      };
    });
  } finally {
    await session.close();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    const pid = process.argv[2] === undefined ? undefined : Number(process.argv[2]);
    if (pid !== undefined && (!Number.isSafeInteger(pid) || pid <= 0)) throw new TypeError("无效的预期宿主 PID");
    console.log(JSON.stringify(await readIdentity(pid)));
  } catch (error) {
    console.error(JSON.stringify({ code: error?.code, message: error?.message }));
    process.exitCode = 1;
  }
}
