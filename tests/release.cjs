// Compare a deployed UI's downloaded results against the independent Python API.
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const { chromium } = require("playwright-core");
const ui = process.argv[2],
  api = process.argv[3];
const leads = [
  "The municipal council said on Wednesday that the government would publish a revised budget after a public meeting in the city next week.",
  "You will never guess what these people have done to us now. They are hiding the truth and everyone should share this with all their friends right now!",
  "Too short.",
];
async function request(path, body, status = 200) {
  const res = await fetch(
    new URL(path, api),
    body
      ? {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  assert.equal(res.status, status, path);
  assert.ok(res.headers.get("x-request-id"));
  return res.json();
}
(async () => {
  const ready = await request("/health/ready");
  const models = await request("/api/v1/models");
  assert.equal(models.version, ready.version);
  const articles = leads.map((text) => ({ text }));
  const batch = await request("/api/v1/batch-predict", { articles });
  for (const [i, item] of articles.entries()) {
    const r = await request("/api/v1/predict", item);
    assert.deepEqual(r, batch[i]);
    const explanation = await request("/api/v1/explain", item);
    assert.equal(explanation.p_fake, r.p_fake);
    const z = Object.values(explanation.effects).reduce(
      (s, x) => s + x,
      explanation.baseline,
    );
    assert.ok(Math.abs(1 / (1 + Math.exp(-z)) - r.p_fake) < 1e-10);
  }
  assert.deepEqual(
    batch.map((r) => r.label),
    ["real", "fake", "uncertain"],
  );
  await request(
    "/api/v1/batch-predict",
    { articles: Array(21).fill(articles[0]) },
    422,
  );
  await request("/api/v1/predict", { text: "x".repeat(12001) }, 422);
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  try {
    const page = await browser.newPage();
    await page.goto(ui);
    await page.waitForSelector("#run:enabled");
    assert.ok((await page.innerText("#version")).includes(ready.version));
    await page.click('a[href="#batch"]');
    await page.setInputFiles("#file", {
      name: "probes.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(["text", ...leads].join("\n")),
    });
    await page.click("#process");
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.click("#output a"),
    ]);
    const rows = (await fs.readFile(await download.path(), "utf8"))
      .trim()
      .split("\n");
    assert.equal(rows.shift(), "row,label,p_fake,confidence");
    assert.equal(rows.length, batch.length);
    rows.forEach((row, i) => {
      const [n, label, p, confidence] = row.split(",");
      assert.equal(+n, i + 1);
      assert.equal(label, batch[i].label);
      assert.ok(Math.abs(+p - batch[i].p_fake) < 1e-10);
      if (batch[i].confidence === null) assert.equal(confidence, "");
      else assert.ok(Math.abs(+confidence - batch[i].confidence) < 1e-10);
    });
    console.log({ ui, api, version: ready.version, rows });
  } finally {
    await browser.close();
  }
})();
