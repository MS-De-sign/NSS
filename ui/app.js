(() => {
  "use strict";

  const isEnglish = new URLSearchParams(location.search).get("language") === "english";
  const locale = isEnglish ? "en-US" : "de-DE";
  const labels = {
    "Neuron oder Verbindung suchen …": "Search neurons or connections …",
    "Ansicht zurücksetzen": "Reset view",
    "Aktualisieren": "Refresh",
    "DEIN WISSENSRAUM": "YOUR KNOWLEDGE SPACE",
    "Verbindungen,": "Connections",
    "die denken.": "that think.",
    "Jeder Lichtpunkt ist ein gespeichertes Konzept. Jede Linie zeigt eine echte Verbindung in deinem NSS.": "Each point of light is a stored concept. Each line shows a connection in your NSS.",
    "Neuronen": "Neurons",
    "Verbindungen": "Connections",
    "Bereiche": "Categories",
    "Alle zeigen": "Show all",
    "Alle ausblenden": "Hide all",
    "Alle Bereiche zeigen": "Show all categories",
    "Alle Bereiche ausblenden": "Hide all categories",
    "Mindeststärke": "Minimum strength",
    "Alle": "All",
    "Sehr stark": "Very strong",
    "Ziehen zum Drehen": "Drag to rotate",
    "Scrollen zum Zoomen (bis 25×)": "Scroll to zoom (up to 25×)",
    "Interaktive 3D-Neuronenansicht": "Interactive 3D neuron view",
    "Visualisierungsmodus": "Visualization mode",
    "Gesamtnetz": "Full network",
    "Letzte Anfrage": "Last query",
    "Noch keine Anfrage": "No queries yet",
    "NSS wartet auf eine Gedächtnisabfrage.": "NSS is waiting for a query.",
    "Noch keine Neuronen": "No neurons yet",
    "Speichere Wissen im Hauptchat über NSS. Neue Verbindungen erscheinen nach dem Aktualisieren hier.": "Save knowledge to NSS, then refresh to see new connections here.",
    "BEREIT": "READY",
    "wird geladen": "loading",
    "Vergrößern": "Zoom in",
    "Vergrößern (bis 25×)": "Zoom in (up to 25×)",
    "Verkleinern": "Zoom out",
    "Zentrieren": "Center",
    "AUSGEWÄHLTES NEURON": "SELECTED NEURON",
    "Entdecken": "Explore",
    "Auswahl schließen": "Close selection",
    "Wähle ein Neuron im Raum aus, um seine Beziehungen und Aktivität zu sehen.": "Select a neuron to see its connections and activity.",
    "Unbekannt": "Unknown",
    "AKTIV": "ACTIVE",
    "Live-Aktivierung": "Live activation",
    "Live-Wiedergabe": "Live replay",
    "Fehler": "Error",
    "Anfrage fehlgeschlagen": "Query failed",
    "NSS-Aktivität konnte nicht geladen werden:": "Could not load NSS activity:",
    "NSS-Graph konnte nicht geladen werden:": "Could not load the NSS graph:",
    "Verbindung nicht möglich": "Unable to connect",
    "Der lokale NSS-Server konnte die Graphdaten nicht laden": "The local NSS server could not load the graph",
    "aktualisiert": "updated",
    "Anzahl je Subjekt": "Count per subject",
    "Stärke": "Strength",
    "Anteil: überwiegend": "Proportion: predominantly",
    "Wirkungsbezug: unmittelbar": "Effect: direct",
    "Einschränkung": "Condition",
    "Häufigkeit": "Frequency",
    "Umfang Subjekt": "Subject quantity",
    "Umfang Objekt": "Object quantity",
    "Zugriffe": "Accesses",
    "Stärkste Verbindungen": "Strongest connections",
    "Dieses Neuron hat noch keine Verbindungen.": "This neuron has no connections yet.",
    "Quelle": "Source"
  };
  const qualifiers = {
    strong: "stark", weak: "schwach", barely: "kaum", often: "häufig",
    particularly_often: "besonders häufig", rarely: "selten", sometimes: "manchmal",
    many: "viele", some: "einige", few: "wenige"
  };
  const qualifier = value => isEnglish ? String(value).replaceAll("_", " ") : (qualifiers[value] ?? value);
  const t = label => isEnglish ? (labels[label] ?? label) : label;

  // Translate only the initial interface, before loading any stored graph data.
  if (isEnglish) {
    document.documentElement.lang = "en";
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      const label = node.data.trim();
      if (Object.hasOwn(labels, label)) node.data = node.data.replace(label, t(label));
    }
    for (const attr of ["aria-label", "title", "placeholder"]) {
      document.querySelectorAll(`[${attr}]`).forEach(el => el.setAttribute(attr, t(el.getAttribute(attr))));
    }
  }

  const canvas = document.querySelector("#graphCanvas");
  const stage = document.querySelector("#stage");
  const ctx = canvas.getContext("2d", { alpha: false });
  const palette = ["#57e6ff", "#9c7cff", "#ff6ac7", "#75edbd", "#ffbc6b", "#6f92ff", "#f17887", "#a5f06b"];
  const els = Object.fromEntries([...document.querySelectorAll("[id]")].map(el => [el.id, el]));
  const MIN_ZOOM = .25;
  const MAX_ZOOM = 25;

  const state = {
    graph: { nodes: [], edges: [], meta: {} },
    visibleNodes: [], visibleEdges: [],
    nodeMap: new Map(), screenNodes: [], typeColors: new Map(), enabledTypes: new Set(),
    yaw: -0.42, pitch: 0.16, zoom: 1, panX: 0, panY: 0,
    dragging: false, moved: false, lastX: 0, lastY: 0,
    hovered: null, selected: null, search: "", minStrength: 0,
    width: 0, height: 0, dpr: 1, time: 0, lastFrame: performance.now(),
    loadError: null, mode: "graph", activity: { current: null, latest: null },
    traceNodes: new Map(), traceEdges: new Map(),
    liveReplayRunId: null, liveReplayStarted: 0,
  };

  const hash = text => {
    let h = 2166136261;
    for (const char of String(text)) h = Math.imul(h ^ char.charCodeAt(0), 16777619);
    return (h >>> 0) / 4294967295;
  };
  const clamp = (value, low, high) => Math.max(low, Math.min(high, value));
  const escapeHtml = value => String(value).replace(/[&<>'"]/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[char]));
  const typeLabel = type => type ? type.charAt(0).toUpperCase() + type.slice(1) : t("Unbekannt");

  function activityRun() {
    if (state.mode === "last") return state.activity.latest;
    if (state.mode === "live") return state.activity.current?.status === "running"
      ? state.activity.current
      : state.activity.latest || state.activity.current;
    return null;
  }

  function activityEvents(run = activityRun()) {
    return Array.isArray(run?.events) ? run.events : [];
  }

  function activitySets(run = activityRun()) {
    const nodeIds = new Set(), edgeIds = new Set();
    if (run?.rootNodeId) nodeIds.add(Number(run.rootNodeId));
    activityEvents(run).forEach(event => {
      [event.root_node_id, event.from_node_id, event.node_id,
       event.source_node_id, event.target_node_id].forEach(id => {
        if (id != null) nodeIds.add(Number(id));
      });
      if (event.edge_id != null) edgeIds.add(Number(event.edge_id));
    });
    return { nodeIds, edgeIds };
  }

  function updateActivityBanner() {
    const run = activityRun();
    const activityMode = state.mode !== "graph";
    els.activityBanner.hidden = !activityMode;
    document.querySelectorAll(".activity-mode").forEach(button => {
      const active = button.dataset.mode === state.mode;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
    const running = state.activity.current?.status === "running";
    els.connectionLabel.textContent = t(running ? "AKTIV" : "BEREIT");
    els.activityBanner.classList.toggle("running", run?.status === "running");
    els.activityBanner.classList.toggle("error", run?.status === "error");
    if (!activityMode) return;
    if (!run) {
      els.activityTitle.textContent = t("Noch keine Anfrage");
      els.activityMeta.textContent = t("NSS wartet auf eine Gedächtnisabfrage.");
      return;
    }
    const summary = run.summary || {};
    const prefix = state.mode === "last" ? t("Letzte Anfrage") :
      run.status === "running" ? t("Live-Aktivierung") : t("Live-Wiedergabe");
    els.activityTitle.textContent = `${prefix}: ${run.query || run.tool}`;
    if (run.status === "error") {
      els.activityMeta.textContent = `${t("Fehler")}: ${run.error || t("Anfrage fehlgeschlagen")}`;
    } else {
      const evaluated = summary.evaluatedEdges ?? activityEvents(run).filter(event => event.kind === "edge").length;
      const accepted = summary.acceptedNodes ?? activityEvents(run).filter(event => event.accepted).length;
      els.activityMeta.textContent = isEnglish
        ? `Paths checked: ${evaluated} · Nodes activated: ${accepted}${summary.truncated ? " · Trace limited" : ""}`
        : `${evaluated} Bahnen geprüft · ${accepted} Knoten aktiviert${summary.truncated ? " · Spur begrenzt" : ""}`;
    }
  }

  async function loadActivity() {
    try {
      const knownLatest = encodeURIComponent(state.activity.latest?.runId || "");
      const response = await fetch(`/api/activity?latest=${knownLatest}`, { cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const activity = await response.json();
      const latest = activity.latestUnchanged ? state.activity.latest : activity.latest;
      activity.latest = latest;
      const run = activity.current?.status === "running" ? activity.current : latest || activity.current;
      if (run?.runId && run.runId !== state.liveReplayRunId) {
        state.liveReplayRunId = run.runId;
        state.liveReplayStarted = performance.now();
      }
      state.activity = activity;
      if (state.mode !== "graph") { filterGraph(); updateStats(); }
      updateActivityBanner();
    } catch (error) {
      console.error(t("NSS-Aktivität konnte nicht geladen werden:"), error);
    }
  }

  function setActivityMode(mode) {
    state.mode = mode;
    if (mode === "live") state.liveReplayStarted = performance.now();
    filterGraph(); updateStats(); updateActivityBanner();
  }

  function rebuildTraceState(now) {
    state.traceNodes = new Map();
    state.traceEdges = new Map();
    const run = activityRun();
    if (!run) return;
    const rootId = Number(run.rootNodeId || activityEvents(run).find(event => event.kind === "start")?.root_node_id);
    if (rootId) state.traceNodes.set(rootId, { root: true, accepted: true, score: 1, sequence: 0 });
    const edgeEvents = activityEvents(run).filter(event => event.kind === "edge");
    let visibleCount = edgeEvents.length;
    if (state.mode === "live" && run.status !== "running") {
      visibleCount = Math.min(edgeEvents.length, Math.max(0, Math.floor((now - state.liveReplayStarted) / 115) + 1));
    }
    edgeEvents.slice(0, visibleCount).forEach(event => {
      const edgeId = Number(event.edge_id), nodeId = Number(event.node_id);
      const priorEdge = state.traceEdges.get(edgeId);
      const eventAccepted = event.selected == null ? event.accepted : event.selected;
      state.traceEdges.set(edgeId, {
        ...event,
        accepted: Boolean(eventAccepted || priorEdge?.accepted),
        score: Math.max(Number(event.score || 0), Number(priorEdge?.score || 0)),
      });
      const priorNode = state.traceNodes.get(nodeId);
      state.traceNodes.set(nodeId, {
        ...event,
        accepted: Boolean(eventAccepted || priorNode?.accepted),
        score: Math.max(Number(event.score || 0), Number(priorNode?.score || 0)),
      });
      const fromId = Number(event.from_node_id);
      if (fromId && !state.traceNodes.has(fromId)) {
        state.traceNodes.set(fromId, { accepted: true, score: 0, sequence: event.sequence });
      }
    });
  }

  function assignPositions(nodes) {
    const types = [...new Set(nodes.map(node => node.type))];
    const centers = new Map(types.map((type, index) => {
      const angle = index / Math.max(types.length, 1) * Math.PI * 2;
      const ring = types.length <= 2 ? 45 : 120;
      return [type, [Math.cos(angle) * ring, (hash(type + "y") - .5) * 95, Math.sin(angle) * ring]];
    }));
    nodes.forEach((node, index) => {
      const center = centers.get(node.type);
      const golden = index * 2.399963;
      const spread = 28 + 95 * Math.cbrt(hash(node.id + "spread"));
      const vertical = (hash(node.name + "vertical") - .5) * spread * 1.25;
      node.x = center[0] + Math.cos(golden) * spread;
      node.y = center[1] + vertical;
      node.z = center[2] + Math.sin(golden) * spread;
      node.phase = hash(node.id + "phase") * Math.PI * 2;
      node.radius = 3.1 + Math.min(5.7, Math.sqrt(node.degree || 0) * 1.1);
    });

    // A few cheap spring passes make strongly connected concepts visibly cluster.
    const nodeMap = new Map(nodes.map(node => [node.id, node]));
    for (let pass = 0; pass < 26; pass++) {
      const force = .018 * (1 - pass / 32);
      state.graph.edges.forEach(edge => {
        const a = nodeMap.get(edge.source), b = nodeMap.get(edge.target);
        if (!a || !b) return;
        const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z;
        const distance = Math.hypot(dx, dy, dz) || 1;
        const ideal = 48 + 32 / Math.max(.2, edge.weight * edge.confidence);
        const pull = (distance - ideal) * force * clamp(edge.confidence, .15, 1);
        a.x += dx / distance * pull; a.y += dy / distance * pull; a.z += dz / distance * pull;
        b.x -= dx / distance * pull; b.y -= dy / distance * pull; b.z -= dz / distance * pull;
      });
    }
  }

  async function loadGraph(showPulse = false) {
    if (showPulse) els.refreshButton.classList.add("loading");
    try {
      const response = await fetch("/api/graph", { cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const graph = await response.json();
      const previousTypes = new Set(state.enabledTypes);
      const previousAvailableTypes = new Set(state.graph.nodes.map(node => node.type));
      const previouslyShowedAll = previousAvailableTypes.size === 0 ||
        [...previousAvailableTypes].every(type => previousTypes.has(type));
      state.graph = graph;
      state.nodeMap = new Map(graph.nodes.map(node => [node.id, node]));
      const types = [...new Set(graph.nodes.map(node => node.type))];
      state.typeColors = new Map(types.map((type, index) => [type, palette[index % palette.length]]));
      state.enabledTypes = previouslyShowedAll
        ? new Set(types)
        : new Set(types.filter(type => previousTypes.has(type)));
      assignPositions(graph.nodes);
      state.loadError = graph.meta.error || null;
      renderFilters();
      filterGraph();
      updateStats();
      els.lastUpdated.textContent = `${t("aktualisiert")} ${new Date().toLocaleTimeString(locale, {hour:"2-digit", minute:"2-digit"})}`;
      els.emptyState.hidden = graph.nodes.length !== 0;
    } catch (error) {
      state.loadError = error.message;
      console.error(t("NSS-Graph konnte nicht geladen werden:"), error);
      els.emptyState.hidden = false;
      els.emptyState.querySelector("h2").textContent = t("Verbindung nicht möglich");
      els.emptyState.querySelector("p").textContent = `${t("Der lokale NSS-Server konnte die Graphdaten nicht laden")}: ${error.message}`;
    } finally {
      els.refreshButton.classList.remove("loading");
    }
  }

  function edgeStrength(edge) {
    return clamp((Math.max(0, edge.weight) * edge.confidence) / 2, 0, 1);
  }

  function filterGraph() {
    const query = state.search.trim().toLocaleLowerCase("de");
    const matches = new Set();
    if (query) {
      state.graph.nodes.forEach(node => {
        if (`${node.name} ${node.type}`.toLocaleLowerCase("de").includes(query)) matches.add(node.id);
      });
      state.graph.edges.forEach(edge => {
        if (edge.relation.toLocaleLowerCase("de").includes(query)) { matches.add(edge.source); matches.add(edge.target); }
      });
    }
    if (state.mode === "graph") {
      state.visibleNodes = state.graph.nodes.filter(node => state.enabledTypes.has(node.type));
      const visibleIds = new Set(state.visibleNodes.map(node => node.id));
      state.visibleEdges = state.graph.edges.filter(edge => visibleIds.has(edge.source) && visibleIds.has(edge.target) && edgeStrength(edge) >= state.minStrength);
    } else {
      const { nodeIds, edgeIds } = activitySets();
      state.visibleNodes = state.graph.nodes.filter(node => nodeIds.has(node.id));
      const visibleIds = new Set(state.visibleNodes.map(node => node.id));
      state.visibleEdges = state.graph.edges.filter(edge => edgeIds.has(edge.id) && visibleIds.has(edge.source) && visibleIds.has(edge.target));
    }
    const visibleIds = new Set(state.visibleNodes.map(node => node.id));
    state.visibleNodes.forEach(node => { node.searchMatch = !query || matches.has(node.id); });
    if (state.selected && !visibleIds.has(state.selected.id)) selectNode(null);
  }

  function renderFilters() {
    const counts = new Map();
    state.graph.nodes.forEach(node => counts.set(node.type, (counts.get(node.type) || 0) + 1));
    els.typeFilters.innerHTML = [...counts.entries()].map(([type, count]) => `
      <button class="type-button ${state.enabledTypes.has(type) ? "" : "off"}" data-type="${escapeHtml(type)}" type="button">
        <i style="color:${state.typeColors.get(type)};background:currentColor"></i><b>${escapeHtml(typeLabel(type))}</b><em>${count}</em>
      </button>`).join("");
    els.typeFilters.querySelectorAll("button").forEach(button => button.addEventListener("click", () => {
      const type = button.dataset.type;
      state.enabledTypes.has(type) ? state.enabledTypes.delete(type) : state.enabledTypes.add(type);
      button.classList.toggle("off", !state.enabledTypes.has(type));
      updateTypeToggleButton();
      filterGraph(); updateStats();
    }));
    updateTypeToggleButton();
  }

  function updateTypeToggleButton() {
    const types = [...new Set(state.graph.nodes.map(node => node.type))];
    const allEnabled = types.length > 0 && types.every(type => state.enabledTypes.has(type));
    els.showAllButton.textContent = t(allEnabled ? "Alle ausblenden" : "Alle zeigen");
    els.showAllButton.setAttribute(
      "aria-label",
      t(allEnabled ? "Alle Bereiche ausblenden" : "Alle Bereiche zeigen"),
    );
  }

  function updateStats() {
    els.nodeCount.textContent = state.visibleNodes.length.toLocaleString(locale);
    els.edgeCount.textContent = state.visibleEdges.length.toLocaleString(locale);
    const typeCount = state.mode === "graph"
      ? state.enabledTypes.size
      : new Set(state.visibleNodes.map(node => node.type)).size;
    els.typeCount.textContent = typeCount.toLocaleString(locale);
  }

  function resize() {
    const bounds = stage.getBoundingClientRect();
    state.dpr = Math.min(window.devicePixelRatio || 1, 2);
    state.width = bounds.width; state.height = bounds.height;
    canvas.width = Math.round(bounds.width * state.dpr); canvas.height = Math.round(bounds.height * state.dpr);
    ctx.setTransform(state.dpr, 0, 0, state.dpr, 0, 0);
  }

  function project(node) {
    const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
    const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
    const x1 = node.x * cy - node.z * sy;
    const z1 = node.x * sy + node.z * cy;
    const y1 = node.y * cp - z1 * sp;
    const z2 = node.y * sp + z1 * cp;
    const camera = 540;
    const scale = camera / Math.max(120, camera + z2) * state.zoom;
    return { x: state.width / 2 + state.panX + x1 * scale, y: state.height / 2 + state.panY + y1 * scale, z: z2, scale };
  }

  function drawBackground() {
    const gradient = ctx.createRadialGradient(state.width * .5, state.height * .48, 0, state.width * .5, state.height * .48, Math.max(state.width, state.height) * .68);
    gradient.addColorStop(0, "#0b1020"); gradient.addColorStop(.5, "#080b15"); gradient.addColorStop(1, "#04060b");
    ctx.fillStyle = gradient; ctx.fillRect(0, 0, state.width, state.height);
    ctx.fillStyle = "rgba(145,174,255,.16)";
    const stars = Math.min(180, Math.floor(state.width * state.height / 7000));
    for (let i = 0; i < stars; i++) {
      const x = hash(i + "starx") * state.width, y = hash(i + "stary") * state.height;
      const shimmer = .35 + .65 * Math.sin(state.time * .0005 + i) ** 2;
      ctx.globalAlpha = shimmer * .55; ctx.fillRect(x, y, i % 9 === 0 ? 1.4 : .7, i % 9 === 0 ? 1.4 : .7);
    }
    ctx.globalAlpha = 1;
  }

  function drawEdge(edge, a, b, highlighted) {
    const strength = edgeStrength(edge);
    const searchDim = state.search && !(a.node.searchMatch || b.node.searchMatch);
    const trace = state.traceEdges.get(edge.id);
    const traced = state.mode !== "graph" && Boolean(trace);
    const accepted = traced && trace.accepted;
    const alpha = searchDim ? .018 : accepted ? .95 : traced ? .42 :
      state.mode !== "graph" ? .018 : highlighted ? .68 : .06 + strength * .17;
    const color = accepted ? "#57e6ff" : traced ? "#9c7cff" :
      highlighted ? state.typeColors.get(a.node.type) : "#8295c7";
    ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y);
    ctx.setLineDash(traced && !accepted ? [3, 4] : []);
    ctx.strokeStyle = color; ctx.globalAlpha = alpha;
    ctx.lineWidth = accepted ? 2.1 : traced ? 1.15 : highlighted ? 1.35 : .45 + strength * .5;
    ctx.stroke(); ctx.setLineDash([]);

    if ((traced || highlighted || edge.accessCount > 0) && !searchDim) {
      const speed = traced ? .00042 : .00009 * (1 + Math.min(edge.accessCount, 8));
      const t = (state.time * speed + hash(edge.id)) % 1;
      const reverse = traced && Number(trace.from_node_id) === b.node.id;
      const start = reverse ? b : a, end = reverse ? a : b;
      const x = start.x + (end.x - start.x) * t, y = start.y + (end.y - start.y) * t;
      const particleRadius = accepted ? 7.5 : traced ? 5 : highlighted ? 6 : 3.5;
      const glow = ctx.createRadialGradient(x, y, 0, x, y, particleRadius);
      glow.addColorStop(0, "rgba(255,255,255,.95)"); glow.addColorStop(.25, color); glow.addColorStop(1, "transparent");
      ctx.globalAlpha = traced || highlighted ? .9 : .45; ctx.fillStyle = glow;
      ctx.beginPath(); ctx.arc(x, y, particleRadius, 0, Math.PI * 2); ctx.fill();
    }
    ctx.globalAlpha = 1;
  }

  function drawNode(item) {
    const node = item.node, trace = state.traceNodes.get(node.id);
    let color = state.typeColors.get(node.type) || palette[0];
    if (trace?.root) color = "#ffbc6b";
    else if (trace?.accepted) color = "#57e6ff";
    else if (trace) color = "#9c7cff";
    const selected = state.selected?.id === node.id, hovered = state.hovered?.id === node.id;
    const dim = state.search && !node.searchMatch || state.mode !== "graph" && !trace;
    const activityPulse = trace ? .16 : .08;
    const pulse = 1 + Math.sin(state.time * (trace ? .004 : .0015) + node.phase) * activityPulse;
    const radius = clamp(node.radius * item.scale * pulse * (trace ? 1.2 : 1), 2.2, trace ? 14 : selected ? 14 : 10);
    item.radius = Math.max(radius, 7);
    ctx.globalAlpha = dim ? .12 : 1;
    const glowRadius = radius * (trace?.root ? 5.4 : trace ? 4.3 : selected ? 4.8 : hovered ? 3.6 : 2.7);
    const glow = ctx.createRadialGradient(item.x, item.y, 0, item.x, item.y, glowRadius);
    glow.addColorStop(0, "rgba(255,255,255,.98)"); glow.addColorStop(.12, color); glow.addColorStop(.38, color + "55"); glow.addColorStop(1, "transparent");
    ctx.fillStyle = glow; ctx.beginPath(); ctx.arc(item.x, item.y, glowRadius, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "rgba(244,250,255,.9)"; ctx.beginPath(); ctx.arc(item.x - radius * .12, item.y - radius * .15, Math.max(1, radius * .25), 0, Math.PI * 2); ctx.fill();
    if (selected || trace?.root || trace?.accepted) { ctx.strokeStyle = color; ctx.lineWidth = trace ? 1.15 : .8; ctx.globalAlpha = .65; ctx.beginPath(); ctx.arc(item.x, item.y, radius * 2.25 + Math.sin(state.time*.003)*3, 0, Math.PI*2); ctx.stroke(); }
    if (!dim && (trace || selected || hovered || node.searchMatch && state.search || (node.degree >= 3 && item.scale > .78))) {
      const fontSize = selected ? 11 : 9;
      ctx.font = `${selected ? 600 : 500} ${fontSize}px Inter, sans-serif`; ctx.textAlign = "center";
      ctx.shadowColor = "#05070b"; ctx.shadowBlur = 6; ctx.fillStyle = selected ? "#f4f8ff" : "rgba(210,220,240,.78)";
      ctx.fillText(node.name, item.x, item.y + radius + 14); ctx.shadowBlur = 0;
    }
    ctx.globalAlpha = 1;
  }

  function render(now) {
    state.time = now; state.lastFrame = now;
    rebuildTraceState(now);
    drawBackground();
    state.screenNodes = state.visibleNodes.map(node => ({ node, ...project(node) })).filter(item => item.x > -80 && item.x < state.width + 80 && item.y > -80 && item.y < state.height + 80);
    const screenMap = new Map(state.screenNodes.map(item => [item.node.id, item]));
    const selectedId = state.selected?.id;
    const regular = [], highlighted = [];
    state.visibleEdges.forEach(edge => {
      const a = screenMap.get(edge.source), b = screenMap.get(edge.target); if (!a || !b) return;
      (selectedId && (edge.source === selectedId || edge.target === selectedId) ? highlighted : regular).push([edge, a, b]);
    });
    regular.sort((one, two) => (one[1].z + one[2].z) - (two[1].z + two[2].z)).forEach(([e,a,b]) => drawEdge(e,a,b,false));
    highlighted.forEach(([e,a,b]) => drawEdge(e,a,b,true));
    state.screenNodes.sort((a,b) => a.z - b.z).forEach(drawNode);
    requestAnimationFrame(render);
  }

  function findNodeAt(x, y) {
    let nearest = null, distance = Infinity;
    for (let i = state.screenNodes.length - 1; i >= 0; i--) {
      const item = state.screenNodes[i];
      const current = Math.hypot(item.x - x, item.y - y);
      if (current < Math.max(11, item.radius + 5) && current < distance) { nearest = item.node; distance = current; }
    }
    return nearest;
  }

  function selectNode(node) {
    state.selected = node;
    els.detailPanel.classList.toggle("open", Boolean(node));
    if (!node) {
      els.detailName.textContent = t("Entdecken");
      els.detailContent.innerHTML = `<div class="placeholder-node"><span></span></div><p>${t("Wähle ein Neuron im Raum aus, um seine Beziehungen und Aktivität zu sehen.")}</p>`;
      return;
    }
    els.detailName.textContent = node.name;
    const connected = state.graph.edges.filter(edge => edge.source === node.id || edge.target === node.id).sort((a,b) => edgeStrength(b)-edgeStrength(a));
    const relations = connected.slice(0, 12).map(edge => {
      const outgoing = edge.source === node.id;
      const other = state.nodeMap.get(outgoing ? edge.target : edge.source);
      if (!other) return "";
      const q = edge.qualifiers || {};
      const details = [q.count != null ? `${t("Anzahl je Subjekt")}: ${q.count}` : "",
        q.degree ? `${t("Stärke")}: ${qualifier(q.degree)}` : "",
        q.proportion ? t("Anteil: überwiegend") : "",
        q.effect_scope ? t("Wirkungsbezug: unmittelbar") : "",
        q.condition ? `${t("Einschränkung")}: ${q.condition}` : "",
        q.frequency ? `${t("Häufigkeit")}: ${qualifier(q.frequency)}` : "",
        q.subject_quantifier ? `${t("Umfang Subjekt")}: ${qualifier(q.subject_quantifier)}` : "",
        q.object_quantifier ? `${t("Umfang Objekt")}: ${qualifier(q.object_quantifier)}` : ""].filter(Boolean).join(" · ");
      const support = isEnglish ? `Sources: ${edge.supportCount}`
        : `${edge.supportCount} Beleg${edge.supportCount === 1 ? "" : "e"}`;
      const confidence = isEnglish ? "Confidence" : "Konfidenz";
      return `<button class="relation-item" type="button" data-node="${other.id}">
        <em>${Math.round(edgeStrength(edge)*100)}%</em>
        <b>${outgoing ? "→" : "←"} ${escapeHtml(other.name)}</b>
        <span>${escapeHtml(edge.relation)}${details ? ` · ${escapeHtml(details)}` : ""} · ${confidence} ${Math.round(edge.confidence*100)}%${edge.supportCount ? ` · ${support}` : ""}</span>
      </button>`;
    }).join("");
    els.detailContent.innerHTML = `
      <div class="node-hero"><span class="node-portrait" style="filter:hue-rotate(${Math.round(hash(node.type)*250)}deg)"></span></div>
      <div class="detail-meta"><span>${escapeHtml(typeLabel(node.type))}</span><span>${connected.length} ${t("Verbindungen")}</span><span>${node.activity} ${t("Zugriffe")}</span></div>
      <div class="relation-heading">${t("Stärkste Verbindungen")}</div>
      <div class="relation-list">${relations || `<p>${t("Dieses Neuron hat noch keine Verbindungen.")}</p>`}</div>
      ${state.graph.meta.database ? `<div class="db-note">${t("Quelle")}: ${escapeHtml(state.graph.meta.database)}</div>` : ""}`;
    els.detailContent.querySelectorAll("[data-node]").forEach(button => button.addEventListener("click", () => focusNode(state.nodeMap.get(Number(button.dataset.node)))));
  }

  function focusNode(node) {
    if (!node) return;
    selectNode(node);
    // Rotate the selected world point toward the camera center without changing its data position.
    const targetYaw = Math.atan2(node.x, node.z || .001);
    state.yaw = -targetYaw;
    state.pitch = clamp(-Math.atan2(node.y, Math.hypot(node.x, node.z)) * .6, -.8, .8);
  }

  function resetView() { state.yaw = -.42; state.pitch = .16; state.zoom = 1; state.panX = 0; state.panY = 0; }

  function setZoom(nextZoom, anchorX = state.width / 2, anchorY = state.height / 2) {
    const previousZoom = state.zoom;
    const zoom = clamp(nextZoom, MIN_ZOOM, MAX_ZOOM);
    if (zoom === previousZoom) return;
    const ratio = zoom / previousZoom;
    const relativeX = anchorX - state.width / 2;
    const relativeY = anchorY - state.height / 2;
    state.panX = relativeX - (relativeX - state.panX) * ratio;
    state.panY = relativeY - (relativeY - state.panY) * ratio;
    state.zoom = zoom;
  }

  canvas.addEventListener("pointerdown", event => { state.dragging = true; state.moved = false; state.lastX = event.clientX; state.lastY = event.clientY; canvas.setPointerCapture(event.pointerId); });
  canvas.addEventListener("pointermove", event => {
    const bounds = canvas.getBoundingClientRect(), x = event.clientX - bounds.left, y = event.clientY - bounds.top;
    if (state.dragging) {
      const dx = event.clientX - state.lastX, dy = event.clientY - state.lastY;
      if (Math.abs(dx)+Math.abs(dy) > 2) state.moved = true;
      state.yaw += dx * .006; state.pitch = clamp(state.pitch + dy * .005, -1.25, 1.25); state.lastX = event.clientX; state.lastY = event.clientY;
    } else {
      state.hovered = findNodeAt(x, y);
      canvas.style.cursor = state.hovered ? "pointer" : "grab";
      els.tooltip.hidden = !state.hovered;
      if (state.hovered) { els.tooltip.innerHTML = `<b>${escapeHtml(state.hovered.name)}</b><span>${escapeHtml(typeLabel(state.hovered.type))} · ${state.hovered.degree} ${t("Verbindungen")}</span>`; els.tooltip.style.left = `${Math.min(state.width-220,x+14)}px`; els.tooltip.style.top = `${Math.max(8,y-10)}px`; }
    }
  });
  canvas.addEventListener("pointerup", event => { if (!state.moved) { const bounds=canvas.getBoundingClientRect(); selectNode(findNodeAt(event.clientX-bounds.left,event.clientY-bounds.top)); } state.dragging=false; });
  canvas.addEventListener("pointerleave", () => { state.hovered=null; els.tooltip.hidden=true; });
  canvas.addEventListener("wheel", event => {
    event.preventDefault();
    const bounds = canvas.getBoundingClientRect();
    setZoom(
      state.zoom * Math.exp(-event.deltaY * .0014),
      event.clientX - bounds.left,
      event.clientY - bounds.top,
    );
  }, { passive: false });
  canvas.addEventListener("dblclick", event => { const bounds=canvas.getBoundingClientRect(); focusNode(findNodeAt(event.clientX-bounds.left,event.clientY-bounds.top)); });

  els.searchInput.addEventListener("input", event => { state.search=event.target.value; filterGraph(); });
  els.strengthInput.addEventListener("input", event => { state.minStrength=Number(event.target.value)/100; els.strengthValue.textContent=`${event.target.value}%`; filterGraph(); updateStats(); });
  els.showAllButton.addEventListener("click", () => {
    const types = [...new Set(state.graph.nodes.map(node => node.type))];
    const allEnabled = types.length > 0 && types.every(type => state.enabledTypes.has(type));
    state.enabledTypes = allEnabled ? new Set() : new Set(types);
    renderFilters(); filterGraph(); updateStats();
  });
  els.resetButton.addEventListener("click", resetView); els.centerButton.addEventListener("click", resetView);
  els.zoomInButton.addEventListener("click", () => setZoom(state.zoom * 1.35));
  els.zoomOutButton.addEventListener("click", () => setZoom(state.zoom / 1.35));
  els.refreshButton.addEventListener("click", () => { loadGraph(true); loadActivity(); });
  els.closeDetailButton.addEventListener("click", () => selectNode(null));
  document.querySelectorAll(".activity-mode").forEach(button =>
    button.addEventListener("click", () => setActivityMode(button.dataset.mode)));
  window.addEventListener("resize", resize);
  window.addEventListener("keydown", event => {
    if (event.key.toLowerCase()==="f" && document.activeElement!==els.searchInput) { event.preventDefault(); els.searchInput.focus(); }
    if (event.key==="Escape") { els.searchInput.blur(); selectNode(null); }
  });

  resize();
  loadGraph();
  loadActivity();
  setInterval(() => loadGraph(false), 30000);
  setInterval(loadActivity, 400);
  requestAnimationFrame(render);
})();
