import { rm } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const generatedDirectories = [
  new URL("../server/dist/", import.meta.url),
  new URL("../server/.build/", import.meta.url),
].map(fileURLToPath);

await Promise.all(
  generatedDirectories.map((directory) =>
    rm(directory, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 })
  )
);
