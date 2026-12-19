/* ECDAT Phase 2 dashboard — React (UMD) + htm, no build step.
   Consumes the frozen API: POST /scan then GET /findings. */
const { useState, useEffect, useMemo, useCallback } = React;
const html = htm.bind(React.createElement);

const BAND = {
  red:   { label: "Red",   dot: "bg-red-500",     text: "text-red-700",     ring: "ring-red-200",     bg: "bg-red-50",     solid: "bg-red-600",     chip: "bg-red-100 text-red-700" },
  amber: { label: "Amber", dot: "bg-amber-500",   text: "text-amber-700",   ring: "ring-amber-200",   bg: "bg-amber-50",   solid: "bg-amber-500",   chip: "bg-amber-100 text-amber-700" },
  green: { label: "Green", dot: "bg-emerald-500", text: "text-emerald-700", ring: "ring-emerald-200", bg: "bg-emerald-50", solid: "bg-emerald-600", chip: "bg-emerald-100 text-emerald-700" },
};
const titleCase = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
const fmtTime = (iso) => { try { return new Date(iso).toLocaleString(); } catch { return iso; } };

function useScan() {
  const [state, setState] = useState({ loading: true, error: null, data: null });
  const load = useCallback(async () => {
    setState((s) => ({ ...s, loading: true, error: null }));
    try {
      await fetch("/scan", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      const res = await fetch("/findings");
      if (!res.ok) throw new Error("GET /findings -> " + res.status);
      const data = await res.json();
      setState({ loading: false, error: null, data });
    } catch (e) {
      setState({ loading: false, error: String(e.message || e), data: null });
    }
  }, []);
  useEffect(() => { load(); }, [load]);
  return { ...state, reload: load };
}

function StatCard({ label, value, accent, big }) {
  return html`
    <div class=${"rounded-xl border bg-white px-4 py-3 shadow-sm " + (big ? "" : "")}>
      <div class=${"text-[11px] font-semibold uppercase tracking-wide " + (accent || "text-slate-500")}>${label}</div>
      <div class=${"mt-0.5 font-bold tabular-nums " + (big ? "text-3xl" : "text-2xl") + " " + (accent || "text-slate-800")}>${value}</div>
    </div>`;
}

function SummaryHeader({ data }) {
  const s = data.summary;
  const b = BAND[s.overall] || BAND.green;
  return html`
    <section class="grid grid-cols-2 gap-3 sm:grid-cols-6">
      <div class=${"rounded-xl px-4 py-3 text-white shadow-sm " + b.solid}>
        <div class="text-[11px] font-semibold uppercase tracking-wide opacity-80">Overall posture</div>
        <div class="mt-0.5 text-3xl font-bold capitalize">${s.overall}</div>
      </div>
      <${StatCard} label="Findings" value=${s.total} />
      <${StatCard} label="Red"   value=${s.red}   accent="text-red-600" />
      <${StatCard} label="Amber" value=${s.amber} accent="text-amber-600" />
      <${StatCard} label="Green" value=${s.green} accent="text-emerald-600" />
      <${StatCard} label="HNDL exposed" value=${s.quantum_exposed} accent="text-red-600" />
    </section>`;
}

function HndlBanner({ data }) {
  const n = data.summary.quantum_exposed;
  if (!n) return null;
  const top = data.findings.find((f) => f.mosca && f.mosca.exposed);
  return html`
    <div class="rounded-xl border border-red-300 bg-gradient-to-r from-red-50 to-white p-4 shadow-sm">
      <div class="flex items-start gap-3">
        <span class="mt-0.5 inline-flex h-6 shrink-0 items-center rounded-full bg-red-600 px-2 text-[11px] font-bold tracking-wide text-white">HARVEST NOW · DECRYPT LATER</span>
        <div class="text-sm text-red-900">
          <strong>${n}</strong> finding${n === 1 ? " is" : "s are"} already exposed: data shelf-life + migration time exceeds the estimated quantum-computer arrival (X + Y > Z).
          ${top && html`<span> Top: <strong>${top.display}</strong> at <code class="font-mono">${top.location}</code> protects ${top.data_lifetime_years}-year data → migrate to <strong>${top.recommendation}</strong>.</span>`}
        </div>
      </div>
    </div>`;
}

function BandChip({ band }) {
  const b = BAND[band] || BAND.green;
  return html`<span class=${"inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold " + b.chip}>
    <span class=${"h-1.5 w-1.5 rounded-full " + b.dot}></span>${band.toUpperCase()}</span>`;
}

function ConfBadge({ f }) {
  const high = f.confidence === "high";
  return html`<span title=${high ? "AST-confirmed crypto call — not a comment or string" : "Pattern match in live code (comments & docstrings excluded)"}
    class=${"inline-flex items-center rounded px-1 py-0.5 text-[9px] font-bold uppercase tracking-wide " +
      (high ? "bg-sky-100 text-sky-700" : "bg-slate-100 text-slate-500")}>
    ${high ? "AST ✓" : "regex"}</span>`;
}

function ScoreBar({ score, band }) {
  const b = BAND[band] || BAND.green;
  const pct = Math.round((score || 0) * 100);
  return html`
    <div class="flex items-center gap-2">
      <div class="h-1.5 w-16 overflow-hidden rounded-full bg-slate-200">
        <div class=${"h-full rounded-full " + b.solid} style=${{ width: pct + "%" }}></div>
      </div>
      <span class="tabular-nums text-xs text-slate-500">${(score || 0).toFixed(2)}</span>
    </div>`;
}

function Toolbar({ bandFilter, setBandFilter, catFilter, setCatFilter, categories, counts, onReload }) {
  const btn = (key, label, n) => {
    const active = bandFilter === key;
    const b = BAND[key];
    return html`
      <button onClick=${() => setBandFilter(key)}
        class=${"rounded-lg border px-3 py-1.5 text-sm font-medium transition " +
          (active ? "border-slate-800 bg-slate-800 text-white" : "border-slate-300 bg-white text-slate-600 hover:bg-slate-50")}>
        ${key !== "all" && html`<span class=${"mr-1.5 inline-block h-2 w-2 rounded-full align-middle " + b.dot}></span>`}
        ${label}<span class="ml-1 opacity-60">${n}</span>
      </button>`;
  };
  return html`
    <div class="flex flex-wrap items-center gap-2">
      ${btn("all", "All", counts.all)}
      ${btn("red", "Red", counts.red)}
      ${btn("amber", "Amber", counts.amber)}
      ${btn("green", "Green", counts.green)}
      <select value=${catFilter} onChange=${(e) => setCatFilter(e.target.value)}
        class="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-600">
        <option value="all">All categories</option>
        ${categories.map((c) => html`<option key=${c} value=${c}>${titleCase(c)}</option>`)}
      </select>
      <div class="ml-auto flex gap-2">
        <button onClick=${onReload} class="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-600 hover:bg-slate-50">↻ Re-scan</button>
        <a href="/cbom" class="rounded-lg bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700">Download CBOM</a>
        <a href="/report" class="rounded-lg bg-red-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-500">Download PDF</a>
      </div>
    </div>`;
}

function Row({ f, onClick }) {
  const exposed = f.mosca && f.mosca.exposed;
  return html`
    <tr onClick=${onClick} class=${"cursor-pointer border-t transition hover:bg-slate-50 " + (exposed ? "bg-red-50/50" : "")}>
      <td class="px-3 py-2.5"><${BandChip} band=${f.band} /></td>
      <td class="px-3 py-2.5"><${ScoreBar} score=${f.risk_score} band=${f.band} /></td>
      <td class="px-3 py-2.5">
        <div class="flex items-center gap-1.5 font-medium text-slate-800">
          ${f.display}
          ${exposed && html`<span class="rounded bg-red-600 px-1 py-0.5 text-[9px] font-bold text-white">HNDL</span>`}
          ${f.pqc_safe && html`<span class="rounded bg-emerald-600 px-1 py-0.5 text-[9px] font-bold text-white">PQC ✓</span>`}
          <${ConfBadge} f=${f} />
          ${f.is_test && html`<span class="rounded bg-slate-200 px-1 py-0.5 text-[9px] font-medium text-slate-500">TEST</span>`}
        </div>
        <div class="text-xs text-slate-500">${f.headline}</div>
      </td>
      <td class="px-3 py-2.5 capitalize text-slate-600">${f.type}</td>
      <td class="px-3 py-2.5 capitalize text-slate-500">${f.category}</td>
      <td class="px-3 py-2.5"><code class="font-mono text-xs text-slate-500">${f.location}</code></td>
      <td class="px-3 py-2.5 tabular-nums text-slate-600">${f.data_lifetime_years}y</td>
      <td class="px-3 py-2.5 text-slate-700">${f.recommendation}</td>
    </tr>`;
}

function KV({ k, children }) {
  return html`<div class="flex justify-between gap-4 py-1.5 text-sm">
    <span class="shrink-0 text-slate-500">${k}</span><span class="text-right font-medium text-slate-800">${children}</span></div>`;
}

function Drawer({ f, onClose }) {
  if (!f) return null;
  const b = BAND[f.band] || BAND.green;
  const m = f.mosca || {};
  const exposed = m.exposed;
  return html`
    <div class="fixed inset-0 z-40">
      <div class="absolute inset-0 bg-slate-900/40" onClick=${onClose}></div>
      <aside class="drawer-in absolute right-0 top-0 flex h-full w-full max-w-md flex-col overflow-y-auto bg-white shadow-2xl">
        <div class=${"flex items-start justify-between gap-3 border-b px-5 py-4 " + b.bg}>
          <div>
            <div class="flex items-center gap-2">
              <${BandChip} band=${f.band} />
              ${exposed && html`<span class="rounded bg-red-600 px-1.5 py-0.5 text-[10px] font-bold text-white">HARVEST NOW · DECRYPT LATER</span>`}
            </div>
            <h2 class="mt-2 text-xl font-bold text-slate-900">${f.display}</h2>
            <div class="text-sm text-slate-600">${f.headline}</div>
          </div>
          <button onClick=${onClose} class="rounded p-1 text-slate-400 hover:bg-white/60 hover:text-slate-700" aria-label="Close">✕</button>
        </div>

        <div class="space-y-5 px-5 py-4">
          <div>
            <div class="text-[11px] font-semibold uppercase tracking-wide text-slate-400">Recommended migration</div>
            <div class=${"mt-1 rounded-lg border p-3 " + b.ring + " ring-1 " + b.bg}>
              <div class="text-base font-bold text-slate-900">${f.recommendation}</div>
              <div class="mt-1 text-sm leading-relaxed text-slate-600">${f.rationale}</div>
            </div>
          </div>

          <div>
            <div class="text-[11px] font-semibold uppercase tracking-wide text-slate-400">Location & evidence</div>
            <div class="mt-1 divide-y rounded-lg border">
              <div class="px-3"><${KV} k="File:line"><code class="font-mono text-xs">${f.location}</code></${KV}></div>
              <div class="px-3"><${KV} k="Category">${titleCase(f.category)}</${KV}></div>
              <div class="px-3"><${KV} k="Type">${titleCase(f.type)} · ${f.primitive}</${KV}></div>
              ${f.protocol && html`<div class="px-3"><${KV} k="Protocol">${f.protocol}</${KV}></div>`}
              ${f.key_size && html`<div class="px-3"><${KV} k="Key size">${f.key_size}-bit</${KV}></div>`}
            </div>
            ${f.evidence && html`<pre class="mt-2 overflow-x-auto rounded-lg bg-slate-900 p-3 text-xs text-slate-100"><code>${f.evidence}</code></pre>`}
          </div>

          <div>
            <div class="text-[11px] font-semibold uppercase tracking-wide text-slate-400">Mosca risk breakdown</div>
            <div class="mt-1 rounded-lg border p-3">
              <div class="flex items-center justify-between">
                <span class="text-sm text-slate-500">Risk score</span>
                <span class=${"text-lg font-bold " + b.text}>${(f.risk_score || 0).toFixed(2)}</span>
              </div>
              <${ScoreBar} score=${f.risk_score} band=${f.band} />
              <div class="mt-3 grid grid-cols-3 gap-2 text-center text-sm">
                <div class="rounded-lg bg-slate-50 p-2"><div class="text-[10px] uppercase text-slate-400">X · shelf-life</div><div class="font-bold tabular-nums">${m.data_shelf_life_years}y</div></div>
                <div class="rounded-lg bg-slate-50 p-2"><div class="text-[10px] uppercase text-slate-400">Y · migration</div><div class="font-bold tabular-nums">${m.migration_time_years}y</div></div>
                <div class="rounded-lg bg-slate-50 p-2"><div class="text-[10px] uppercase text-slate-400">Z · CRQC</div><div class="font-bold tabular-nums">${m.crqc_years}y</div></div>
              </div>
              <div class=${"mt-3 rounded-lg p-2.5 text-center text-sm font-semibold " + (exposed ? "bg-red-100 text-red-700" : "bg-emerald-100 text-emerald-700")}>
                X + Y = ${m.x_plus_y}  ${m.x_plus_y > m.crqc_years ? ">" : "≤"}  Z = ${m.crqc_years}
                <div class="mt-0.5 text-xs font-normal">${exposed ? "Exposed today — migrate first." : (f.quantum_vulnerable ? "Not yet Mosca-exposed." : "Quantum-safe — harvest-now-decrypt-later does not apply.")}</div>
              </div>
              <div class="mt-3 flex flex-wrap gap-2 text-xs">
                <span class=${"rounded-full px-2 py-0.5 " + (f.quantum_vulnerable ? "bg-red-100 text-red-700" : "bg-slate-100 text-slate-500")}>${f.quantum_vulnerable ? "Quantum-vulnerable" : "Quantum-safe"}</span>
                ${f.classically_broken && html`<span class="rounded-full bg-red-100 px-2 py-0.5 text-red-700">Classically broken</span>`}
                ${f.pqc_safe && html`<span class="rounded-full bg-emerald-100 px-2 py-0.5 text-emerald-700">NIST PQC standard</span>`}
                <span class=${"rounded-full px-2 py-0.5 " + (f.confidence === "high" ? "bg-sky-100 text-sky-700" : "bg-slate-100 text-slate-600")}>${f.confidence === "high" ? "AST-confirmed" : "Pattern match"}</span>
                ${f.is_test && html`<span class="rounded-full bg-slate-100 px-2 py-0.5 text-slate-600">Test code</span>`}
                <span class="rounded-full bg-slate-100 px-2 py-0.5 text-slate-600">Criticality: ${titleCase(f.business_criticality)}</span>
              </div>
            </div>
          </div>
        </div>
      </aside>
    </div>`;
}

function App() {
  const { loading, error, data, reload } = useScan();
  const [bandFilter, setBandFilter] = useState("all");
  const [catFilter, setCatFilter] = useState("all");
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    const onKey = (e) => { if (e.key === "Escape") setSelected(null); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const categories = useMemo(() => {
    if (!data) return [];
    return [...new Set(data.findings.map((f) => f.category))].sort();
  }, [data]);

  const counts = useMemo(() => {
    const c = { all: 0, red: 0, amber: 0, green: 0 };
    if (data) data.findings.forEach((f) => { c.all++; c[f.band] = (c[f.band] || 0) + 1; });
    return c;
  }, [data]);

  const rows = useMemo(() => {
    if (!data) return [];
    return data.findings.filter(
      (f) => (bandFilter === "all" || f.band === bandFilter) && (catFilter === "all" || f.category === catFilter)
    );
  }, [data, bandFilter, catFilter]);

  return html`
    <div class="mx-auto max-w-6xl px-5 py-6">
      <header class="mb-5 flex items-end justify-between">
        <div>
          <h1 class="text-2xl font-bold tracking-tight text-slate-900">ECDAT
            <span class="text-base font-normal text-slate-400">· Cryptographic Inventory & Quantum-Risk</span>
          </h1>
          <p class="mt-1 text-sm text-slate-500">
            ${data ? html`Target: <code class="rounded bg-slate-200 px-1.5 py-0.5 font-mono">${data.target}</code> · scanned ${fmtTime(data.generated)}` : "Scanning…"}
          </p>
        </div>
        <div class="hidden text-right text-xs text-slate-400 sm:block">CH-44 · SHORE 2026<br/>Mosca: X + Y > Z ⇒ exposed now</div>
      </header>

      ${loading && html`<div class="rounded-xl border bg-white p-10 text-center text-slate-500">Running scan…</div>`}
      ${error && html`<div class="rounded-xl border border-red-300 bg-red-50 p-5 text-red-700">Scan failed: ${error} <button onClick=${reload} class="ml-2 underline">retry</button></div>`}

      ${data && html`
        <div class="space-y-4">
          <${SummaryHeader} data=${data} />
          <${HndlBanner} data=${data} />
          <${Toolbar} bandFilter=${bandFilter} setBandFilter=${setBandFilter}
            catFilter=${catFilter} setCatFilter=${setCatFilter}
            categories=${categories} counts=${counts} onReload=${reload} />

          <div class="overflow-x-auto rounded-xl border bg-white shadow-sm">
            <table class="min-w-full text-sm">
              <thead class="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th class="px-3 py-2.5 font-semibold">Risk</th>
                  <th class="px-3 py-2.5 font-semibold">Score</th>
                  <th class="px-3 py-2.5 font-semibold">Algorithm</th>
                  <th class="px-3 py-2.5 font-semibold">Type</th>
                  <th class="px-3 py-2.5 font-semibold">Source</th>
                  <th class="px-3 py-2.5 font-semibold">Location</th>
                  <th class="px-3 py-2.5 font-semibold">Shelf-life</th>
                  <th class="px-3 py-2.5 font-semibold">PQC replacement</th>
                </tr>
              </thead>
              <tbody>
                ${rows.map((f) => html`<${Row} key=${f.id} f=${f} onClick=${() => setSelected(f)} />`)}
              </tbody>
            </table>
            ${rows.length === 0 && html`<div class="p-8 text-center text-sm text-slate-400">No findings match this filter.</div>`}
          </div>

          <p class="pt-1 text-xs text-slate-400">
            ${rows.length} of ${data.summary.total} findings shown ·
            ${data.findings.filter((f) => f.confidence === "high").length} AST-confirmed ·
            ${data.findings.filter((f) => f.is_test).length} in test code ·
            comments & docstrings excluded · click a row for the Mosca breakdown and migration guidance.
          </p>
        </div>`}

      <${Drawer} f=${selected} onClose=${() => setSelected(null)} />
    </div>`;
}

ReactDOM.createRoot(document.getElementById("root")).render(html`<${App} />`);
