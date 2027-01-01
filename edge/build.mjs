// Build a self-contained worker from the same serving bundle as the Python image.
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
const read = (name) =>
  readFileSync(new URL("../newslens/static/" + name, import.meta.url), "utf8");
const registry = JSON.parse(read("registry.json"));
const assets = {};
for (const name of [
  "index.html",
  "app.js",
  "style.css",
  "icon.svg",
  "local.js",
  "registry.json",
  ...Object.keys(registry.hashes).map((k) => k + ".json"),
]) {
  const source = read(name);
  const expected = registry.hashes[name.split(".")[0]];
  if (
    expected &&
    createHash("sha256").update(source).digest("hex") !== expected
  )
    throw Error("Invalid model " + name);
  assets["/" + name] = source;
}
const handler = readFileSync(new URL("handler.js", import.meta.url), "utf8");
writeFileSync(
  process.argv[2],
  "const assets=" +
    JSON.stringify(assets) +
    ";\n" +
    read("local.js") +
    "\n" +
    handler,
);
