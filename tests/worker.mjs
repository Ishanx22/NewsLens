// Exercise the exact generated deployment module using the Web Request API.
import { strict as assert } from "node:assert";
import worker from "../dist/worker.mjs";
import { execFileSync } from "node:child_process";
const text =
  "The city council said in a statement that the president would meet with local officials on Monday to discuss the new proposal.";
async function post(path, body, expected = 200) {
  const data = JSON.stringify(body);
  const res = await worker.fetch(
    new Request("https://localhost/api/v1/" + path, {
      method: "POST",
      body: data,
      headers: {
        "content-type": "application/json",
        "content-length": String(Buffer.byteLength(data)),
      },
    }),
  );
  assert.equal(res.status, expected);
  return res.json();
}
for (const model of ["svm", "logistic", "bayes"]) {
  const req = { model, text };
  const reference = JSON.parse(
    execFileSync("python", [
      "-m",
      "newslens.cli",
      "predict",
      text,
      "--model",
      model,
    ]),
  );
  const result = await post("explain", req);
  assert.equal(result.label, reference.label);
  assert.equal(result.words, reference.words);
  assert.ok(Math.abs(result.p_fake - reference.p_fake) < 1e-10);
  const [first, second] = await post("batch-predict", {
    articles: [req, { text: "short" }],
  });
  assert.deepEqual(first, await post("predict", req));
  assert.equal(second.label, "uncertain");
}
await post("predict", { model: "constructor", text }, 422);
await post("batch-predict", { articles: [] }, 422);
console.log("Edge scorer parity, batch and validation checks passed");
