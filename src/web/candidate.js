const nodeWidth = 180;
const nodeHeight = 56;
const spacing = 222;
const conditionSuffix = "#condition:";

const types = {
  Actor: "Person or organization", Assertion: "Assertion", CauseOfAction: "Pleaded count",
  ClaimForRelief: "Claim", Determination: "Court ruling", LegalAuthority: "Authority",
  LegalInstrument: "Legal document", LegalRule: "Legal rule", Occurrence: "Event or conduct",
  Proceeding: "Court proceeding", ReasoningStep: "Court reasoning", Remedy: "Relief",
  RuleCondition: "Rule condition",
};
const predicates = {
  addressesCondition: "addresses rule condition", allegesElementThrough: "alleges this act supplies the element",
  awardsCostsTo: "awards costs to", reviewsOrder: "identifies the order under review",
  addresses: "addresses", basedOn: "based on alleged conduct", madeIn: "decided in",
  partOfDisposition: "part of disposition", supportsConclusion: "supports the conclusion",
  usesPremise: "considers a premise",
};
const smallWords = value => String(value).replace(/([a-z])([A-Z])/g, "$1 $2").replace(/_/g, " ");
const hasValue = value => value !== null && value !== undefined && value !== "";
const brief = (value, limit = 45) => value.length <= limit ? value : value.slice(0, limit - 1).trimEnd() + "…";
const typeName = node => types[node.type] || smallWords(node.type);
const edgeName = edge => predicates[edge.predicate] || smallWords(edge.predicate);
const recordName = node => node.displayLabel || node.name || node.label || node.description
  || node.proposition || node.key || typeName(node);

export function candidateGraph(artifact, registryNodes = []) {
  const records = [...artifact.nodes, ...registryNodes];
  const conditions = records.flatMap(node => (node.conditions || []).map(condition => ({
    ...condition, id: node.id + conditionSuffix + condition.key, type: "RuleCondition", ruleId: node.id,
  })));
  const nodes = [...records, ...conditions];
  const byId = new Map(nodes.map(node => [node.id, node]));
  const members = conditions.map(condition => ({
    id: condition.id + "/membership", source: condition.ruleId, target: condition.id,
    predicate: "has condition", membership: true,
  }));
  const edges = [...artifact.edges, ...members];
  const incident = new Map(nodes.map(node => [node.id, []]));
  for (const edge of edges) {
    if (!byId.has(edge.source) || !byId.has(edge.target)) {
      throw new Error("A candidate relationship has an endpoint that is unavailable in this revision.");
    }
    incident.get(edge.source).push(edge);
    if (edge.target !== edge.source) incident.get(edge.target).push(edge);
  }
  const branches = new Set(artifact.edges.filter(edge => edge.predicate === "partOfDisposition").map(edge => edge.source));
  const dispositions = new Set(["affirmed", "reversed", "vacated", "remanded", "dismissed", "granted", "denied"]);
  const hasRoles = artifact.nodes.some(node => node.dispositionRole);
  const outcomes = artifact.nodes.filter(node => hasRoles
    ? node.dispositionRole === "overall" || node.dispositionRole === "component"
    : branches.has(node.id) || node.determinationTypes?.includes("appellate_disposition") && dispositions.has(node.outcome));
  outcomes.sort((a, b) => ({reversed: 0, affirmed: 1}[a.outcome] ?? 2)
    - ({reversed: 0, affirmed: 1}[b.outcome] ?? 2));
  const claims = artifact.nodes.filter(node => node.type === "ClaimForRelief");
  return {nodes, byId, edges, incident, outcomes, claims, conditions};
}

function neighborhood(graph, focus, depth) {
  const seen = new Set([focus]);
  const rings = [[focus]];
  for (let rank = 0; rank < depth && rings[rank].length; rank++) {
    const next = [];
    for (const id of rings[rank]) {
      for (const edge of graph.incident.get(id)) {
        const other = edge.source === id ? edge.target : edge.source;
        if (seen.has(other)) continue;
        seen.add(other);
        next.push(other);
      }
    }
    rings.push(next);
  }
  return {rings, ids: seen};
}

function focusedLayout(rings) {
  const positions = new Map([[rings[0][0], [0, 0]]]);
  let previousRadius = 0;
  for (const ring of rings.slice(1)) {
    const radius = Math.max(previousRadius + 190, ring.length * spacing / 6.28);
    ring.forEach((id, index) => {
      const angle = index * Math.PI * 2 / ring.length - Math.PI / 2;
      positions.set(id, [radius * Math.cos(angle), radius * .72 * Math.sin(angle)]);
    });
    previousRadius = radius;
  }
  return positions;
}

function fullLayout(graph) {
  const nodes = [...graph.nodes].sort((a, b) => a.type.localeCompare(b.type) || recordName(a).localeCompare(recordName(b)));
  const columns = Math.max(1, Math.ceil(Math.sqrt(nodes.length * .62)));
  return new Map(nodes.map((node, i) => [node.id, [i % columns * spacing, Math.floor(i / columns) * 108]]));
}

function graphBounds(positions) {
  const points = [...positions.values()];
  if (!points.length) return [-160, -100, 320, 200];
  const x = points.map(point => point[0]);
  const y = points.map(point => point[1]);
  const left = Math.min(...x) - 115;
  const top = Math.min(...y) - 55;
  return [left, top, Math.max(...x) + 115 - left, Math.max(...y) + 55 - top];
}

function labelLines(name) {
  const words = brief(name, 53).split(/\s+/);
  const first = [];
  while (words.length && [...first, words[0]].join(" ").length <= 26) first.push(words.shift());
  if (!first.length) first.push(brief(words.shift(), 26));
  return [first.join(" "), words.length ? brief(words.join(" "), 26) : ""];
}

function connection(edge, positions, offset) {
  const [sx, sy] = positions.get(edge.source);
  const [tx, ty] = positions.get(edge.target);
  if (edge.source === edge.target) {
    return {path: `M ${sx + 38} ${sy - 28} C ${sx + 85} ${sy - 105}, ${sx - 85} ${sy - 105}, ${sx - 38} ${sy - 28}`,
      labelX: sx, labelY: sy - 82};
  }
  const dx = tx - sx, dy = ty - sy;
  const length = Math.hypot(dx, dy) || 1;
  const cx = (sx + tx) / 2 - dy / length * offset;
  const cy = (sy + ty) / 2 + dx / length * offset;
  const border = (x, y) => 1 / Math.max(Math.abs(x) / (nodeWidth / 2 + 2), Math.abs(y) / (nodeHeight / 2 + 2));
  const start = border(cx - sx, cy - sy);
  const end = border(cx - tx, cy - ty);
  const ax = sx + (cx - sx) * start, ay = sy + (cy - sy) * start;
  const bx = tx + (cx - tx) * end, by = ty + (cy - ty) * end;
  return {path: `M ${ax} ${ay} Q ${cx} ${cy} ${bx} ${by}`,
    labelX: (ax + 2 * cx + bx) / 4, labelY: (ay + 2 * cy + by) / 4 - 5};
}

function graphMarkup(graph, positions, edges, state, esc) {
  const pairs = new Map();
  for (const edge of edges) {
    const key = JSON.stringify([edge.source, edge.target].sort());
    if (!pairs.has(key)) pairs.set(key, []);
    pairs.get(key).push(edge);
  }
  const edgeMarkup = [...pairs.values()].flatMap(group => group.map((edge, i) => {
    const offset = (i - (group.length - 1) / 2) * 48 * (edge.source <= edge.target ? 1 : -1);
    const {path, labelX, labelY} = connection(edge, positions, offset);
    const name = edgeName(edge);
    const title = `${recordName(graph.byId.get(edge.source))} → ${name} → ${recordName(graph.byId.get(edge.target))}`;
    return `<g class="graph-edge${edge.membership ? " membership" : ""}" data-edge="${esc(edge.id)}"
      tabindex="0" role="button" aria-label="${esc(title)}">
      <title>${esc(title)}</title><path class="edge-line" d="${path}" marker-end="url(#candidate-arrow)"/>
      <path class="edge-hit" d="${path}"/>
      <text class="edge-label" x="${labelX}" y="${labelY}" text-anchor="middle">${esc(brief(name, 31))}</text></g>`;
  })).join("");
  const nodeMarkup = [...positions.entries()].map(([id, [x, y]]) => {
    const node = graph.byId.get(id);
    const name = recordName(node);
    const [line, second] = labelLines(name);
    return `<g class="graph-node" data-node="${esc(id)}" data-type="${esc(node.type)}"
      transform="translate(${x} ${y})" tabindex="0" role="button" aria-label="${esc(typeName(node) + " · " + name)}">
      <title>${esc(name)}</title><rect x="-90" y="-28" width="180" height="56" rx="8"/>
      <text class="node-type" x="-80" y="-11">${esc(typeName(node))}</text>
      <text class="node-label" x="-80" y="${second ? 5 : 12}">${esc(line)}</text>
      ${second ? `<text class="node-label" x="-80" y="20">${esc(second)}</text>` : ""}</g>`;
  }).join("");
  return `<svg class="candidate-graph ${state.mode === "full" ? "whole-graph" : ""}" aria-label="Candidate relationship map"
    xmlns="http://www.w3.org/2000/svg" viewBox="${state.box.join(" ")}">
    <defs><marker id="candidate-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6"
      orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z"/></marker></defs>
    <g>${edgeMarkup}</g><g>${nodeMarkup}</g></svg>`;
}

function simpleValue(value, esc) {
  if (Array.isArray(value) && value.every(item => typeof item !== "object")) return esc(value.join(", "));
  if (typeof value === "object") return `<code>${esc(JSON.stringify(value))}</code>`;
  return esc(String(value));
}

export async function mountCandidate(host, caseKey, esc, requestedRecord, revisions) {
  const base = `/api/cases/${caseKey}`;
  const options = revisions?.length ? revisions : [
    {file: "candidate-reviewed.json", label: "Source-reviewed candidate"},
    {file: "candidate.json", label: "Initial candidate"},
  ];
  const state = {view: "map", mode: "focus", group: "outcomes", depth: 1, file: options[0].file};
  let artifact, graph, raw, full, sourceById, edgeById, svg, selection, focus, positions, displayed, fitBox, revisionDigest;
  let loadCount = 0;
  host.innerHTML = `
    <div class="panel candidate-shell">
      <div class="panel-head candidate-head">
        <div><h2>Candidate IR</h2><p data-summary class="subtle" role="status"></p></div>
        <label>Revision <select data-revision>${options.map(option =>
          `<option value="${esc(option.file)}">${esc(option.label)}</option>`).join("")}</select></label>
      </div>
      <div class="candidate-nav">
        <div data-view-buttons aria-label="Candidate views">
          <button type="button" class="button" data-view="map">Map</button>
          <button type="button" class="button" data-view="records">Records</button>
          <button type="button" class="button" data-view="json">Raw JSON</button>
        </div>
        <div class="candidate-downloads"><a class="button" data-download href="${base}/pilot/${state.file}">Download JSON</a>
          <button type="button" class="button" data-export disabled>Export to Neo4j</button></div>
      </div>
      <div data-candidate-body><p class="card">Loading candidate…</p></div>
    </div>`;
  const body = host.querySelector("[data-candidate-body]");
  const selectedRevision = host.querySelector("[data-revision]");
  const exportButton = host.querySelector("[data-export]");
  const pdf = base + "/pdf";

  async function load() {
    const loadNumber = ++loadCount;
    body.innerHTML = '<p class="card" role="status">Loading candidate…</p>';
    artifact = null;
    exportButton.disabled = true;
    try {
      const response = await fetch(`${base}/pilot/${state.file}`);
      if (!response.ok) throw new Error("This candidate revision is unavailable.");
      const bytes = await response.arrayBuffer();
      const revisionText = new TextDecoder().decode(bytes);
      const hash = await crypto.subtle.digest("SHA-256", bytes);
      const exactDigest = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join("");
      if (loadNumber !== loadCount || !host.isConnected) return;
      const revision = JSON.parse(revisionText);
      let registryNodes = [];
      if (revision.edges.some(edge => [edge.source, edge.target].some(id => /^(rule|authority):/.test(id)))) {
        const registries = await fetch(`${base}/pilot/${state.file}/registry-endpoints?digest=${exactDigest}`);
        const data = await registries.json();
        if (!registries.ok) throw new Error(data.error);
        registryNodes = data.nodes;
      }
      if (loadNumber !== loadCount || !host.isConnected) return;
      const revisionGraph = candidateGraph(revision, registryNodes);
      revisionDigest = exactDigest;
      raw = revisionText;
      graph = revisionGraph;
      artifact = revision;
      full = null;
      sourceById = new Map(artifact.sourceReferences.map(reference => [reference.id, reference]));
      edgeById = new Map(graph.edges.map(edge => [edge.id, edge]));
      const requestedNode = graph.byId.has(requestedRecord) ? requestedRecord : edgeById.get(requestedRecord)?.source;
      focus = requestedNode || (graph.outcomes[0] || graph.claims[0] || graph.nodes[0])?.id;
      selection = requestedNode ? requestedRecord : focus;
      requestedRecord = undefined;
      state.depth = 1;
      host.querySelector("[data-summary]").textContent = `${artifact.nodes.length} records · ${artifact.edges.length} relationships · ${graph.conditions.length} rule conditions`;
      draw();
    } catch (error) {
      if (loadNumber !== loadCount || !host.isConnected) return;
      body.textContent = error.message;
      host.querySelector("[data-summary]").textContent = "";
    }
  }

  function draw() {
    for (const button of host.querySelectorAll("[data-view]")) {
      button.setAttribute("aria-pressed", String(button.dataset.view === state.view));
    }
    if (state.view === "json") {
      body.innerHTML = `<div class="card"><details><summary>Revision and storage</summary>
        <p>Artifact <code>${esc(artifact.artifactId)}</code></p>
        <p>Local file <code>.local-data/pilots/${caseKey}/${state.file}</code></p>
        <p>Registry versions</p><pre class="candidate-raw">${esc(JSON.stringify(artifact.registryPins, null, 2))}</pre>
        </details></div><pre class="candidate-raw">${esc(raw)}</pre>`;
      return;
    }
    if (state.view === "records") {
      body.innerHTML = `<div class="candidate-records card">
        <label>Search records or relationships <input type="search" data-record-search placeholder="Name, ID, type, or predicate"></label>
        <div data-results></div><aside data-inspector class="candidate-inspector"></aside></div>`;
      const search = body.querySelector("[data-record-search]");
      const results = body.querySelector("[data-results]");
      const searchRecords = () => {
        const term = search.value.trim().toLowerCase();
        const rows = graph.nodes.filter(node => `${recordName(node)} ${typeName(node)} ${node.id}`.toLowerCase().includes(term))
          .map(node => [node.id, typeName(node), recordName(node)]);
        if (term) {
          for (const edge of artifact.edges) {
            const phrase = `${edgeName(edge)} ${edge.predicate} ${edge.id}`;
            if (!phrase.toLowerCase().includes(term)) continue;
            rows.push([edge.id, edgeName(edge), `${recordName(graph.byId.get(edge.source))} → ${recordName(graph.byId.get(edge.target))}`]);
          }
        }
        results.innerHTML = recordButtons(rows, "No records match.");
      };
      search.addEventListener("input", searchRecords);
      searchRecords();
      updateInspector();
      return;
    }
    body.innerHTML = `<div class="candidate-mapbar">
      <div aria-label="Map extent"><button type="button" class="button" data-mode="focus">Focused view</button>
        <button type="button" class="button" data-mode="full">Full case</button></div>
      <label>Find a record <input type="search" data-map-search placeholder="Name, ID, or type"></label>
    </div>
    <div class="candidate-map-search" data-map-results hidden></div>
    <div class="candidate-grid">
      <div class="candidate-lens"><div class="candidate-lens-tabs">
        <button type="button" data-group="outcomes">Outcomes</button><button type="button" data-group="claims">Claims</button>
      </div><div data-lens></div></div>
      <div class="graph-space">
        <div class="graph-controls">
          <button type="button" class="button" data-zoom=".75" aria-label="Zoom in">+</button>
          <button type="button" class="button" data-zoom="1.33" aria-label="Zoom out">−</button>
          <button type="button" class="button" data-fit>Fit</button>
          <button type="button" class="button" data-depth>Show one more step</button>
        </div>
        <div data-graph></div><p data-map-description class="subtle graph-caption"></p>
      </div>
      <aside data-inspector class="candidate-inspector"></aside>
    </div>`;
    const mapSearch = body.querySelector("[data-map-search]");
    const searchResults = body.querySelector("[data-map-results]");
    mapSearch.addEventListener("input", () => {
      const value = mapSearch.value.trim().toLowerCase();
      searchResults.hidden = !value;
      if (!value) return;
      searchResults.innerHTML = recordButtons(graph.nodes.filter(node => (
        `${recordName(node)} ${typeName(node)} ${node.id}`.toLowerCase().includes(value)
      )).slice(0, 12).map(node => [node.id, typeName(node), recordName(node)]), "No records match.", true);
    });
    mapSearch.addEventListener("keydown", event => {
      if (event.key === "Escape") {
        mapSearch.value = "";
        searchResults.hidden = true;
      }
      if (event.key === "Enter") searchResults.querySelector("button")?.click();
    });
    updateLens();
    drawMap();
  }

  function recordButtons(rows, empty, focusOnPick = false) {
    return rows.map(([id, kind, name]) => `<button type="button" class="candidate-record"
      data-pick="${esc(id)}"${focusOnPick ? " data-center" : ""}><small>${esc(kind)}</small><span>${esc(name)}</span></button>`).join("")
      || `<p class="subtle">${empty}</p>`;
  }

  function updateLens() {
    for (const button of body.querySelectorAll("[data-group]")) {
      button.setAttribute("aria-pressed", String(button.dataset.group === state.group));
    }
    body.querySelector("[data-lens]").innerHTML = recordButtons(graph[state.group].map(node => [
      node.id, node.outcome ? smallWords(node.outcome) : typeName(node), recordName(node),
    ]), state.group === "outcomes" ? "No individual disposition branches in this revision." : "No claims in this revision.", true);
  }

  function drawMap() {
    for (const button of body.querySelectorAll("[data-mode]")) {
      button.setAttribute("aria-pressed", String(button.dataset.mode === state.mode));
    }
    const nearby = focus ? neighborhood(graph, focus, state.depth) : {rings: [], ids: new Set()};
    if (state.mode === "full") {
      full ??= fullLayout(graph);
      positions = full;
      displayed = graph.edges;
    } else {
      positions = nearby.rings.length ? focusedLayout(nearby.rings) : new Map();
      displayed = graph.edges.filter(edge => nearby.ids.has(edge.source) && nearby.ids.has(edge.target));
    }
    fitBox = graphBounds(positions);
    state.box = [...fitBox];
    const target = body.querySelector("[data-graph]");
    target.innerHTML = positions.size ? graphMarkup(graph, positions, displayed, state, esc)
      : '<p class="card">There are no records in this candidate.</p>';
    svg = target.querySelector("svg");
    const more = body.querySelector("[data-depth]");
    more.hidden = state.mode === "full";
    more.disabled = !focus || !nearby.rings.at(-1)?.length || nearby.ids.size === graph.nodes.length;
    body.querySelector("[data-map-description]").textContent = state.mode === "full"
      ? "Full case · All relationships shown. Dashed lines show conditions within rules."
      : `${positions.size} records in view · Select a record or arrow for details.`;
    if (svg) enablePan();
    updateInspector();
  }

  function changeBox(box) {
    state.box = box;
    svg?.setAttribute("viewBox", box.join(" "));
  }

  function zoom(factor, x = .5, y = .5) {
    const [left, top, width, height] = state.box;
    const nextWidth = width * factor;
    if (nextWidth < 165 || nextWidth > fitBox[2] * 5) return;
    changeBox([left + (width - nextWidth) * x, top + (height - height * factor) * y, nextWidth, height * factor]);
  }

  function enablePan() {
    let drag;
    let moved = false;
    svg.addEventListener("pointerdown", event => {
      if (event.button !== 0) return;
      const matrix = svg.getScreenCTM();
      if (!matrix) return;
      drag = {x: event.clientX, y: event.clientY, box: [...state.box], scale: matrix.a};
      moved = false;
    });
    svg.addEventListener("pointermove", event => {
      if (!drag) return;
      const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
      if (!moved && Math.hypot(dx, dy) < 5) return;
      if (!moved) svg.setPointerCapture(event.pointerId);
      moved = true;
      changeBox([drag.box[0] - dx / drag.scale, drag.box[1] - dy / drag.scale, ...drag.box.slice(2)]);
    });
    for (const name of ["pointerup", "pointercancel", "pointerleave"]) {
      svg.addEventListener(name, () => { drag = null; });
    }
    svg.addEventListener("click", event => {
      if (moved) {
        event.stopPropagation();
        moved = false;
      }
    }, true);
    svg.addEventListener("wheel", event => {
      if (!event.ctrlKey && !event.metaKey) return;
      event.preventDefault();
      const matrix = svg.getScreenCTM();
      if (!matrix) return;
      const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
      zoom(event.deltaY < 0 ? .87 : 1.15, (point.x - state.box[0]) / state.box[2], (point.y - state.box[1]) / state.box[3]);
    }, {passive: false});
  }

  function sourceMarkup(entries = []) {
    return entries.map(entry => {
      const reference = sourceById.get(entry.sourceRefId);
      if (!reference) return "";
      const pages = reference.status === "resolved" ? artifact.source.pages.filter(page =>
        page.start < reference.end && page.end > reference.start
      ) : [];
      return `<div class="candidate-evidence"><blockquote class="source">${esc(reference.quote.replace(/\s+/g, " ").trim())}</blockquote>
        <p class="subtle">${entry.sourceSupport ? esc(smallWords(entry.sourceSupport)) : ""}
          ${pages.map(page => `<a href="${pdf}#page=${Number(page.physicalPage)}" target="_blank" rel="noopener">PDF page ${Number(page.physicalPage)}</a>`).join(" ")}
          ${pages.length ? "" : "· Page location unavailable"}</p></div>`;
    }).join("") || '<p class="subtle">No source passage is attached to this record.</p>';
  }

  function updateInspector() {
    const inspector = body.querySelector("[data-inspector]");
    if (!inspector) return;
    const node = graph.byId.get(selection);
    const edge = edgeById.get(selection);
    if (!node && !edge) {
      inspector.innerHTML = '<p class="subtle">Select a record or arrow to see its details.</p>';
      return;
    }
    const record = node || edge;
    const title = node ? recordName(node) : edgeName(edge);
    const details = Object.entries(node || edge.qualifiers || {}).filter(([key, value]) =>
      !["id", "type", "provenance", "conditions", "displayLabel"].includes(key) && hasValue(value));
    const adjacent = node ? graph.incident.get(node.id) : [edge];
    inspector.innerHTML = `<p class="subtle">${node ? esc(typeName(node)) : edge.membership ? "Rule structure" : "Relationship"}</p>
      <h3>${esc(title)}</h3>
      ${edge ? `<p>${esc(recordName(graph.byId.get(edge.source)))} → ${esc(recordName(graph.byId.get(edge.target)))}</p>` : ""}
      <div class="inspector-actions">
        ${state.view !== "map" || state.mode === "focus" && node && focus !== node.id
          ? '<button class="button" type="button" data-show-selection>Center in map</button>' : ""}
      </div>
      <details open><summary>Source evidence</summary>${sourceMarkup(record.provenance)}</details>
      <details><summary>${node ? "Properties" : "Predicate and qualifiers"}</summary>
        <dl><dt>ID</dt><dd><code>${esc(record.id)}</code></dd>
        ${edge ? `<dt>Predicate</dt><dd><code>${esc(edge.predicate)}</code></dd>` : ""}
        ${details.map(([key, value]) => `<dt>${esc(smallWords(key))}</dt><dd>${simpleValue(value, esc)}</dd>`).join("")}</dl></details>
      ${node && adjacent.length ? `<details><summary>Connections (${adjacent.length})</summary>
      ${recordButtons(adjacent.map(connection => [connection.id, edgeName(connection),
        recordName(graph.byId.get(connection.source === node.id ? connection.target : connection.source))]), "")}</details>` : ""}`;
    const neighbors = new Set(node ? [node.id] : []);
    const highlighted = new Set(adjacent.map(connection => connection.id));
    for (const connection of adjacent) {
      neighbors.add(connection.source);
      neighbors.add(connection.target);
    }
    if (state.view !== "map") return;
    for (const element of body.querySelectorAll("[data-node], [data-edge]")) {
      const id = element.dataset.node || element.dataset.edge;
      const connected = element.dataset.node ? neighbors.has(id) : highlighted.has(id);
      element.classList.toggle("selected", id === selection);
      element.classList.toggle("related", connected);
    }
  }

  function pick(id, center = false) {
    selection = id;
    if (state.view !== "map") {
      updateInspector();
      return;
    }
    const record = graph.byId.get(id);
    const edge = edgeById.get(id);
    if (state.mode === "focus" && (center || record && !positions.has(id) || edge && !displayed.includes(edge))) {
      focus = record?.id || edge?.source;
      state.depth = 1;
      drawMap();
    } else {
      if (state.mode === "full" && center && record && svg) {
        const [x, y] = positions.get(id);
        const [left, top, width, height] = state.box;
        if (x < left || x > left + width || y < top || y > top + height) {
          changeBox([x - width / 2, y - height / 2, width, height]);
        }
      }
      updateInspector();
    }
    const results = body.querySelector("[data-map-results]");
    if (results) results.hidden = true;
  }

  selectedRevision.addEventListener("change", () => {
    state.file = selectedRevision.value;
    host.querySelector("[data-download]").href = `${base}/pilot/${state.file}`;
    load();
  });
  exportButton.addEventListener("click", async () => {
    const file = state.file;
    const digest = revisionDigest;
    const summary = host.querySelector("[data-summary]");
    exportButton.disabled = true;
    exportButton.textContent = "Preparing export…";
    try {
      const response = await fetch(`${base}/pilot/${file}/neo4j?digest=${digest}`);
      if (!response.ok) throw new Error((await response.json()).error || "Neo4j export failed.");
      const address = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = address;
      link.download = response.headers.get("Content-Disposition")?.match(/filename="([^"]+)"/)?.[1] || "legal-ir-neo4j.zip";
      link.click();
      setTimeout(() => URL.revokeObjectURL(address), 2000);
    } catch (error) {
      if (state.file === file) summary.textContent = error.message;
    } finally {
      exportButton.textContent = "Export to Neo4j";
      if (artifact) exportButton.disabled = false;
    }
  });
  body.addEventListener("keydown", event => {
    const element = event.target.closest("[data-node], [data-edge]");
    if (element && ["Enter", " "].includes(event.key)) {
      event.preventDefault();
      pick(element.dataset.node || element.dataset.edge);
    }
  });
  host.addEventListener("click", event => {
    if (!artifact) return;
    const target = event.target.closest("button, [data-node], [data-edge]");
    if (!target) return;
    if (target.dataset.view) {
      state.view = target.dataset.view;
      draw();
    } else if (target.dataset.mode) {
      state.mode = target.dataset.mode;
      if (state.mode === "focus") focus = graph.byId.has(selection) ? selection : edgeById.get(selection)?.source || focus;
      drawMap();
    } else if (target.dataset.group) {
      state.group = target.dataset.group;
      updateLens();
    } else if (target.dataset.pick) {
      pick(target.dataset.pick, target.hasAttribute("data-center"));
    } else if (target.dataset.node || target.dataset.edge) {
      pick(target.dataset.node || target.dataset.edge);
    } else if (target.dataset.zoom) {
      zoom(Number(target.dataset.zoom));
    } else if (target.hasAttribute("data-fit")) {
      changeBox([...fitBox]);
    } else if (target.hasAttribute("data-depth")) {
      state.depth++;
      drawMap();
    } else if (target.hasAttribute("data-show-selection")) {
      focus = graph.byId.has(selection) ? selection : edgeById.get(selection)?.source;
      state.view = "map";
      state.mode = "focus";
      state.depth = 1;
      draw();
    }
  });
  await load();
}
