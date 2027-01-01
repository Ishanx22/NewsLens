const test = require("node:test"),
  assert = require("node:assert/strict"),
  fs = require("node:fs");
const { parseCSV, local } = require("../newslens/static/local.js");
test("CSV quoting and line breaks", () =>
  assert.deepEqual(parseCSV('text\r\n"a,b""c\nd"\r\n'), ['a,b"c\nd']));
test("invalid CSV", () => {
  for (const x of [
    "text\n",
    'text\n"a',
    "text\na,b",
    "text\n" + "a\n".repeat(21),
    "title\na",
  ])
    assert.throws(() => parseCSV(x));
});
test("browser and Python model parity", async () => {
  global.fetch = async (path) => ({
    json: () => JSON.parse(fs.readFileSync("newslens/static/" + path)),
  });
  const text =
    "The government said the president would meet with members of the city council on Monday to review the results of a public vote.";
  for (const model of ["svm", "bayes", "logistic"]) {
    const python = JSON.parse(
      require("node:child_process").execFileSync("python", [
        "-m",
        "newslens.cli",
        "predict",
        text,
        "--model",
        model,
      ]),
    );
    const result = await local(text, model);
    assert.ok(Math.abs(python.p_fake - result.p_fake) < 1e-9);
    assert.equal(result.label, python.label);
  }
});
