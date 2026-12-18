import { mountCandidate } from "./candidate.js";
import { reviewComparison, reviewPresentation } from "./review_card.js";

const paths = {
  brand: '<path d="M12 3v17m-5 0h10M4 7h16M6 7l-3 7h6L6 7Zm12 0-3 7h6l-3-7Z"/>',
  library: '<path d="M4 5h5v15H4zM9 5h5v15H9zM16 6l4-1 3 14-4 1z"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
  check: '<path d="M12 22c5-2 8-5 8-11V6l-8-3-8 3v5c0 6 3 9 8 11Z"/><path d="m8 12 3 3 5-6"/>',
  review: '<path d="M13 5H5v15h14v-8m-8 3 2-.4L21 7l-3-3-8 8-.4 3Z"/>',
  database: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>',
  settings: '<path d="M5 4v16M12 4v16M19 4v16M2 8h6m1 7h6m1-7h6"/>',
  code: '<path d="m8 6-6 6 6 6m8-12 6 6-6 6M14 4l-4 16"/>',
  upload: '<path d="M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5"/>',
  file: '<path d="M6 3h8l4 4v14H6zM14 3v5h4m-9 5h6m-6 4h6"/>',
  search: '<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/>',
  arrow: '<path d="M5 12h14m-6-6 6 6-6 6"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/>',
  external: '<path d="M14 4h6v6m0-6-9 9M9 5H4v15h15v-5"/>',
};
const labels = {
  library: "Case library", extraction: "Extraction", validation: "Validation",
  review: "Manual review", registries: "Legal registries", guidelines: "Extraction guidelines", settings: "Settings",
};
const demoText = "The tenant argued that the notice was delivered late. The trial court denied the motion without deciding when the notice was delivered. The appellate court reviewed the denial.";
const demo = { id: "demo", filename: "Rivera v. Northwind", text_status: "available" };
const content = document.querySelector("main");
const picker = document.querySelector("#pdf");
let library = [];
let libraryError = "";
let pdfTextEnabled = false;
let query = "";
let importing = false;
let renderVersion = 0;
let noticeTimer;

function svg(name) {
  return `<svg viewBox="0 0 24 24" aria-hidden="true">${paths[name]}</svg>`;
}
function icon(name) {
  return `<i data-icon="${name}" aria-hidden="true">${svg(name)}</i>`;
}
function escapeText(value) {
  const div = document.createElement("div");
  div.textContent = value;
  return div.innerHTML.replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}
function title(item) {
  return item.filename.replace(/\.pdf$/i, "");
}
function heading(name, description, action = "") {
  return `<div class="heading"><div><h1>${name}</h1><p class="lead">${description}</p></div>${action}</div>`;
}
function badge(text, type = "") {
  return `<span class="badge ${type}">${text}</span>`;
}
function example(message) {
  return `<div class="banner">${icon("info")}<span>${message}</span></div>`;
}
function card(name, body) {
  return `<article class="panel card"><h3>${name}</h3>${body}</article>`;
}
function flash(message) {
  const notice = document.querySelector("#notice");
  notice.textContent = message;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { notice.textContent = ""; }, 5500);
}
async function call(path, options) {
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "The request failed.");
  return result;
}
async function loadLibrary() {
  try {
    const payload = await call("/api/cases");
    library = payload.cases;
    pdfTextEnabled = payload.pdfTextEnabled;
    libraryError = "";
  } catch {
    libraryError = "The local library could not be loaded. Refresh the page to retry.";
  }
}
function formatDate(date) {
  return date ? new Intl.DateTimeFormat(undefined, { dateStyle: "medium" })
    .format(new Date(date.replace(" ", "T") + "Z")) : "—";
}
function libraryRows() {
  const matched = library.filter(item => title(item).toLowerCase().includes(query.trim().toLowerCase()));
  const tbody = document.querySelector("#opinions");
  tbody.innerHTML = matched.map(item => {
    return `<tr>
      <td><a class="case-link" href="#case/${item.id}"><span class="file-icon">${svg("file")}</span>
      <span>${escapeText(title(item))}<small>Local PDF</small></span></a></td>
      <td>${badge("Imported", "green")}</td>
      <td>${formatDate(item.imported_at)}</td>
      <td><a href="#case/${item.id}" aria-label="Open ${escapeText(title(item))}">${icon("arrow")}</a></td></tr>`;
  }).join("") || '<tr><td class="table-empty" colspan="4">No opinions match your search.</td></tr>';
}
function libraryView() {
  content.innerHTML = `${heading("Case library", "Import judicial opinions and inspect their source documents.")}
    ${libraryError ? example(libraryError) : ""}
    <section class="import" aria-labelledby="import-title">
      <span class="medallion">${svg("upload")}</span>
      <div class="import-copy"><h2 id="import-title">Add an opinion</h2><p>PDF files up to 32 MB. Stored in your local library.</p></div>
      <button id="import" class="button primary" ${importing ? "disabled" : ""}>${icon("upload")} ${importing ? "Importing…" : "Import PDF"}</button>
    </section>
    <section class="panel" aria-labelledby="opinion-title">
      <div class="panel-head"><h2 id="opinion-title">Opinions <span class="count" aria-label="${library.length} imported">${library.length}</span></h2>
      <label class="search">${icon("search")}<input type="search" id="search" placeholder="Search opinions" aria-label="Search opinions"></label></div>
      <div class="table-wrap"><table><thead><tr><th scope="col">Opinion</th><th scope="col">Status</th><th scope="col">Imported</th><th scope="col" aria-label="Open"></th></tr></thead>
      <tbody id="opinions"></tbody></table></div>
    </section>
    <section class="flow"><h2>Research workflow</h2><div class="grid">
      <a class="panel card" href="#extraction"><h3>${icon("layers")} Extraction</h3><p>Inspect Stage 2 and Stage 3 example records.</p></a>
      <a class="panel card" href="#validation"><h3>${icon("check")} Validation</h3><p>Explore structural and semantic findings.</p></a>
      <a class="panel card" href="#review"><h3>${icon("review")} Manual review</h3><p>Compare a correction with its source passage.</p></a>
    </div></section>`;
  libraryRows();
  const search = document.querySelector("#search");
  search.value = query;
  search.addEventListener("input", () => { query = search.value; libraryRows(); });
  document.querySelector("#import").addEventListener("click", () => picker.click());
}
function tabs(items, selected) {
  return `<nav aria-label="View" class="tabs">${items.map(([path, text, key]) =>
    `<a href="#${path}" ${key === selected ? 'aria-current="page"' : ""}>${text}</a>`).join("")}</nav>`;
}
function textState(status) {
  const messages = {
    reader_unavailable: "Install the optional PDF text reader before importing to generate previews.",
    unreadable: "A text preview could not be generated. Open the original PDF to read the opinion.",
    protected: "This PDF is encrypted. Open the original PDF to use your browser’s password prompt.",
    empty: "No embedded text was found. Scanned pages are available in the original PDF.",
  };
  return messages[status];
}
async function caseView(id, tab, version, record) {
  const item = id === "demo" ? demo : library.find(row => row.id === id);
  if (!item) {
    content.innerHTML = heading("Opinion unavailable", "Open the case library to select an opinion.", '<a class="button" href="#library">Case library</a>');
    return;
  }
  const sample = id === "demo";
  const url = `/api/cases/${id}/pdf`;
  const prefix = `case/${id}`;
  const active = sample || tab === "text" ? "text" : "pdf";
  content.innerHTML = `${heading(escapeText(title(item)), sample ? "Fictional example opinion" : "Imported source document",
    sample ? "" : `<a class="button" href="${url}" target="_blank" rel="noopener">${icon("external")} Open PDF</a>`)}
    ${sample ? example('Example case. <a href="#extraction">View sample extraction</a> or <a href="#review">open the review example</a>.') : ""}
    ${sample ? "" : tabs([[prefix, "Original PDF", "pdf"], [prefix + "/text", "Extracted text", "text"]], active)}
    <section class="panel reader" id="reader">${active === "pdf"
      ? `<iframe title="Original opinion PDF" src="${url}"></iframe>`
      : '<p class="card">Loading text preview…</p>'}</section>`;
  if (active !== "text") return;
  try {
    const payload = sample ? { text: demoText, status: "available" } : await call(`/api/cases/${id}/text`);
    if (version !== renderVersion) return;
    const reader = document.querySelector("#reader");
    reader.innerHTML = payload.text
      ? `<p class="panel-foot">${sample ? "Fictional source text" : "Embedded PDF text preview"}${payload.status === "truncated" ? " · Truncated to 400,000 characters" : ""}</p>
         <pre class="text-preview">${escapeText(payload.text)}</pre>`
      : `<p class="card">${textState(payload.status) || "Text is unavailable."}</p>`;
  } catch {
    if (version === renderVersion) document.querySelector("#reader").textContent = "Unable to load the text preview.";
  }
}
function extractionView(mode) {
  const active = ["stage3", "history"].includes(mode) ? mode : "stage2";
  const options = [
    ["extraction", "Stage 2", "stage2"], ["extraction/stage3", "Stage 3", "stage3"],
    ["extraction/history", "Run history", "history"],
  ];
  if (report.candidateFile) {
    const revision = report.candidateFile.replace(/\.json$/, "");
    downloads.unshift([report.candidateFile, "Current candidate"],
      [revision + "-structural.json", "Current structural check"],
      [revision + "-acceptance.json", "Current acceptance check"]);
  }
  const findingStatus = {
    applied: ["Applied", "green"], confirmed: ["Confirmed", "green"], resolved: ["Resolved", "green"],
    blocked: ["Source needed", "example"], revised: ["Updated in candidate", "green"],
    review: ["Needs review", "example"],
  };
  const stage3 = card("Determination · Sample", '<p>The trial court denied the motion.</p><p class="subtle">procedural_ruling · denied</p>')
    + card("Relationship · Sample", '<p><strong>Determination → madeIn → Proceeding</strong></p><p>The denial belongs to the trial proceeding.</p>');
  const stage2 = card("Assertion · Sample", '<p>The tenant argued that the notice was delivered late.</p><p class="subtle">factual_allegation</p>')
    + card("Relationship · Sample", '<p><strong>Actor → asserts → Assertion</strong></p><p>The tenant advanced the assertion about delivery.</p>');
  const history = card("Example run history", '<p>Example run 001 · Rivera v. Northwind</p><p>Stage 2 and Stage 3 sample records are included. There are no real run records.</p>');
  content.innerHTML = heading("Extraction", "Inspect factual, procedural, and legal-analysis records by stage.")
    + example('Example output for <a href="#case/demo">Rivera v. Northwind</a>. Execution is pending architecture approval.')
    + tabs(options, active) + `<section class="grid">${active === "history" ? history : active === "stage3" ? stage3 : stage2}</section>`;
}
function validationView() {
  content.innerHTML = heading("Validation", "Inspect structural checks and independent semantic findings.")
    + example("Illustrative checks and findings. Validation services are pending architecture approval.")
    + `<section class="grid">
    ${card("Structural checks", badge("Example pass", "green") + '<p>Check that an Assertion’s relationship points to an existing Actor and that source references resolve.</p>')}
    ${card("Semantic findings", badge("Example warning", "example") + '<p>A proposed factual finding turns the tenant’s argument into a conclusion the trial court did not adopt.</p><p><a href="#review">Inspect proposed correction →</a></p>')}
    </section>`;
}
function reviewView() {
  content.innerHTML = heading("Manual review", "Compare the source with a proposed correction.")
    + example("Fictional review item. Decisions and approval are pending architecture approval.")
    + `<div class="split">
      <section class="panel card"><h2>Source passage</h2>
        <p class="subtle">Rivera v. Northwind · Page 1</p>
        <blockquote class="source">${demoText}</blockquote>
        <a href="#case/demo">Open example source text →</a>
      </section>
      <section class="panel card stack"><h2>Attribution correction</h2>
        <div><h3>Current representation · Sample error</h3><p>The trial court found that the notice was delivered late.</p></div>
        <div><h3>Proposed representation</h3><p>Keep the tenant’s allegation and the court’s denial as separate records. The court did not decide whether delivery was late.</p></div>
        <div><h3>Affected records</h3><p>Tenant Assertion, trial Determination, and the proposed link from the Determination to the delivery issue.</p></div>
      </section></div>`;
}
function registriesView(mode) {
  const active = mode === "authorities" ? mode : "rules";
  const rule = card("Notice deadline · Fictional rule", '<p>A notice deadline depends on the governing rule and the relevant date.</p><p><strong>Condition:</strong> Identify the applicable deadline.</p><p><strong>Source formulation:</strong> Example bench guide, chapter 1.</p>');
  const authority = card("Example bench guide · Fictional authority", '<p>Training fixture for inspecting how a source and its rule formulations appear in the registry.</p>');
  content.innerHTML = heading("Legal registries", "Inspect shared rules, source formulations, and authorities.")
    + example("Fictional registry entries. Canonical approvals and matching are pending architecture approval.")
    + tabs([["registries", "LegalRules", "rules"], ["registries/authorities", "LegalAuthorities", "authorities"]], active)
    + (active === "rules" ? rule : authority);
}
function settingsView() {
  content.innerHTML = heading("Settings", "View local tooling and planned API configuration.")
    + `<div class="grid">
    ${card("Local storage", badge("Available", "green") + `<p>Imported PDFs and their preview text stay on this Mac.</p><p>PDF text reader ${pdfTextEnabled ? "available" : "unavailable"}.</p>`)}
    ${card("OpenAI connection", badge("Planned", "example") + '<p>Use your existing university-funded project through the local backend. The planned credential store is macOS Keychain.</p>')}
    ${card("Models and usage", badge("Planned", "example") + '<p>Model selection, connection testing, token usage, estimated cost, and usage limits will appear here when API integration is enabled.</p>')}
    </div>`;
}
function render() {
  const version = ++renderVersion;
  const [route, arg, detail, encoded] = location.hash.slice(1).split("/");
  let record;
  if (encoded) {
    try { record = decodeURIComponent(encoded); } catch { /* A malformed deep link opens the overview. */ }
  }
  const section = route === "case" ? "library" : labels[route] ? route : "library";
  document.querySelector("#breadcrumb").innerHTML = `Workspace <span class="slash">/</span> <strong>${labels[section]}</strong>`;
  document.querySelectorAll("[data-nav]").forEach(anchor => {
    if (anchor.dataset.nav === section) anchor.setAttribute("aria-current", "page");
    else anchor.removeAttribute("aria-current");
  });
  if (route === "case") caseView(arg, detail, version, record);
  else if (section === "library") libraryView();
  else if (section === "extraction") extractionView(arg);
  else if (section === "validation") validationView();
  else if (section === "review") reviewView();
  else if (section === "registries") registriesView(arg);
  else if (section === "guidelines") guidelinesView(version);
  else settingsView();
}
picker.addEventListener("change", async () => {
  const [file] = picker.files;
  picker.value = "";
  if (!file || importing) return;
  if (!file.name.toLowerCase().endsWith(".pdf")) {
    flash("Choose a PDF file.");
    return;
  }
  if (file.size > 32 * 1024 * 1024) {
    flash("PDFs can be up to 32 MB.");
    return;
  }
  importing = true;
  render();
  try {
    const result = await call("/api/cases", {
      method: "POST", body: file,
      headers: { "Content-Type": "application/pdf", "X-Legal-IR-Import": "1", "X-Filename": encodeURIComponent(file.name) },
    });
    await loadLibrary();
    if (libraryError) throw new Error("The PDF was saved. Refresh the page to open it.");
    query = "";
    location.hash = `case/${result.id}`;
    flash(result.created ? "PDF imported." : "Opened the existing copy of this PDF.");
  } catch (error) {
    flash(error.message || "Import could not be completed.");
  } finally {
    importing = false;
    render();
  }
});
document.querySelectorAll("[data-icon]").forEach(node => { node.innerHTML = svg(node.dataset.icon); });
await loadLibrary();
render();
window.addEventListener("hashchange", () => {
  if (location.hash === "#content") {
    content.focus();
    return;
  }
  render();
  content.focus({ preventScroll: true });
  window.scrollTo(0, 0);
});
