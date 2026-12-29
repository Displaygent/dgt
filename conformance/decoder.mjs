// Dependency-free reference decoder for dgt/0.7-draft2 plain codes and dgt/0.8-candidate marked codes.
// Usage: node conformance/decoder.mjs "8c:gx-li-dpuz;g=puz!;k=base"
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { createCodec, parseJsonStrict } from "./decoder-core.mjs";

const read = path => readFileSync(new URL(path, import.meta.url));
const ext = parseJsonStrict(read("../versions/0.8-candidate/registry.json").toString("utf8"));
const baseBytes = read("../versions/0.7-draft2/registry.json");
if (createHash("sha256").update(baseBytes).digest("hex") !== ext.baseRegistry.sha256) throw new Error("draft2 registry hash mismatch");
export const codec = createCodec({ base: parseJsonStrict(baseBytes.toString("utf8")), ext });

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    console.log(JSON.stringify(codec.decode(process.argv[2]), null, 2));
  } catch (e) {
    console.error(e.message);
    process.exitCode = 1;
  }
}
