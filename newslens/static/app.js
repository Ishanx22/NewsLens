const $ = (id) => document.getElementById(id);
const names = {
  logistic: "Logistic regression",
  svm: "Linear SVM",
  bayes: "Naive Bayes",
  bert: "Tiny BERT",
};
const pct = (v) => (100 * v).toFixed(1) + "%";
const staticHost =
  location.hostname.endsWith(".github.io") ||
  new URLSearchParams(location.search).get("mode") === "local";
const esc = (s) =>
  s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const examples = [
  "City officials said on Monday that the council had voted to extend bus service across the northern district. The transport department will publish a revised schedule in June after a public hearing, according to a statement released by the mayor’s office.",
  "You will never believe what just happened at the secret meeting last night. The media won’t tell you about this shocking plan, but everyone needs to see it before they take it down. Share this story with all your friends right now!",
];
let index = 0,
  registry,
  revision = 0;
function route() {
  const page = ["batch", "performance"].includes(location.hash.slice(1))
    ? location.hash.slice(1)
    : "analyze";
  document
    .querySelectorAll("section")
    .forEach((s) => (s.hidden = s.id !== page));
  document
    .querySelectorAll("nav a")
    .forEach((a) => a.classList.toggle("active", a.hash === "#" + page));
  window.scrollTo(0, 0);
}
window.onhashchange = route;
route();
$("theme").onclick = () => document.documentElement.classList.toggle("dark");
const lines = Array.from({ length: 10 }, (_, i) => i + 1);
$("globe").innerHTML =
  '<g transform="translate(184 90) rotate(22)"><circle r="78"/>' +
  lines
    .map(
      (i) =>
        `<ellipse rx="${7 * i}" ry="78"/><path d="M${-Math.sqrt(6084 - (i * 14 - 77) ** 2)} ${i * 14 - 77} Q0 ${i * 14 - 60} ${Math.sqrt(6084 - (i * 14 - 77) ** 2)} ${i * 14 - 77}"/>`,
    )
    .join("") +
  '</g><g transform="rotate(-17 184 90)"><ellipse cx="184" cy="90" rx="158" ry="29"/><ellipse cx="184" cy="90" rx="130" ry="37"/><circle cx="301" cy="71" r="5" fill="#ef7346" stroke="none"/><circle cx="65" cy="106" r="4" fill="currentColor"/></g><path d="M0 90H350M184 0V180" stroke-dasharray="3 5"/>';
function wave(busy) {
  $("report").innerHTML =
    `<div class="empty"><div class="wave ${busy ? "busy" : ""}">${Array.from({ length: 54 }, (_, i) => `<i style="height:${6 + Math.abs(Math.cos(i * 2.2) * Math.sin(i * 0.26)) * 78 * Math.sin((i / 54) * Math.PI)}px;animation-delay:-${i / 12}s"></i>`).join("")}</div><h2>${busy ? "Reading the lead…" : "Ready when you are"}</h2><p>${busy ? "Calculating feature contributions." : "Add at least 20 words to explore the prediction, confidence and influential phrases."}</p></div>`;
  $("status").textContent = busy ? "ANALYZING" : "STANDBY";
}
function reset() {
  revision++;
  wave(false);
  $("count").textContent =
    $("input").value.length.toLocaleString() + " / 12,000 characters";
  $("run").disabled = !registry;
}
$("input").oninput = $("model").onchange = $("compare").onchange = reset;
$("sample").onclick = () => {
  $("input").value = examples[index++ % 2];
  reset();
};
$("clear").onclick = () => {
  $("input").value = "";
  reset();
  $("input").focus();
};
reset();
async function post(path, body) {
  const response = await fetch("api/v1/" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) throw Error(data.error || "Analysis failed");
  return data;
}
function render(results, text) {
  const r = results[0];
  const terms = Object.entries(r.effects).sort(
    (a, b) => Math.abs(b[1]) - Math.abs(a[1]),
  );
  const chosen = [1, -1].flatMap((sign) =>
    terms.filter(([, v]) => v * sign > 0).slice(0, 3),
  );
  const pattern = chosen
    .map(([k]) => k)
    .sort((a, b) => b.length - a.length)
    .join("|");
  let excerpt = esc(text.split(/\s+/).slice(0, 100).join(" "));
  if (pattern)
    excerpt = excerpt.replace(
      new RegExp("\\b(" + pattern + ")\\b", "gi"),
      (w) =>
        `<mark class="${r.effects[w.toLowerCase()] > 0 ? "neg" : ""}">${w}</mark>`,
    );
  $("status").textContent = r.reason ? "ABSTAINED" : "COMPLETE";
  $("report").innerHTML =
    `<small>${names[r.model]}</small><div class="row"><h2>${r.reason ? "Uncertain" : r.label === "fake" ? "Fake-like style" : "Real-like style"}</h2><b>${r.reason ? "" : pct(r.confidence) + " confidence"}</b></div>
 <div class="track"><div style="width:${100 * r.p_fake}%"></div></div><div class="row subtle"><span>Fake-like ${pct(r.p_fake)}</span><span>Real-like ${pct(1 - r.p_fake)}</span></div>
 <p>${r.reason || "Pattern match only. Check the source, date and supporting evidence."}</p>
 ${results.length > 1 ? `<div class="scroll"><table><tr>${results.map((x) => "<th>" + names[x.model] + "</th>").join("")}</tr><tr>${results.map((x) => "<td>" + x.label + "<br>" + (x.confidence ? pct(x.confidence) : "—") + "</td>").join("")}</tr></table></div>` : ""}
 ${chosen.length ? `<small>LOCAL SIGNALS · LOG ODDS</small><p>${chosen.map(([k, v]) => `<mark class="${v > 0 ? "neg" : ""}">${k} ${v > 0 ? "+" : ""}${v.toFixed(2)}</mark>`).join(" &nbsp; ")}</p><div class="subtle">Orange pushes toward fake · Green toward real</div><blockquote>${excerpt}</blockquote>` : ""}`;
}
$("run").onclick = async () => {
  const text = $("input").value.trim(),
    id = ++revision;
  if (!text) {
    $("input").focus();
    $("report").textContent = "Enter text or load a synthetic sample.";
    return;
  }
  const model = $("model").value,
    models = $("compare").checked
      ? [model, ...Object.keys(registry.hashes).filter((k) => k !== model)]
      : [model];
  wave(true);
  $("run").disabled = true;
  try {
    const [results] = await Promise.all([
      Promise.all(
        models.map((model) =>
          staticHost ? local(text, model) : post("explain", { text, model }),
        ),
      ),
      new Promise((resolve) => setTimeout(resolve, 450)),
    ]);
    if (id === revision) render(results, text);
  } catch (e) {
    if (id === revision) {
      $("status").textContent = "ERROR";
      $("report").textContent = e.message;
    }
  } finally {
    $("run").disabled = false;
  }
};
$("process").onclick = async () => {
  const file = $("file").files[0];
  try {
    if (
      !file ||
      file.size > 250000 ||
      !file.name.toLowerCase().endsWith(".csv")
    )
      throw Error("Choose a CSV up to 250 KB.");
    const rows = parseCSV(
      new TextDecoder("utf-8", { fatal: true }).decode(
        await file.arrayBuffer(),
      ),
    );
    const results = staticHost
      ? await Promise.all(rows.map((x) => local(x, registry.default)))
      : await post("batch-predict", {
          articles: rows.map((text) => ({ text })),
        });
    const csv = [
      "row,label,p_fake,confidence",
      ...results.map((r, i) =>
        [i + 1, r.label, r.p_fake, r.confidence].join(","),
      ),
    ].join("\n");
    const a = document.createElement("a");
    a.download = "newslens.csv";
    a.href = "data:text/csv;charset=utf-8," + encodeURIComponent(csv);
    a.textContent = "Download " + results.length + " predictions ↓";
    $("output").replaceChildren(a);
  } catch (e) {
    $("output").textContent = e.message;
  }
};
function dashboard() {
  const d = registry.dataset;
  $("dashboard").innerHTML =
    `<article class="scroll"><h2>Held-out performance</h2><p>${d.splits[3]} leads · Fake is positive · Before abstention</p><table><tr><th>Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>Macro F1</th><th>AUC</th><th>Brier ↓</th></tr>${Object.entries(
      registry.models,
    )
      .map(
        ([k, { test: t }]) =>
          `<tr><td>${names[k]} ${k === registry.default ? "★" : k === "bert" ? "(offline)" : ""}</td>${[t.accuracy, t.precision, t.recall, t.macro_f1, t.auc, t.brier].map((x) => "<td>" + x.toFixed(3) + "</td>").join("")}</tr>`,
      )
      .join(
        "",
      )}</table>★ Serving default · Brier measures probability error.</article>
 <div class="grid"><article><div class="heading row"><h2>Confusion matrix</h2><select id="matrixModel" aria-label="Matrix model">${Object.keys(
   registry.models,
 )
   .map((k) => `<option value="${k}">${names[k]}</option>`)
   .join(
     "",
   )}</select></div>Rows are actual labels. Columns are predictions.<div class="matrix" id="matrix"></div><p id="cell" aria-live="polite"></p></article><article><h2>ISOT · Dataset profile</h2><p>${d.used.toLocaleString()} sampled leads from ${d.raw.toLocaleString()} rows</p><div class="track"><div style="width:${(100 * d.labels[1]) / d.used}%"></div></div><div class="row"><span>${d.labels[1]} fake</span><span>${d.labels[0]} real</span></div><p>Publisher bias is strong. A Reuters marker alone predicts ${pct(d.marker_test_accuracy)} of test labels. We strip that marker, but writing style and date still leak source information.</p></article></div>`;
  $("matrixModel").value = registry.default;
  $("matrixModel").onchange = () => {
    $("matrix").replaceChildren();
    registry.models[$("matrixModel").value].test.matrix
      .flat()
      .forEach((n, i) => {
        const b = document.createElement("button");
        b.textContent =
          ["Real → Real", "Real → Fake", "Fake → Real", "Fake → Fake"][i] +
          " · " +
          n;
        b.onclick = () =>
          ($("cell").textContent =
            n +
            " " +
            [
              "true negatives",
              "false positives",
              "false negatives",
              "true positives",
            ][i] +
            " (" +
            pct(n / d.splits[3]) +
            " of test leads).");
        $("matrix").append(b);
      });
    $("cell").textContent = "Select a cell for details.";
  };
  $("matrixModel").onchange();
}
fetch("registry.json")
  .then((r) => r.json())
  .then((data) => {
    registry = data;
    for (const k of Object.keys(data.hashes))
      $("model").add(new Option(names[k], k));
    $("model").value = data.default;
    $("version").textContent =
      (staticHost ? "On-device" : "API") + " · " + data.version;
    reset();
    dashboard();
  })
  .catch(() => {
    $("version").textContent = "Model registry unavailable";
  });
