/* Instrument: data, state, address and statistics. Every figure is computed from data/site.json. */
(() => {
"use strict";
const INS = window.INS = {};

INS.C = { dem: "#2B64A0", rep: "#B5302A", ink: "#15191E", sec: "#56606B", muted: "#858F99", rule: "#D6DAE0", faint: "#EEF0F3", tick: "#C9CED5", page: "#FFFFFF" };
INS.YEARS = [2020, 2022, 2024, 2026];
INS.PARTIES = ["D", "R"];
INS.PNAME = { D: "Democratic", R: "Republican" };
INS.PCOL = { D: INS.C.dem, R: INS.C.rep };
/* Under TINY analyzed candidates no share is drawn. */
INS.TINY = 10;

const $ = (s, r = document) => r.querySelector(s);
INS.$ = $;
INS.$$ = (s, r = document) => [...r.querySelectorAll(s)];
INS.esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
INS.nf = n => n.toLocaleString("en-US");
INS.slug = t => t.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
INS.yl = y => String(y);

/* Printed figures are rounded once, from the counts, with a half rounded up. A float share such as 0.145 times 100 can fall just
   under 14.5, so nothing printed is rounded from a share. */
INS.pctN = (k, n) => Math.floor((200 * k + n) / (2 * n));
/* A whole percentage; "<1%" for a nonzero share that rounds to zero. */
INS.pctOf = (k, n) => { const r = INS.pctN(k, n); return k > 0 && r === 0 ? "<1%" : r + "%"; };
/* The same to one decimal, for shares that are mostly small. */
INS.pct1Of = (k, n) => { const r = Math.floor((2000 * k + n) / (2 * n)); return !k ? "0%" : r === 0 ? "<0.1%" : (r / 10).toFixed(1) + "%"; };

/* ---------- state ---------- */
const S = INS.S = {
  tab: "explorer",
  topics: new Set(),  // selected topic slugs; empty set means the All chip is on
  gridSort: "prom",  // "prom" most used in 2026 (default); "category" groups by user-facing topic; "alpha" flat A-Z; "change" biggest 2020→2026 shift
};
INS.D = null;
INS.TERM_BY_SLUG = {};
INS.DN = {};
INS.dn = i => INS.DN[INS.D.terms[i].term];
INS.tslug = i => INS.slug(INS.D.terms[i].term);

/* ---------- address ---------- */
INS.readAddress = () => {
  const raw = location.hash.replace(/^#/, "");
  const [path, qs] = raw.split("?");
  const q = new URLSearchParams(qs || "");
  const seg = path.split("/").filter(Boolean);
  S.tab = "explorer";
  if (seg[0] === "t") { S.tab = "howoften"; const t = INS.TERM_BY_SLUG[seg[1] || ""]; S.hoTerm = t !== undefined ? t : INS.TERM_BY_SLUG["health-care"]; }
  else if (seg[0] === "method") S.tab = "method";
  else {
    /* Links from before the tabs: /term/<term>, /terms/<term>,<term> and ?panel=<term>.<year>.<party>. One that names a single
       term opens that term; any other opens Overview. */
    const old = seg[0] === "term" || seg[0] === "terms" ? (seg[1] || "").split(",") : [(q.get("panel") || "").split(".")[0]];
    const named = [...new Set(old.map(s => INS.TERM_BY_SLUG[s]).filter(i => i !== undefined))];
    if (named.length === 1) { S.tab = "howoften"; S.hoTerm = named[0]; }
  }
  const topicsQ = (q.get("topics") || "").split(",").filter(Boolean);
  const known = new Set((INS.D && INS.D.topics_list || []).map(INS.slug));
  S.topics = new Set(topicsQ.filter(t => known.has(t)));
  const gs = q.get("gridSort");
  S.gridSort = ["category", "alpha", "prom", "change"].includes(gs) ? gs : "prom";
};
/* The top of the scale every chart shares: the highest share or 95% interval of any term, rounded up to a tenth, so the
   charts stay comparable with one another while none is mostly empty. */
let scaleTop = 1;
/* Terms removed from the interface. Their indices remain so pre-computed per-term rows stay aligned,
   but every render path and the shared Y-axis skip them. */
INS.HIDE = new Set(["pro-abortion", "partial-birth / late-term abortion"]);
INS.hidden = ti => INS.HIDE.has(INS.D.terms[ti].term);
INS.visibleTermIds = () => { const out = []; INS.D.terms.forEach((t, i) => { if (!INS.HIDE.has(t.term)) out.push(i); }); return out; };
INS.setScaleTop = () => {
  let m = 0;
  INS.D.terms.forEach((t, ti) => {
    if (INS.HIDE.has(t.term)) return;
    INS.YEARS.forEach(y => INS.PARTIES.forEach(p => {
      const c = INS.cell(ti, y, p);
      if (c.n < INS.TINY) return;
      if (c.share > m) m = c.share;
      if (c.ci && c.ci[1] > m) m = c.ci[1];
    }));
  });
  scaleTop = Math.min(1, Math.max(0.5, Math.ceil(m * 10 + 0.001) / 10));
};
INS.scaleTop = () => scaleTop;

INS.addressFor = () => {
  if (S.tab === "howoften") return "#/t/" + INS.tslug(S.hoTerm);
  if (S.tab === "method") return "#/method";
  const q = new URLSearchParams();
  if (S.topics.size) q.set("topics", [...S.topics].join(","));
  if (S.gridSort !== "prom") q.set("gridSort", S.gridSort);
  const s = q.toString().replace(/%2C/g, ",");
  return "#/" + (s ? "?" + s : "");
};

/* ---------- statistics ---------- */
const CELLS = {};

/* The analyzed candidates of each year and party, and how many of them use each term. */
INS.buildCells = () => {
  INS.YEARS.forEach(y => INS.PARTIES.forEach(p => { CELLS[y + p] = { n: 0, counts: new Int32Array(INS.D.terms.length) }; }));
  INS.D.candidates.forEach(c => {
    if (c.status !== "analyzed") return;
    const g = CELLS[c.year + c.party];
    g.n++; c.terms.forEach(t => g.counts[t]++);
  });
  INS.setScaleTop();
};
INS.group = (y, p) => CELLS[y + p];

/* One term, year and party: the share and its 95% interval. `less` is how many of its candidates to leave out of the count. */
INS.cell = (ti, y, p, less = 0) => {
  const g = CELLS[y + p], n = g.n, k = g.counts[ti] - less;
  return { ti, y, p, n, k, share: n ? k / n : null, ci: n ? wilson(k, n) : null };
};

/* A term's name in older links, and its name now. */
const RENAMED = {
  democracy: "democracy-democratic", "working-people": "working-people-working-men-and-women",
  "reproductive-freedom-rights": "reproductive", "reproductive-rights-freedom-health-care": "reproductive",
  "radical-left": "radical-left-far-left", "election-integrity": "election-integrity-security", china: "china-ccp", "rural-communities": "rural",
  "republican-party": "republicans-republican-party", "democratic-party": "democrats-democratic-party",
  "foreign-policy": "foreign-policy-foreign-affairs", naral: "naral-reproductive-freedom-for-all",
  "teachers-unions-nea-aft": "national-education-association-aft",
};
/* What was counted for each term (build_data.py, counted), which only the Terms tab shows: loaded with the rest where the
   page opens on a term, and otherwise after it, so a term opened from Overview is drawn whole. INS.COUNTED is null until
   it is in, and stays so if it cannot be read. */
INS.COUNTED = null;
const loadCounted = () => fetch("data/counted.json").then(r => r.json()).then(d => { INS.COUNTED = d; }).catch(() => {});

INS.init = async () => {
  const main = Promise.all([fetch("data/site.json").then(r => r.json()), fetch("terms-display.json").then(r => r.json())]);
  INS.countedIn = S.tab === "howoften" ? loadCounted() : main.then(loadCounted);
  const [site, disp] = await main;
  INS.D = site;
  INS.DN = disp.terms;
  site.terms.forEach((t, i) => { if (!INS.HIDE.has(t.term)) INS.TERM_BY_SLUG[INS.slug(t.term)] = i; });
  Object.entries(RENAMED).forEach(([older, now]) => { if (!(older in INS.TERM_BY_SLUG)) INS.TERM_BY_SLUG[older] = INS.TERM_BY_SLUG[now]; });
  INS.buildCells();
};
})();
