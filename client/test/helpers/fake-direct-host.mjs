import { createServer } from "node:http";

export async function listenFakeDirectHost(steps) {
  const requests = [];
  const sockets = new Set();
  const server = createServer(async (req, res) => {
    try {
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      const json = JSON.parse(Buffer.concat(chunks).toString("utf8"));
      const record = { json, method: req.method, url: req.url, socket: req.socket.remotePort };
      const index = requests.push(record) - 1;
      const step = typeof steps === "function" ? await steps(record) : steps[index];
      if (!step) {
        res.writeHead(500).end();
        return;
      }
      if (step.drop) {
        req.socket.destroy();
        return;
      }
      const payload = step.body ?? JSON.stringify({
        jsonrpc: "2.0",
        id: step.badId ? json.id + 1 : json.id,
        ...(step.error ? { error: step.error } : {}),
        ...(Object.hasOwn(step, "result") ? { result: step.result } : {}),
      });
      res.writeHead(step.status ?? 200, {
        "Content-Type": "application/json",
        "Content-Length": Buffer.byteLength(payload),
        ...step.headers,
      });
      if (step.truncate || step.stall) {
        res.write(payload.slice(0, 1), () => {
          if (step.truncate) req.socket.destroy();
        });
      } else {
        res.end(payload);
      }
    } catch {
      req.socket.destroy();
    }
  });
  server.on("connection", (socket) => {
    sockets.add(socket);
    socket.once("close", () => sockets.delete(socket));
  });
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", resolve);
  });

  return {
    endpoint: "http://127.0.0.1:" + server.address().port + "/mcp",
    requests,
    async close() {
      if (!server.listening) return;
      const closed = new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve()));
      for (const socket of sockets) socket.destroy();
      await closed;
    },
  };
}
