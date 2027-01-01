// Portable deployment for static hosts. Each weight already includes calibration.
const cache = new Map();
async function local(text, model) {
  if (!cache.has(model))
    cache.set(
      model,
      fetch(model + ".json").then((r) => r.json()),
    );
  const m = await cache.get(model);
  const words = (
    text
      .toLowerCase()
      .replace(/https?:\/\/\S+|www\.\S+/g, " ")
      .replace(/^.{0,90}?\(reuters\)\s*[-–—]?/, " ")
      .replace(
        /\b(reuters|via|getty images|featured image|read more|follow us|click here|associated press|twitter|facebook|video)\b/g,
        " ",
      )
      .match(/[a-z]{2,}/g) || []
  ).slice(0, 100);
  const freq = new Map();
  const keys =
    m.ngram === 2
      ? words.concat(words.slice(1).map((w, i) => words[i] + " " + w))
      : words;
  for (const k of keys)
    if (Object.hasOwn(m.terms, k)) freq.set(k, (freq.get(k) || 0) + 1);
  let norm = 0,
    z = m.bias;
  const effects = {};
  for (const [k, v] of freq) norm += (v * m.terms[k][0]) ** 2;
  for (const [k, v] of freq) {
    effects[k] = (v * m.terms[k][0] * m.terms[k][1]) / Math.sqrt(norm);
    z += effects[k];
  }
  const p = 1 / (1 + Math.exp(-z));
  const short =
    words.length < 20 || new Set(words.filter((w) => freq.has(w))).size < 10;
  const reason = short
    ? "Provide a longer English news lead with more familiar vocabulary."
    : Math.abs(p - 0.5) < 0.1 || p >= m.threshold !== p >= 0.5
      ? "Weak or conflicting signals. Check independent sources."
      : null;
  return {
    model,
    words: words.length,
    p_fake: p,
    label: reason ? "uncertain" : p >= m.threshold ? "fake" : "real",
    reason,
    confidence: reason ? null : Math.max(p, 1 - p),
    effects,
    baseline: m.bias,
  };
}
function parseCSV(s) {
  const rows = [];
  let field = "",
    quoted = false,
    closed = false;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (quoted) {
      if (c !== '"') field += c;
      else if (s[i + 1] === '"') {
        field += '"';
        i++;
      } else {
        quoted = false;
        closed = true;
      }
    } else if (c === "\n" || c === "\r") {
      if (c === "\r" && s[i + 1] === "\n") i++;
      rows.push(field.trim());
      field = "";
      closed = false;
    } else if (c === '"' && !field && !closed) quoted = true;
    else if (c === "," || c === '"' || closed)
      throw Error("Invalid quoting or extra column.");
    else field += c;
  }
  if (field || closed) rows.push(field.trim());
  if (
    quoted ||
    rows.shift() !== "text" ||
    !rows.length ||
    rows.length > 20 ||
    rows.some((x) => !x || x.length > 12000)
  )
    throw Error("Check the header, quotes, row count and article lengths.");
  return rows;
}
if (typeof module !== "undefined") module.exports = { local, parseCSV };
