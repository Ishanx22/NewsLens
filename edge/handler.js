// Shared with local.js in the generated ES module.
const registry = JSON.parse(assets["/registry.json"]);
const peers = new Map();
const types = {
  html: "text/html",
  svg: "image/svg+xml",
  css: "text/css",
  js: "text/javascript",
  json: "application/json",
};
function limited(peer) {
  const now = Date.now();
  let record = peers.get(peer);
  if (!record || record.until <= now) {
    if (peers.size >= 2048)
      for (const [key, value] of peers)
        if (value.until <= now) peers.delete(key);
    if (peers.size >= 2048) return true;
    record = { count: 0, until: now + 60000 };
    peers.set(peer, record);
  }
  return ++record.count > 60;
}
function valid(item) {
  return (
    item &&
    typeof item.text === "string" &&
    item.text.trim() &&
    item.text.length <= 12000 &&
    Object.keys(item).every((k) => ["text", "model"].includes(k)) &&
    (item.model == null ||
      (typeof item.model === "string" &&
        Object.hasOwn(registry.hashes, item.model)))
  );
}
async function run(item, detail) {
  const name = item.model ?? registry.default;
  if (!cache.has(name))
    cache.set(name, JSON.parse(assets["/" + name + ".json"]));
  const result = await local(item.text.trim(), name);
  if (!detail) result.effects = {};
  return result;
}
export default {
  async fetch(req) {
    const path = new URL(req.url).pathname;
    const headers = {
      "X-Request-ID": crypto.randomUUID(),
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "no-referrer",
    };
    const send = (body, status = 200) =>
      Response.json(body, { headers, status });
    if (req.method === "GET" || req.method === "HEAD") {
      if (path === "/health") return send({ status: "ok" });
      if (path === "/health/ready") return send({ version: registry.version });
      if (path === "/api/v1/models") return send(registry);
      const key = path === "/" ? "/index.html" : path;
      if (Object.hasOwn(assets, key)) {
        headers["Content-Type"] =
          types[key.split(".").pop()] + "; charset=utf-8";
        headers["Content-Security-Policy"] =
          "default-src 'self'; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'";
        return new Response(assets[key], { headers });
      }
    }
    if (
      req.method !== "POST" ||
      !["/api/v1/predict", "/api/v1/explain", "/api/v1/batch-predict"].includes(
        path,
      )
    )
      return send({ error: "Unknown path" }, 404);
    if (limited(req.headers.get("cf-connecting-ip") || "anonymous"))
      return send({ error: "Rate limit exceeded" }, 429);
    if (req.headers.get("content-type")?.split(";")[0] !== "application/json")
      return send({ error: "JSON required" }, 415);
    if (
      !req.headers.has("content-length") ||
      Number(req.headers.get("content-length")) > 300000
    )
      return send({ error: "Check request size" }, 413);
    let body;
    try {
      body = await req.json();
    } catch {
      return send({ error: "Invalid JSON" }, 422);
    }
    if (path.endsWith("batch-predict")) {
      if (
        !Array.isArray(body?.articles) ||
        Object.keys(body).length !== 1 ||
        !body.articles.length ||
        body.articles.length > 20 ||
        !body.articles.every(valid)
      )
        return send({ error: "Invalid batch" }, 422);
      return send(
        await Promise.all(body.articles.map((item) => run(item, false))),
      );
    }
    if (!valid(body)) return send({ error: "Invalid article" }, 422);
    return send(await run(body, path.endsWith("explain")));
  },
};
