/* ECDAT dashboard — React (UMD) + htm, no build step.
   Light, professional theme (white + red) consistent with the landing page.
   Consumes GET /findings[?repo=<github-url>]. */
const { useState, useEffect, useMemo, useCallback } = React;
const html = htm.bind(React.createElement);

// Semantic band colors. Red doubles as the brand accent (danger = the whole point).
const BAND = {
  red:   { label: "Red",   dot: "bg-red-500",     text: "text-red-700",     stat: "text-red-600",
           chip: "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200",
           bar: "bg-red-500",     grad: "from-red-600 to-rose-600",
           soft: "bg-red-50 ring-1 ring-inset ring-red-200", tint: "bg-red-50/60" },
  amber: { label: "Amber", dot: "bg-amber-500",   text: "text-amber-700",   stat: "text-amber-600",
           chip: "bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-200",
           bar: "bg-amber-500",   grad: "from-amber-500 to-orange-500",
           soft: "bg-amber-50 ring-1 ring-inset ring-amber-200", tint: "" },
  green: { label: "Green", dot: "bg-emerald-500", text: "text-emerald-700", stat: "text-emerald-600",
           chip: "bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200",
           bar: "bg-emerald-500", grad: "from-emerald-500 to-teal-500",
           soft: "bg-emerald-50 ring-1 ring-inset ring-emerald-200", tint: "" },
};
const GRADE_GRAD = {
  A: "from-emerald-500 to-teal-500", B: "from-emerald-500 to-teal-500",
  C: "from-amber-500 to-orange-500", D: "from-red-600 to-rose-600", F: "from-red-600 to-rose-600",
};
const STATUS = {
  disallowed: { text: "text-red-700",     soft: "bg-red-50 ring-1 ring-inset ring-red-200" },
  deprecated: { text: "text-amber-700",   soft: "bg-amber-50 ring-1 ring-inset ring-amber-200" },
  acceptable: { text: "text-amber-700",   soft: "bg-amber-50 ring-1 ring-inset ring-amber-200" },
  compliant:  { text: "text-emerald-700", soft: "bg-emerald-50 ring-1 ring-inset ring-emerald-200" },
  review:     { text: "text-slate-600",   soft: "bg-slate-50 ring-1 ring-inset ring-slate-200" },
};
const titleCase = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
const fmtTime = (iso) => { try { return new Date(iso).toLocaleString(); } catch { return iso; } };

const RECENT_KEY = "ecdat_recent";
function saveRecent(u) {
  if (!u) return;
  let r = []; try { r = JSON.parse(localStorage.getItem(RECENT_KEY) || "[]"); } catch (e) {}
  r = [u, ...r.filter((x) => x !== u)].slice(0, 6);
  localStorage.setItem(RECENT_KEY, JSON.stringify(r));
}
function normalizeRepo(v) {
  v = (v || "").trim(); if (!v) return "";
  const m = v.match(/github\.com[/:]([\w.-]+)\/([\w.-]+?)(?:\.git)?(?:\/tree\/[\w./-]+)?\/?$/i);
  if (m) return "https://github.com/" + m[1] + "/" + m[2].replace(/\.git$/, "");
  const slug = v.match(/^([\w.-]+)\/([\w.-]+)$/);
  if (slug) return "https://github.com/" + slug[1] + "/" + slug[2];
  return v;
}
const currentRepo = () => new URLSearchParams(location.search).get("repo") || "";

function useScan() {
  const [repo, setRepo] = useState(currentRepo());
  const [state, setState] = useState({ loading: true, error: null, data: null });
  const load = useCallback(async (targetRepo) => {
    const r = targetRepo !== undefined ? targetRepo : currentRepo();
    setState((s) => ({ ...s, loading: true, error: null }));
    try {
      const res = await fetch("/findings" + (r ? "?repo=" + encodeURIComponent(r) : ""));
      const data = await res.json();
      if (!res.ok || data.error) throw new Error(data.error || ("GET /findings -> " + res.status));
      if (r) saveRecent(r);
      setState({ loading: false, error: null, data });
    } catch (e) {
      setState({ loading: false, error: String(e.message || e), data: null });
    }
  }, []);
  const scan = useCallback((raw) => {
    const r = normalizeRepo(raw);
    history.pushState({}, "", r ? "/app?repo=" + encodeURIComponent(r) : "/app");
    setRepo(r); load(r);
  }, [load]);
  useEffect(() => { load(repo); }, []); // eslint-disable-line
  return { ...state, reload: () => load(repo), scan, repo };
}

function Logo() {
  return html`
    <a href="/" class="flex items-center gap-2.5">
      <div class="grid h-8 w-8 place-items-center rounded-lg bg-gradient-to-br from-red-600 to-rose-600 text-[15px] font-black text-white shadow-soft">Ɛ</div>
      <span class="text-[17px] font-bold tracking-tight text-slate-900">ECDAT</span>
    </a>`;
}

function StatTile({ label, value, accent }) {
  return html`
    <div class="card rounded-2xl border border-slate-200 px-4 py-3.5 shadow-soft">
      <div class="text-[10px] font-semibold uppercase tracking-wider text-slate-500">${label}</div>
      <div class=${"mt-1 text-[28px] font-extrabold leading-none tabular-nums " + (accent || "text-slate-900")}>${value}</div>
    </div>`;
}

function SummaryHeader({ data }) {
  const s = data.summary;
  const grad = GRADE_GRAD[s.grade] || (BAND[s.overall] || BAND.green).grad;
  return html`
    <section class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
      <div class=${"relative overflow-hidden rounded-2xl bg-gradient-to-br p-4 text-white shadow-soft " + grad}>
        <div class="flex items-start justify-between gap-2">
          <div>
            <div class="text-[10px] font-semibold uppercase tracking-wider text-white/80">Readiness grade</div>
            <div class="mt-0.5 text-4xl font-black leading-none">${s.grade || "—"}</div>
          </div>
          <div class="text-right text-[11px] leading-tight text-white/85">${s.grade_score != null ? s.grade_score + "/100" : ""}<br/>${titleCase(s.overall)} posture</div>
        </div>
        <div class="mt-1.5 text-[11px] font-medium text-white/90">${s.grade_label || (s.total + " cryptographic assets")}</div>
      </div>
      <${StatTile} label="Findings" value=${s.total} />
      <${StatTile} label="Red"   value=${s.red}   accent="text-red-600" />
      <${StatTile} label="Amber" value=${s.amber} accent="text-amber-600" />
      <${StatTile} label="Green" value=${s.green} accent="text-emerald-600" />
      <${StatTile} label="HNDL exposed" value=${s.quantum_exposed} accent="text-red-600" />
    </section>`;
}

function HndlBanner({ data }) {
  const n = data.summary.quantum_exposed;
  if (!n) return null;
  const top = data.findings.find((f) => f.mosca && f.mosca.exposed);
  return html`
    <div class="relative overflow-hidden rounded-2xl border border-red-200 bg-red-50 p-4">
      <div class="relative flex items-start gap-3">
        <span class="mt-0.5 inline-flex shrink-0 items-center gap-1.5 rounded-full bg-red-600 px-2.5 py-1 text-[11px] font-bold tracking-wide text-white">
          <span class="h-1.5 w-1.5 animate-pulse rounded-full bg-white"></span>HARVEST NOW · DECRYPT LATER
        </span>
        <div class="text-sm leading-relaxed text-red-900">
          <strong>${n}</strong> finding${n === 1 ? " is" : "s are"} already exposed — data shelf-life plus migration time outruns the estimated quantum-computer arrival (X + Y > Z).
          ${top && html`<span> Top: <strong>${top.display}</strong> at <code class="rounded bg-white px-1 font-mono text-red-700 ring-1 ring-red-200">${top.location}</code> protects ${top.data_lifetime_years}-year data → migrate to <strong>${top.recommendation}</strong>.</span>`}
        </div>
      </div>
    </div>`;
}

function BandChip({ band }) {
  const b = BAND[band] || BAND.green;
  return html`<span class=${"inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-semibold " + b.chip}>
    <span class=${"h-1.5 w-1.5 rounded-full " + b.dot}></span>${band.toUpperCase()}</span>`;
}

function ConfBadge({ f }) {
  const high = f.confidence === "high";
  return html`<span title=${high ? "AST-confirmed crypto call — not a comment or string" : "Pattern match in live code (comments & docstrings excluded)"}
    class=${"inline-flex items-center rounded px-1 py-0.5 text-[9px] font-bold uppercase tracking-wide " +
      (high ? "bg-sky-50 text-sky-700 ring-1 ring-inset ring-sky-200" : "bg-slate-100 text-slate-500")}>
    ${high ? "AST ✓" : "regex"}</span>`;
}

function ScoreBar({ score, band }) {
  const b = BAND[band] || BAND.green;
  const pct = Math.round((score || 0) * 100);
  return html`
    <div class="flex items-center gap-2">
      <div class="h-1.5 w-16 overflow-hidden rounded-full bg-slate-200">
        <div class=${"h-full rounded-full " + b.bar} style=${{ width: pct + "%" }}></div>
      </div>
      <span class="tabular-nums text-xs text-slate-500">${(score || 0).toFixed(2)}</span>
    </div>`;
}

function Toolbar({ bandFilter, setBandFilter, catFilter, setCatFilter, categories, counts, onReload, repo }) {
  const q = repo ? "?repo=" + encodeURIComponent(repo) : "";
  const btn = (key, label, n) => {
    const active = bandFilter === key;
    const b = BAND[key];
    return html`
      <button onClick=${() => setBandFilter(key)}
        class=${"inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition " +
          (active ? "bg-slate-900 text-white" : "bg-white text-slate-600 ring-1 ring-inset ring-slate-200 hover:bg-slate-50")}>
        ${key !== "all" && html`<span class=${"h-2 w-2 rounded-full " + b.dot}></span>`}
        ${label}<span class=${"tabular-nums " + (active ? "text-white/60" : "text-slate-400")}>${n}</span>
      </button>`;
  };
  return html`
    <div class="flex flex-wrap items-center gap-2">
      ${btn("all", "All", counts.all)}
      ${btn("red", "Red", counts.red)}
      ${btn("amber", "Amber", counts.amber)}
      ${btn("green", "Green", counts.green)}
      <select value=${catFilter} onChange=${(e) => setCatFilter(e.target.value)}
        class="rounded-lg bg-white px-3 py-1.5 text-sm text-slate-600 ring-1 ring-inset ring-slate-200 outline-none">
        <option value="all">All categories</option>
        ${categories.map((c) => html`<option key=${c} value=${c}>${titleCase(c)}</option>`)}
      </select>
      <div class="ml-auto flex flex-wrap gap-2">
        <button onClick=${onReload} class="rounded-lg bg-white px-3 py-1.5 text-sm text-slate-600 ring-1 ring-inset ring-slate-200 hover:bg-slate-50">↻ Re-scan</button>
        <a href=${"/sarif" + q} class="rounded-lg bg-white px-3 py-1.5 text-sm font-medium text-slate-700 ring-1 ring-inset ring-slate-200 hover:bg-slate-50" title="SARIF 2.1.0 for GitHub code scanning / CI">SARIF</a>
        <a href=${"/cbom" + q} class="rounded-lg bg-slate-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-800">Download CBOM</a>
        <a href=${"/report" + q} class="rounded-lg bg-red-600 px-3 py-1.5 text-sm font-bold text-white hover:bg-red-700">Download PDF</a>
      </div>
    </div>`;
}

function Row({ f, onClick }) {
  const exposed = f.mosca && f.mosca.exposed;
  return html`
    <tr onClick=${onClick} class=${"group cursor-pointer border-t border-slate-100 transition hover:bg-slate-50 " + (exposed ? "bg-red-50/50" : "")}>
      <td class=${"px-3 py-3 " + (exposed ? "border-l-2 border-red-500" : "border-l-2 border-transparent")}><${BandChip} band=${f.band} /></td>
      <td class="px-3 py-3"><${ScoreBar} score=${f.risk_score} band=${f.band} /></td>
      <td class="px-3 py-3">
        <div class="flex flex-wrap items-center gap-1.5 font-semibold text-slate-900">
          <span class="whitespace-nowrap">${f.display}</span>
          ${exposed && html`<span class="rounded bg-red-600 px-1 py-0.5 text-[9px] font-bold text-white">HNDL</span>`}
          ${f.pqc_safe && html`<span class="rounded bg-emerald-600 px-1 py-0.5 text-[9px] font-bold text-white">PQC ✓</span>`}
          <${ConfBadge} f=${f} />
          ${f.is_test && html`<span class="rounded bg-slate-100 px-1 py-0.5 text-[9px] font-medium text-slate-500">TEST</span>`}
        </div>
        <div class="mt-0.5 text-xs text-slate-500">${f.headline}</div>
      </td>
      <td class="px-3 py-3 capitalize text-slate-600">${f.type}</td>
      <td class="px-3 py-3 capitalize text-slate-500">${f.category}</td>
      <td class="px-3 py-3"><code class="font-mono text-xs text-slate-500">${f.location}</code></td>
      <td class="px-3 py-3 tabular-nums text-slate-600">${f.data_lifetime_years}y</td>
      <td class="px-3 py-3 font-medium text-slate-800">${f.recommendation}</td>
    </tr>`;
}

function KV({ k, children }) {
  return html`<div class="flex justify-between gap-4 py-1.5 text-sm">
    <span class="shrink-0 text-slate-500">${k}</span><span class="text-right font-medium text-slate-900">${children}</span></div>`;
}

function Drawer({ f, onClose }) {
  if (!f) return null;
  const b = BAND[f.band] || BAND.green;
  const m = f.mosca || {};
  const exposed = m.exposed;
  return html`
    <div class="fixed inset-0 z-40">
      <div class="absolute inset-0 bg-slate-900/40" onClick=${onClose}></div>
      <aside class="drawer-in absolute right-0 top-0 flex h-full w-full max-w-md flex-col overflow-y-auto border-l border-slate-200 bg-white shadow-2xl">
        <div class=${"flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4 " + b.soft}>
          <div>
            <div class="flex flex-wrap items-center gap-2">
              <${BandChip} band=${f.band} />
              ${exposed && html`<span class="rounded bg-red-600 px-1.5 py-0.5 text-[10px] font-bold text-white">HARVEST NOW · DECRYPT LATER</span>`}
            </div>
            <h2 class="mt-2 text-xl font-bold text-slate-900">${f.display}</h2>
            <div class="text-sm text-slate-600">${f.headline}</div>
          </div>
          <button onClick=${onClose} class="rounded-lg p-1.5 text-slate-400 hover:bg-white hover:text-slate-700" aria-label="Close">✕</button>
        </div>

        <div class="space-y-5 px-5 py-4">
          <div>
            <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Recommended migration</div>
            <div class=${"mt-1.5 rounded-xl p-3.5 " + b.soft}>
              <div class="text-base font-bold text-slate-900">${f.recommendation}</div>
              <div class="mt-1 text-sm leading-relaxed text-slate-700">${f.rationale}</div>
            </div>
          </div>

          ${f.compliance && html`<div>
            <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Compliance & timeline</div>
            <div class=${"mt-1.5 rounded-xl p-3.5 " + (STATUS[f.compliance.status] || STATUS.review).soft}>
              <div class="flex items-center justify-between gap-2">
                <span class=${"text-sm font-bold uppercase tracking-wide " + (STATUS[f.compliance.status] || STATUS.review).text}>${f.compliance.status}</span>
                <span class="text-xs font-semibold text-slate-600">Deadline: ${f.compliance.deadline}</span>
              </div>
              <div class="mt-1 text-xs leading-relaxed text-slate-600"><span class="font-medium text-slate-700">${f.compliance.framework}</span> · ${f.compliance.note}</div>
            </div>
          </div>`}

          <div>
            <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Location & evidence</div>
            <div class="mt-1.5 divide-y divide-slate-100 rounded-xl border border-slate-200 px-3">
              <${KV} k="File:line"><code class="font-mono text-xs text-red-700">${f.location}</code></${KV}>
              <${KV} k="Category">${titleCase(f.category)}</${KV}>
              <${KV} k="Type">${titleCase(f.type)} · ${f.primitive}</${KV}>
              ${f.protocol && html`<${KV} k="Protocol">${f.protocol}</${KV}>`}
              ${f.key_size && html`<${KV} k="Key size">${f.key_size}-bit</${KV}>`}
            </div>
            ${f.evidence && html`<pre class="mt-2 overflow-x-auto rounded-xl bg-slate-900 p-3 text-xs leading-relaxed text-slate-100"><code>${f.evidence}</code></pre>`}
          </div>

          <div>
            <div class="text-[11px] font-semibold uppercase tracking-wider text-slate-500">Mosca risk breakdown</div>
            <div class="mt-1.5 rounded-xl border border-slate-200 p-3.5">
              <div class="flex items-center justify-between">
                <span class="text-sm text-slate-500">Risk score</span>
                <span class=${"text-lg font-bold " + b.text}>${(f.risk_score || 0).toFixed(2)}</span>
              </div>
              <div class="mt-1.5"><${ScoreBar} score=${f.risk_score} band=${f.band} /></div>
              <div class="mt-3 grid grid-cols-3 gap-2 text-center text-sm">
                <div class="rounded-lg bg-slate-50 p-2 ring-1 ring-slate-100"><div class="text-[10px] uppercase tracking-wide text-slate-400">X · shelf-life</div><div class="font-bold tabular-nums text-slate-900">${m.data_shelf_life_years}y</div></div>
                <div class="rounded-lg bg-slate-50 p-2 ring-1 ring-slate-100"><div class="text-[10px] uppercase tracking-wide text-slate-400">Y · migration</div><div class="font-bold tabular-nums text-slate-900">${m.migration_time_years}y</div></div>
                <div class="rounded-lg bg-slate-50 p-2 ring-1 ring-slate-100"><div class="text-[10px] uppercase tracking-wide text-slate-400">Z · CRQC</div><div class="font-bold tabular-nums text-slate-900">${m.crqc_years}y</div></div>
              </div>
              <div class=${"mt-3 rounded-lg p-2.5 text-center text-sm font-semibold " + (exposed ? "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200" : "bg-emerald-50 text-emerald-700 ring-1 ring-inset ring-emerald-200")}>
                X + Y = ${m.x_plus_y}  ${m.x_plus_y > m.crqc_years ? ">" : "≤"}  Z = ${m.crqc_years}
                <div class="mt-0.5 text-xs font-normal opacity-90">${exposed ? "Exposed today — migrate first." : (f.quantum_vulnerable ? "Not yet Mosca-exposed." : "Quantum-safe — harvest-now-decrypt-later does not apply.")}</div>
              </div>
              <div class="mt-3 flex flex-wrap gap-2 text-xs">
                <span class=${"rounded-full px-2 py-0.5 ring-1 ring-inset " + (f.quantum_vulnerable ? "bg-red-50 text-red-700 ring-red-200" : "bg-slate-50 text-slate-500 ring-slate-200")}>${f.quantum_vulnerable ? "Quantum-vulnerable" : "Quantum-safe"}</span>
                ${f.classically_broken && html`<span class="rounded-full bg-red-50 px-2 py-0.5 text-red-700 ring-1 ring-inset ring-red-200">Classically broken</span>`}
                ${f.pqc_safe && html`<span class="rounded-full bg-emerald-50 px-2 py-0.5 text-emerald-700 ring-1 ring-inset ring-emerald-200">NIST PQC standard</span>`}
                <span class=${"rounded-full px-2 py-0.5 ring-1 ring-inset " + (f.confidence === "high" ? "bg-sky-50 text-sky-700 ring-sky-200" : "bg-slate-50 text-slate-500 ring-slate-200")}>${f.confidence === "high" ? "AST-confirmed" : "Pattern match"}</span>
                ${f.is_test && html`<span class="rounded-full bg-slate-50 px-2 py-0.5 text-slate-500 ring-1 ring-inset ring-slate-200">Test code</span>`}
                <span class="rounded-full bg-slate-50 px-2 py-0.5 text-slate-500 ring-1 ring-inset ring-slate-200">Criticality: ${titleCase(f.business_criticality)}</span>
              </div>
            </div>
          </div>
        </div>
      </aside>
    </div>`;
}

function Loading({ repo }) {
  return html`
    <div class="card rise rounded-2xl border border-slate-200 p-12 text-center shadow-soft">
      <div class="mx-auto mb-4 h-7 w-7 animate-spin rounded-full border-2 border-slate-200 border-t-red-500"></div>
      <div class="text-sm text-slate-700">
        ${repo ? html`Fetching & scanning <span class="font-mono text-red-600">${repo.replace("https://github.com/", "")}</span>…` : "Running scan…"}
      </div>
      <div class="mt-1 text-xs text-slate-400">Reading code, dependencies and certificates · AST-verifying every finding</div>
    </div>`;
}

function App() {
  const { loading, error, data, reload, scan, repo } = useScan();
  const [bandFilter, setBandFilter] = useState("all");
  const [catFilter, setCatFilter] = useState("all");
  const [selected, setSelected] = useState(null);
  const [repoInput, setRepoInput] = useState("");
  const submitRepo = (e) => { e.preventDefault(); if (repoInput.trim()) { scan(repoInput.trim()); setRepoInput(""); setBandFilter("all"); setCatFilter("all"); } };
  const isGithub = repo && /github\.com/i.test(repo);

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
    <div class="min-h-screen">
      <header class="sticky top-0 z-30 border-b border-slate-200 bg-white/85 backdrop-blur">
        <div class="mx-auto flex max-w-6xl flex-wrap items-center gap-3 px-5 py-3">
          <${Logo} />
          <span class="hidden rounded-full border border-red-200 bg-red-50 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-red-700 sm:inline">Dashboard</span>
          <form onSubmit=${submitRepo} class="ml-auto flex items-center gap-2">
            <div class="flex items-center gap-2 rounded-lg bg-white px-3 ring-1 ring-inset ring-slate-200 focus-within:ring-red-400">
              <svg class="h-4 w-4 text-slate-400" viewBox="0 0 24 24" fill="currentColor"><path d="M12 .5A11.5 11.5 0 0 0 8.4 22.9c.6.1.8-.2.8-.6v-2c-3.2.7-3.9-1.4-3.9-1.4-.5-1.3-1.3-1.7-1.3-1.7-1.1-.7.1-.7.1-.7 1.2.1 1.8 1.2 1.8 1.2 1 1.8 2.8 1.3 3.5 1 .1-.8.4-1.3.7-1.6-2.6-.3-5.3-1.3-5.3-5.7 0-1.3.5-2.3 1.2-3.1-.1-.3-.5-1.5.1-3.1 0 0 1-.3 3.3 1.2a11.5 11.5 0 0 1 6 0C17.3 4.4 18.3 4.7 18.3 4.7c.6 1.6.2 2.8.1 3.1.8.8 1.2 1.8 1.2 3.1 0 4.4-2.7 5.4-5.3 5.7.4.4.8 1.1.8 2.2v3.3c0 .4.2.7.8.6A11.5 11.5 0 0 0 12 .5Z"/></svg>
              <input value=${repoInput} onInput=${(e) => setRepoInput(e.target.value)}
                placeholder="Scan a repo — github.com/owner/repo"
                class="w-52 bg-transparent py-1.5 text-sm text-slate-900 placeholder-slate-400 outline-none sm:w-64" />
            </div>
            <button type="submit" class="rounded-lg bg-red-600 px-3.5 py-1.5 text-sm font-bold text-white hover:bg-red-700">Scan</button>
          </form>
        </div>
      </header>

      <main class="mx-auto max-w-6xl px-5 py-6">
        <div class="mb-5 flex flex-wrap items-baseline justify-between gap-2">
          <div>
            <h1 class="text-xl font-bold tracking-tight text-slate-900">Cryptographic inventory & quantum risk</h1>
            <p class="mt-0.5 text-sm text-slate-500">
              ${data ? html`Target: ${isGithub
                  ? html`<a href=${repo} target="_blank" rel="noreferrer" class="rounded bg-slate-900 px-1.5 py-0.5 font-mono text-xs text-white hover:bg-slate-700">${data.target} ↗</a>`
                  : html`<code class="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs text-slate-700">${data.target}</code>`} · scanned ${fmtTime(data.generated)}${data.scan && data.scan.source_files_scanned ? html` · ${data.scan.source_files_scanned} files${data.scan.capped ? " (capped)" : ""}` : ""}${data.summary.languages && data.summary.languages.length ? " · " + data.summary.languages.join(", ") : ""}` : "Scanning…"}
            </p>
          </div>
          <div class="hidden text-right text-xs text-slate-400 sm:block">Post-quantum readiness<br/>Mosca: X + Y > Z ⇒ exposed now</div>
        </div>

        ${loading && html`<${Loading} repo=${repo} />`}
        ${error && html`<div class="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-700">
          <strong class="text-red-900">Scan failed.</strong> ${error}
          <div class="mt-2 text-sm"><button onClick=${reload} class="underline hover:text-red-900">Retry</button> · <a href="/" class="underline hover:text-red-900">back home</a></div>
        </div>`}

        ${data && html`
          <div class="rise space-y-4">
            <${SummaryHeader} data=${data} />
            <${HndlBanner} data=${data} />
            <${Toolbar} bandFilter=${bandFilter} setBandFilter=${setBandFilter}
              catFilter=${catFilter} setCatFilter=${setCatFilter}
              categories=${categories} counts=${counts} onReload=${reload} repo=${repo} />

            <div class="overflow-x-auto rounded-2xl border border-slate-200 card shadow-soft">
              <table class="min-w-full text-sm">
                <thead class="text-left text-[11px] uppercase tracking-wider text-slate-500">
                  <tr class="border-b border-slate-200 bg-slate-50">
                    <th class="px-3 py-3 font-semibold">Risk</th>
                    <th class="px-3 py-3 font-semibold">Score</th>
                    <th class="px-3 py-3 font-semibold">Algorithm</th>
                    <th class="px-3 py-3 font-semibold">Type</th>
                    <th class="px-3 py-3 font-semibold">Source</th>
                    <th class="px-3 py-3 font-semibold">Location</th>
                    <th class="px-3 py-3 font-semibold">Shelf-life</th>
                    <th class="px-3 py-3 font-semibold">PQC replacement</th>
                  </tr>
                </thead>
                <tbody>
                  ${rows.map((f) => html`<${Row} key=${f.id} f=${f} onClick=${() => setSelected(f)} />`)}
                </tbody>
              </table>
              ${rows.length === 0 && html`<div class="p-10 text-center text-sm text-slate-400">No findings match this filter.</div>`}
            </div>

            <p class="pt-1 text-xs text-slate-400">
              ${rows.length} of ${data.summary.total} findings shown ·
              ${data.findings.filter((f) => f.confidence === "high").length} AST-confirmed ·
              ${data.findings.filter((f) => f.is_test).length} in test code ·
              comments & docstrings excluded · click a row for the Mosca breakdown and migration guidance.
            </p>
          </div>`}
      </main>

      <${Drawer} f=${selected} onClose=${() => setSelected(null)} />
    </div>`;
}

ReactDOM.createRoot(document.getElementById("root")).render(html`<${App} />`);
