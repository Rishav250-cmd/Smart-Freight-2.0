import { copyFile, mkdir, readdir } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const scriptDirectory = dirname(fileURLToPath(import.meta.url));
const sourceDirectory = resolve(scriptDirectory, "../../contracts");
const destinationDirectory = resolve(scriptDirectory, "../src/mocks/contracts");

await mkdir(destinationDirectory, { recursive: true });

let contractFiles;
try {
  contractFiles = (await readdir(sourceDirectory))
    .filter((file) => file.endsWith(".json"))
    .sort();
} catch (error) {
  const vendoredFiles = (await readdir(destinationDirectory)).filter((file) => file.endsWith(".json"));
  if (error.code !== "ENOENT" || vendoredFiles.length === 0) {
    throw error;
  }
  console.log(`Using ${vendoredFiles.length} vendored contract files; /contracts is unavailable.`);
  process.exit(0);
}

await Promise.all(
  contractFiles.map((file) =>
    copyFile(resolve(sourceDirectory, file), resolve(destinationDirectory, file)),
  ),
);

console.log(`Synced ${contractFiles.length} contract files to src/mocks/contracts/.`);
