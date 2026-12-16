/* Instrument: the shell and the three tabs: Overview, Terms and Method. */
(() => {
"use strict";
const { S, PNAME, YEARS, $, $$, esc, nf, yl } = INS;

let query = "";            // the term picked above the charts; not part of the address
let lastKey = "";          // the address of the view on screen

/* A change the reader makes to the view (category, sort, term) is a step in the history, so Back undoes it and stays on
   the site. Anything else replaces the address. */
INS.commit = (o = {}) => {
  const a = INS.addressFor();
  if (o.push && a !== location.hash) history.pushState(null, "", a);
  else history.replaceState(null, "", a);
  INS.render(o);
};

/* Topic chips group the grid into Carson's narrower categories. Multi-select: a chart shows if its
   topics intersect the active set. Empty set means the All chip is on and every chart renders. */
function topicsList() {
  return INS.D.topics_list || [];
}
function termPickerHTML(o = {}) {
  const picked = o.name !== undefined ? o.name : query.trim();
  const shown = INS.D.terms.filter(t => !INS.HIDE.has(t.term));
  const names = shown.map(t => INS.DN[t.term]).slice().sort((a, b) => a.localeCompare(b));
  /* Prototype: in the Terms tab the menu also narrows by category; each term carries its categories' slugs. */
  const catsOf = {};
  shown.forEach(t => { catsOf[INS.DN[t.term]] = (t.topics || []).map(INS.slug).concat(t.theme === "Endorsements" ? ["interest-group"] : []).join(" "); });
  const catList = [["", "All"]].concat(topicsList().map(t => [INS.slug(t), t])).concat([["interest-group", "Interest Group"]]);
  const allItem = `<li role="option" aria-selected="${!picked}" data-term="" tabindex="-1" class="cat-opt term-opt${!picked ? " on" : ""}">All Terms${!picked ? `<svg width="12" height="12" aria-hidden="true" class="cat-check"><path d="M1 6 L5 10 L11 2" stroke="currentColor" stroke-width="2" fill="none"/></svg>` : ""}</li>`;
  const items = (o.all === false ? [] : [allItem]).concat(names.map(nm => {
    const on = nm === picked;
    return `<li role="option" aria-selected="${on}" data-term="${esc(nm)}" data-cats="${esc(catsOf[nm] || "")}" tabindex="-1" class="cat-opt term-opt${on ? " on" : ""}">${esc(nm)}${on ? `<svg width="12" height="12" aria-hidden="true" class="cat-check"><path d="M1 6 L5 10 L11 2" stroke="currentColor" stroke-width="2" fill="none"/></svg>` : ""}</li>`;
  })).join("");
  const label = picked || "All Terms";
  return `<div class="cat-picker term-picker">
    <button type="button" class="cat-btn" id="termBtn" aria-haspopup="listbox" aria-expanded="false" aria-controls="termMenu">
      <span class="cat-prefix">Term:</span><span class="cat-current">${esc(label)}</span>
      <svg width="12" height="8" aria-hidden="true" class="cat-caret"><path d="M1 1 L6 7 L11 1" stroke="currentColor" stroke-width="1.6" fill="none"/></svg>
    </button>
    <div class="cat-menu term-menu" id="termMenu" hidden>
      <input type="search" id="termFilterInput" class="term-filter" placeholder="Search terms" autocomplete="off">
      ${o.cats ? `<div class="term-body"><ul class="term-cats" aria-label="Category">${catList.map(([v, lab], i) => `<li><button type="button" class="tcat${i ? "" : " on"}" data-tcat="${esc(v)}" aria-pressed="${!i}">${esc(lab)}</button></li>`).join("")}</ul>
      <ul class="term-list" role="listbox" aria-label="Term">${items}</ul></div>` : `<ul class="term-list" role="listbox" aria-label="Term">${items}</ul>`}
    </div>
  </div>`;
}
function sortPickerHTML() {
  const opts = [["category", "By Category"], ["alpha", "Alphabetical"], ["prom", "Most Used (2026)"], ["change", "Largest Change (2026)"]];
  const current = opts.find(([k]) => k === S.gridSort) || opts[0];
  const items = opts.map(([k, lab]) => {
    const on = k === S.gridSort;
    return `<li role="option" aria-selected="${on}" data-gsort="${esc(k)}" tabindex="-1" class="cat-opt${on ? " on" : ""}">${esc(lab)}${on ? `<svg width="12" height="12" aria-hidden="true" class="cat-check"><path d="M1 6 L5 10 L11 2" stroke="currentColor" stroke-width="2" fill="none"/></svg>` : ""}</li>`;
  }).join("");
  return `<div class="cat-picker sort-picker">
    <button type="button" class="cat-btn" id="sortBtn" aria-haspopup="listbox" aria-expanded="false" aria-controls="sortMenu">
      <span class="cat-prefix">Sort:</span><span class="cat-current">${esc(current[1])}</span>
      <svg width="12" height="8" aria-hidden="true" class="cat-caret"><path d="M1 1 L6 7 L11 1" stroke="currentColor" stroke-width="1.6" fill="none"/></svg>
    </button>
    <ul class="cat-menu" id="sortMenu" role="listbox" aria-label="Sort order" hidden>${items}</ul>
  </div>`;
}

function topicChipsHTML() {
  const picked = S.topics.size ? [...S.topics][0] : "";
  const list = [["", "All"]].concat(topicsList().map(t => [INS.slug(t), t])).concat([["interest-group", "Interest Group"]]);
  const current = list.find(([s]) => s === picked) || list[0];
  const items = list.map(([s, lab]) => {
    const on = s === picked;
    return `<li role="option" aria-selected="${on}" data-cat="${esc(s)}" tabindex="-1" class="cat-opt${on ? " on" : ""}">${esc(lab)}${on ? `<svg width="12" height="12" aria-hidden="true" class="cat-check"><path d="M1 6 L5 10 L11 2" stroke="currentColor" stroke-width="2" fill="none"/></svg>` : ""}</li>`;
  }).join("");
  return `<div class="cat-picker">
    <button type="button" class="cat-btn" id="catBtn" aria-haspopup="listbox" aria-expanded="false" aria-controls="catMenu">
      <span class="cat-prefix">Category:</span><span class="cat-current">${esc(current[1])}</span>
      <svg width="12" height="8" aria-hidden="true" class="cat-caret"><path d="M1 1 L6 7 L11 1" stroke="currentColor" stroke-width="1.6" fill="none"/></svg>
    </button>
    <ul class="cat-menu" id="catMenu" role="listbox" aria-label="Category" hidden>${items}</ul>
  </div>`;
}
function termMatchesTopics(ti) {
  if (S.topics.size === 0) return true;
  if (S.topics.has("interest-group") && INS.D.terms[ti].theme === "Endorsements") return true;
  const topics = (INS.D.terms[ti].topics || []).map(INS.slug);
  return topics.some(t => S.topics.has(t));
}

/* Whether the picked term is outside the picked category. The menus stay on screen together, so the later choice stands
   and the other goes back to All. */
const apart = () => !!query && !INS.D.terms.some((t, ti) => INS.DN[t.term] === query && termMatchesTopics(ti));

/* Every term as a small chart, each drawing both parties across all four cycles. */
function termGrid() {
  const q = query.trim().toLowerCase();
  const all = INS.visibleTermIds();
  const shownIdx = all.filter(ti => termMatchesTopics(ti) && (!q || INS.dn(ti).toLowerCase().includes(q)));
  if (!shownIdx.length) {
    return `<p class="nomatch">No term matches “${esc(query)}”.</p>`;
  }
  const vw = $("#view").clientWidth || innerWidth - 64;
  const cols = innerWidth <= 760 ? 1 : innerWidth <= 980 ? 2 : 3;
  const w = Math.floor((vw - (cols - 1) * 16) / cols - 40);
  const drawnAll = shownIdx.filter(ti => INS.lineHasData(INS.lineData(ti)));
  /* One height for every chart on the page, so the grid reads evenly across themes. */
  const hhAll = Math.max(0, ...drawnAll.map(ti => INS.lineChartHeight(ti, w, { mini: true })));
  const card = ti => {
    const has = INS.lineHasData(INS.lineData(ti));
    /* Each term is one outlined card: the name is plain text, the whole card opens the term in the Terms tab, and an arrow after the name appears under the mouse. */
    const go = `<svg class="go" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8 H12 M8.5 4.5 L12 8 L8.5 11.5" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
    const open = has ? ` data-pick="${ti}" tabindex="0" role="link" aria-label="${esc(INS.dn(ti).replace(/[“”]/g, ""))}: open in the Terms tab"` : "";
    const fig = `<figure class="multiple card${has ? " live" : ""}"${open}><figcaption><span class="nm">${esc(INS.dn(ti))}${has ? go : ""}</span></figcaption>
      ${has ? INS.lineChart(ti, w, { mini: true, h: hhAll }) : `<p class="nochart">Fewer than ten analyzed candidates in every group</p>`}</figure>`;
    return fig;
  };
  let secs;
  const byName = (a, b) => INS.dn(a).localeCompare(INS.dn(b));
  const flat = sorted => `<section class="themeblk"><div class="multiples">${sorted.map(card).join("")}</div></section>`;
  if (S.gridSort === "alpha") {
    secs = flat(shownIdx.slice().sort(byName));
  } else if (S.gridSort === "prom") {
    const prom = ti => Math.max(0, ...INS.PARTIES.map(p => { const c = INS.cell(ti, 2026, p); return c && c.n >= INS.TINY ? c.share : 0; }));
    secs = flat(shownIdx.slice().sort((a, b) => prom(b) - prom(a) || byName(a, b)));
  } else if (S.gridSort === "change") {
    const change = ti => Math.max(0, ...INS.PARTIES.map(p => {
      const c0 = INS.cell(ti, 2020, p), c6 = INS.cell(ti, 2026, p);
      if (!c0 || !c6 || c0.n < INS.TINY || c6.n < INS.TINY) return 0;
      return Math.abs(c6.share - c0.share);
    }));
    secs = flat(shownIdx.slice().sort((a, b) => change(b) - change(a) || byName(a, b)));
  } else {
    const firstTopic = ti => {
      const ts = INS.D.terms[ti].topics;
      return (ts && ts[0]) || "Other";
    };
    const topicIdx = (INS.D.topics_list || []).reduce((m, t, i) => { m[t] = i; return m; }, {});
    const byTopic = {};
    shownIdx.forEach(ti => { const t = firstTopic(ti); (byTopic[t] = byTopic[t] || []).push(ti); });
    const topics = Object.keys(byTopic).sort((a, b) => (topicIdx[a] ?? 999) - (topicIdx[b] ?? 999));
    secs = topics.map(topic => {
      const main = byTopic[topic].filter(ti => INS.D.terms[ti].theme !== "Endorsements").sort(byName);
      const groups = byTopic[topic].filter(ti => INS.D.terms[ti].theme === "Endorsements").sort(byName);
      const ordered = main.concat(groups);
      return `<section class="themeblk">
        <h3 class="theme-head">${esc(topic)}</h3>
        ${ordered.length ? `<div class="multiples">${ordered.map(card).join("")}</div>` : ""}
      </section>`;
    }).join("");
  }
  return secs;
}

const OVERVIEW_HEAD = `<h1 class="title">How has the language of congressional campaigns shifted across cycles?</h1>
    <p class="sub">Share of analyzed House and Senate candidates whose campaign website used the term at least once.</p>`;
function renderTable(host) {
  host.innerHTML = `${OVERVIEW_HEAD}
    <div class="toprow">
      <div id="topicshost">${topicChipsHTML()}</div>
      <div id="sorthost">${sortPickerHTML()}</div>
      <div class="controls">${termPickerHTML()}</div>
      <div class="chartkey parties" aria-label="Party key"><span><i class="psw d" aria-hidden="true"></i>Democratic</span><span><i class="psw r" aria-hidden="true"></i>Republican</span></div>
    </div>
    <div id="tablehost">${termGrid()}</div>`;
}

/* ---------- one term's page ---------- */
/* What the reader has set on the term in view: the tab of the box beside the chart, whether its list is open, and the names
   left out, by index. `d` is the term's row of INS.COUNTED. */
let termPage = null;
const BOX_TABS = ["Words", "Tagged", "Excluded"], FIRST_ROWS = 6, SEARCH_ROWS = 12;
const SPANS = [[0, 0], [1, 3], [4, 9], [10, 19], [20, Infinity]];
const curly = s => s.replace(/['‘]/g, "’");

function renderHowOften(host) {
  const ti = S.hoTerm;
  if (!termPage || termPage.ti !== ti) termPage = { ti, tab: termPage ? termPage.tab : 0, open: false, off: new Set(), d: null };
  if (INS.COUNTED) termPage.d = INS.COUNTED[ti];
  host.innerHTML = `<h1 class="title">${esc(INS.dn(ti))}</h1>
    <div class="toprow"><div class="controls">${termPickerHTML({ name: INS.DN[INS.D.terms[ti].term], all: false, cats: true })}</div>
      <div class="chartkey parties" aria-label="Chart key"><span id="wasKey" class="waskey"><i class="psw" aria-hidden="true"></i><span></span></span><span><i class="psw d" aria-hidden="true"></i>Democratic</span><span><i class="psw r" aria-hidden="true"></i>Republican</span></div></div>
    <section class="onesec termcols" id="termcols"><div class="termleft"><div><h2 class="onehead">Used at Least Once</h2>
      <p class="secsub">Share of candidates whose website used the term.</p></div>
      <div class="onechart" id="termchart"></div></div><div id="termbox"></div></section>
    <div id="termtimes"></div>`;
  wireBox($("#termbox"));
  drawCounts();
  if (termPage.d) { drawBox(); return; }
  const at = termPage;
  INS.countedIn.then(() => { if (INS.COUNTED && termPage === at) { at.d = INS.COUNTED[ti]; drawBox(); drawCounts(); } });   // without the file the page is its chart
}

/* Two percentages, each of that party's analyzed candidates over all years. */
const bothParties = k => INS.PARTIES.map((p, i) => { const v = INS.pct1Of(k[i], YEARS.reduce((n, y) => n + INS.group(y, p).n, 0));
  return `<span class="fig2 ${p}" title="${PNAME[p]}"><span class="vh">${PNAME[p]} </span>${v}</span>`; }).join("");

function drawBox() {
  const { d, tab, open } = termPage, rows = [d.words, d.names, d.excluded][tab], names = tab === 1;
  const extra = i => (i < FIRST_ROWS ? "" : " extra");
  const check = (attr, label, k, cls, id) => `<label class="crow2 pick${cls}"><input type="checkbox" ${attr}><span class="box" aria-hidden="true"></span><span class="nm">${label}</span>${bothParties(k)}${INS.PARTIES.map(p =>
    `<span class="fig2 eff ${p}" title="${PNAME[p]}"><span class="vh">${PNAME[p]} effect </span><span data-eff="${id}${p}"></span></span>`).join("")}</label>`;
  const inNames = INS.PARTIES.map(p => YEARS.reduce((n, y) => n + (d.named[y + p] || []).length, 0));
  const list = rows.map(([w, ...k], i) => (names ? check(`data-name="${i}"`, esc(curly(w)), k, extra(i), i) : `<li class="crow2${extra(i)}"><span>${esc(curly(w))}</span>${bothParties(k)}</li>`)).join("");
  const tag = names ? "div" : "ul";
  $("#termcols").classList.toggle("names", names && rows.length > 0);
  $("#termbox").innerHTML = `<div class="tbox${open ? " open" : ""}"><div class="btabs" role="tablist" aria-label="What Counts as This Term">${BOX_TABS.map((t, i) =>
      `<button type="button" role="tab" id="btab${i}" aria-controls="bpane" aria-selected="${i === tab}" tabindex="${i === tab ? 0 : -1}" data-btab="${i}">${t}${i ? ` (${nf([d.words, d.names, d.excluded][i].length)})` : ""}</button>`).join("")}</div>
    <div class="bpane" id="bpane" role="tabpanel" aria-labelledby="btab${tab}">${!rows.length ? `<p class="bnone">None</p>` : `
      ${names && rows.length > SEARCH_ROWS ? `<input type="search" class="bfind" placeholder="Find a Name" aria-label="Find a Name" autocomplete="off">` : ""}
      ${names ? `<div class="crow2 pick chead"><span></span><span></span><span class="two">Used</span><span class="two"><span tabindex="0" data-tip="${EFFECT_TIP}">Effect</span></span></div>` : ""}
      ${names && rows.length > 1 ? check("data-allnames", "All Names", inNames, " all", "all") : ""}
      <div class="blist"><${tag}>${list}</${tag}><p class="bnone" id="bnomatch" hidden>No name matches.</p>
      ${rows.length > FIRST_ROWS ? `<button type="button" class="bmore"></button>` : ""}</div>`}</div></div>`;
  drawOpen();
  drawChecks();
}
function drawOpen() {
  const m = $(".bmore");
  $(".tbox").classList.toggle("open", termPage.open);
  if (m) { m.textContent = termPage.open ? "Show Fewer" : `Show All ${nf($$(".blist .crow2").length)}`; m.setAttribute("aria-expanded", termPage.open); }
}
function drawChecks() {
  $$("[data-name]").forEach(b => { b.checked = !termPage.off.has(+b.dataset.name); });
  const all = $("[data-allnames]");
  if (all) { all.checked = !termPage.off.size; all.indeterminate = termPage.off.size > 0 && termPage.off.size < termPage.d.names.length; }
  $$("[data-eff]").forEach(el => {
    const id = el.dataset.eff.slice(0, -1), p = el.dataset.eff.slice(-1);
    const k = YEARS.reduce((n, y) => n + onlyIn(y + p, id === "all" ? null : +id), 0);
    el.textContent = k ? "−" + (Math.max(1, Math.round(1000 * k / YEARS.reduce((n, y) => n + INS.group(y, p).n, 0))) / 10).toFixed(1) : "0";
    el.parentElement.classList.toggle("none", !k);
  });
}
/* How many sites of one year and party count only because of the name, beside the names already left out; with no name
   given, only because of names. That is how far the share drops without it. */
const EFFECT_TIP = "How many points the share drops\nwithout the name. Candidates who also\nuse the term elsewhere still count.";
const onlyIn = (cell, name) => (termPage.d.named[cell] || []).filter(([outside, ...uses]) => {
  if (outside) return false;
  const ids = uses.filter((_, i) => i % 2 === 0);
  return name === null || (ids.includes(name) && ids.every(i => i === name || termPage.off.has(i)));
}).length;

/* The chart and the tables, for the names that are checked. A site whose every use is in a name left out no longer counts. */
function drawCounts() {
  const { ti, d, off } = termPage, less = {}, host = $("#termchart");
  const table = y => `<table class="times"><caption>${yl(y)}</caption><tbody>${SPANS.map(([a, b], i) => `<tr><th scope="row">${a === b ? a : b === Infinity ? `${a}+` : `${a}–${b}`}</th>${INS.PARTIES.map(p =>
    `<td class="fig2 ${p}" title="${PNAME[p]}"><span class="vh">${PNAME[p]} </span>${INS.pctOf(sites[y + p][i], INS.group(y, p).n)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  const sites = {};   // for each year and party, the sites in each span of times used
  if (d) YEARS.forEach(y => INS.PARTIES.forEach(p => {
    const at = sites[y + p] = SPANS.map(() => 0), named = d.named[y + p] || [];
    const put = (times, n) => { at[SPANS.findIndex(([, b]) => times <= b)] += n; };
    (d.plain[y + p] || []).forEach(([times, n]) => put(times, n));
    named.forEach(([outside, ...uses]) => { let times = outside; for (let i = 0; i < uses.length; i += 2) if (!off.has(uses[i])) times += uses[i + 1]; put(times, 1); });
    less[y + p] = at[0];
    at[0] = INS.group(y, p).n - at.slice(1).reduce((a, b) => a + b, 0);
  }));
  const w = Math.min(host.clientWidth, 800);
  /* A dashed line beside the share: with no name left out, the share without any tagged name, while the list of them is
     open; once one is left out, the share with every name. */
  const was = {}, bare = d && termPage.tab === 1 && !off.size;
  if (bare) YEARS.forEach(y => INS.PARTIES.forEach(p => { was[y + p] = onlyIn(y + p, null); }));
  const wasLabel = bare ? "Without Tagged Names" : "All Names Counted";
  host.innerHTML = INS.lineChart(ti, w, { less, was, wasLabel, names: w >= 640, h: w < 500 ? 290 : 366 });
  $("#wasKey").style.visibility = Object.values(bare ? was : less).some(Boolean) ? "" : "hidden";
  $("#wasKey span").textContent = wasLabel;
  if (d) $("#termtimes").innerHTML = `<section class="onesec"><h2 class="onehead">Total Uses</h2><div class="timesgrid">${YEARS.map(table).join("")}</div></section>`;
}

function wireBox(box) {
  const go = i => { termPage.tab = i; termPage.open = false; drawBox(); drawCounts(); $(`#btab${i}`).focus({ preventScroll: true }); };
  box.addEventListener("click", e => {
    const t = e.target.closest("[data-btab]"), m = e.target.closest(".bmore");
    if (t) go(+t.dataset.btab);
    if (m) { termPage.open = !termPage.open; drawOpen(); if (!termPage.open) m.scrollIntoView({ block: "nearest" }); }
  });
  box.addEventListener("keydown", e => {
    const d = e.target.closest("[data-btab]") && { ArrowRight: 1, ArrowLeft: 2 }[e.key];
    if (d) { e.preventDefault(); go((termPage.tab + d) % 3); }
  });
  box.addEventListener("change", e => {
    const b = e.target, off = termPage.off;
    if (b.dataset.name) off[b.checked ? "delete" : "add"](+b.dataset.name);
    else if ("allnames" in b.dataset) { if (off.size) off.clear(); else termPage.d.names.forEach((_, i) => off.add(i)); }
    else return;
    drawChecks(); drawCounts();
  });
  box.addEventListener("input", e => {
    if (!e.target.matches(".bfind")) return;
    const q = curly(e.target.value.trim().toLowerCase());
    const hits = $$(".blist .crow2", box).filter(r => { r.hidden = !$(".nm", r).textContent.toLowerCase().includes(q); return !r.hidden; });
    $("#bnomatch").hidden = hits.length > 0; $(".bmore").hidden = !!q; $(".blist").scrollTop = 0;
  });
}

/* Why a candidate was not analyzed, by the status the data gives. */
const REASON = { "no website": "No Website Found", "no saved text": "No Saved Text", "under 100 words": "Under 100 Words", excluded: "Not Campaign Content" };
/* The Method tab: who is counted, where the text comes from, which terms are counted and how, and how the count was
   checked. Every figure is computed from the site's own data, so it cannot drift from the charts. */
/* The check by a person: how many sampled uses were read, and how many had the intended meaning. A null shows as a marked blank, and tools/test_method.py stops the site from deploying while one is left. */
const SAMPLE = { read: 346, right: 343 };
function renderMethod(host) {
  const C = INS.D.candidates, is = s => C.filter(c => c.status === s), an = is("analyzed"), out = C.filter(c => c.status !== "analyzed");
  const of = (y, p) => { const g = C.filter(c => c.year === y && c.party === p); return [g.filter(c => c.status === "analyzed").length, g.length]; };
  const cov = YEARS.map(y => `<tr><th scope="row">${y}</th>${INS.PARTIES.map(p => { const [k, n] = of(y, p);
    return `<td>${nf(k)} of ${nf(n)} (${INS.pctOf(k, n)})</td>`; }).join("")}</tr>`).join("");
  const shares = YEARS.flatMap(y => INS.PARTIES.map(p => INS.pctN(...of(y, p))));
  const inc = g => INS.pctOf(g.filter(c => c.inc).length, g.length);
  const all = INS.D.terms.length, shown = INS.D.terms.filter((_, i) => !INS.hidden(i)).length;
  const blank = (v, what) => v === null ? `<mark class="blank">[${what}]</mark>` : v;
  const read = blank(SAMPLE.read === null ? null : nf(SAMPLE.read), "number");
  const right = blank(SAMPLE.read === null || SAMPLE.right === null ? null : `${nf(SAMPLE.right)} (${INS.pct1Of(SAMPLE.right, SAMPLE.read)})`, "number");
  const repo = "https://github.com/Carson-Frost/campaign-website-language";
  const reasons = [
    ["no website", "No usable campaign website was found."],
    ["no saved text", "No saved copy of the website with text on it was found."],
    ["under 100 words", "The saved pages had fewer than 100 words."],
    ["excluded", "The text was not campaign content, such as spam, a parked domain, or only menus."]];
  const sec = (h, body) => `<section class="onesec msec"><h2 class="onehead">${h}</h2>${body}</section>`;
  host.innerHTML = `<h1 class="title">Method</h1>
    ${sec("Candidates on the Ballot", `<p>The project covers the ${nf(C.length)} Democratic and Republican candidates for the U.S. House and Senate on the November ballot in 2020, 2022, 2024, and 2026, as listed by Ballotpedia, without write-ins. A person who ran in more than one of these years counts once for each year.</p>`)}
    ${sec("Finding Each Campaign Website", `<p>Each website address comes from the campaign committee’s filing with the Federal Election Commission. When the filing lists no website, the website linked on the candidate’s Ballotpedia page is used instead.</p>`)}
    ${sec("Collecting the Text", `<p>The text comes from copies saved between January 1 of the election year and election day, almost all from <a href="https://commoncrawl.org/">Common Crawl</a>, with the <a href="https://web.archive.org/">Wayback Machine</a> as a fallback. For every site, the project reads the home page and every page it links to, skipping pages such as donation, shop, event, and news-post pages. A second copy of each 2026 website, saved from the live site on October 2 and 3, 2026, and used only <a href="${repo}/blob/main/results/term_shares_2026_live.csv">as a check</a>, holds just the home page and at most three of the pages it links to.</p>`)}
    ${sec("Candidates Analyzed", `<p>${nf(an.length)} of the ${nf(C.length)} candidates were analyzed. The other ${nf(out.length)} were left out because no website was found, no saved copy of it had text, or the saved text had fewer than 100 words or was not campaign content.</p>
      <table class="hocount mtable"><caption>Candidates Analyzed, Out of Those on the Ballot</caption>
        <thead><tr><th scope="col">Year</th><th scope="col">Democratic</th><th scope="col">Republican</th></tr></thead><tbody>${cov}</tbody></table>
      <table class="hocount mtable mreasons"><caption>Why a Candidate Was Not Analyzed</caption>
        <thead><tr><th scope="col">Reason</th><th scope="col">Candidates</th><th scope="col">Definition</th></tr></thead>
        <tbody>${reasons.map(([s, def]) => `<tr><th scope="row">${REASON[s]}</th><td>${nf(is(s).length)}</td><td>${def}</td></tr>`).join("")}</tbody></table>`)}
    ${sec("Choosing the Terms", `<p>A term is a word, phrase, or group name with a one-line meaning, such as “inflation.” Of the ${nf(all)} terms, 57 were chosen first. The other 118 were added after the first results, when a sample of text from campaign websites was read to identify terms to add.</p>`)}
    ${sec("Counting a Term", `<p>Each term counts its listed word forms, such as union and unionize, and skips phrases where the word means something else, such as credit union. These phrases were found by listing the words that most often come just before and after a term across all websites, and picking out pairings with another meaning that at least two candidates use. A use inside a name, such as the Inflation Reduction Act for “inflation,” still counts when the word keeps its meaning. A website uses a term if it has one counted use or more. <a href="${repo}/blob/main/tools/terms.toml">Every term’s words and skipped phrases</a> are public.</p><figure class="mfig"><img src="img/tagged-names.png" width="1084" height="610" alt="The page for “inflation” with its Tagged tab open: All Names, Inflation Reduction Act, Inflation Expansion Act, Inflation Prevention Act, Inflation and Recession Act, and REIN IN Inflation Act, each with a toggle and the share of Democratic and Republican websites that used it, beside the chart."><figcaption>The list of tagged names on the page for “inflation”</figcaption></figure>`)}
    ${sec("Checking the Counts by Hand", `<p>${read} counted uses, drawn at random, were checked by hand; ${right} had the intended meaning. <a href="${repo}/blob/main/results/hand_check.csv">Every use checked</a> is public.</p>`)}
    ${sec("Testing Differences", `<p>Differences were tested with Fisher’s exact test, with p values adjusted for the number of terms tested by the Benjamini-Hochberg method; a difference is called significant when its adjusted p value is below 0.05.</p>`)}
    ${sec("Limitations", `<ul class="mlist">
      <li>Only ${Math.min(...shares)}% to ${Math.max(...shares)}% of candidates were analyzed, by year and party, and they were more often incumbents (${inc(an)}, against ${inc(out)} of the rest) and winners.</li>
      <li>Longer websites have more chances to use any term.</li>
      <li>The project measures whether a website uses a word, not why. A site that praises unions and one that attacks them count the same.</li>
      <li>The first 57 terms were drawn up before any websites were counted, but the other 118 were added after the first results.</li></ul>`)}
    ${sec("Data and Code", `<p>The code and result tables are on <a href="${repo}">GitHub</a>.</p>`)}`;
}

/* ---------- tooltip ---------- */
function setupTip() {
  const tip = $("#tip");
  const show = el => {
    const t = el.dataset.tip; if (!t) return;
    tip.textContent = t; tip.hidden = false;
    const r = el.getBoundingClientRect();
    let x = r.left, y = r.bottom + 6;
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    if (x + tw > innerWidth - 8) x = Math.max(8, innerWidth - 8 - tw);
    if (y + th > innerHeight - 8) y = Math.max(8, r.top - th - 6);
    tip.style.left = x + "px"; tip.style.top = y + "px";
  };
  const hide = () => { tip.hidden = true; };
  document.addEventListener("pointerover", e => { const el = e.target.closest("[data-tip]"); if (el) show(el); });
  document.addEventListener("pointerout", e => { if (e.target.closest("[data-tip]")) hide(); });
  document.addEventListener("focusin", e => { const el = e.target.closest("[data-tip]"); if (el) show(el); });
  document.addEventListener("click", e => {
    const el = e.target.closest("[data-tip]");
    if (el) show(el); else hide();
  });
  document.addEventListener("focusout", hide);
  document.addEventListener("scroll", hide, { passive: true });
  document.addEventListener("keydown", e => { if (e.key === "Escape") hide(); });
}

/* ---------- wiring ---------- */
function setup() {
  /* Closes every open menu but the one in `keep`, and returns the button of one it closed. */
  function closeMenus(keep) {
    let closed = null;
    $$(".cat-picker").forEach(pk => {
      const m = pk.querySelector(".cat-menu"), b = pk.querySelector(".cat-btn");
      if (pk === keep || m.hidden) return;
      m.hidden = true; b.setAttribute("aria-expanded", "false"); closed = b;
    });
    return closed;
  }
  document.addEventListener("click", e => {
    closeMenus(e.target.closest(".cat-picker"));
    const btn = e.target.closest("#catBtn");
    if (btn) {
      e.preventDefault();
      const m = $("#catMenu");
      if (!m) return;
      const open = !m.hidden;
      m.hidden = open;
      btn.setAttribute("aria-expanded", String(!open));
      if (!open) {
        const cur = m.querySelector(".cat-opt.on") || m.querySelector(".cat-opt");
        if (cur) cur.focus();
      }
      return;
    }
    const tbtn = e.target.closest("#termBtn");
    if (tbtn) {
      e.preventDefault();
      const m = $("#termMenu");
      if (!m) return;
      const open = !m.hidden;
      m.hidden = open;
      tbtn.setAttribute("aria-expanded", String(!open));
      if (!open) { const inp = $("#termFilterInput"); if (inp) inp.focus(); }
      return;
    }
    const sbtn = e.target.closest("#sortBtn");
    if (sbtn) {
      e.preventDefault();
      const m = $("#sortMenu");
      if (!m) return;
      const open = !m.hidden;
      m.hidden = open;
      sbtn.setAttribute("aria-expanded", String(!open));
      if (!open) {
        const cur = m.querySelector(".cat-opt.on") || m.querySelector(".cat-opt");
        if (cur) cur.focus();
      }
      return;
    }
    const opt = e.target.closest(".cat-opt");
    if (opt) {
      e.preventDefault();
      if (opt.dataset.gsort) {
        S.gridSort = opt.dataset.gsort;
        const m = $("#sortMenu"), b = $("#sortBtn");
        if (m) m.hidden = true;
        if (b) b.setAttribute("aria-expanded", "false");
        INS.commit({ push: true, focus: "#sortBtn" });
        return;
      }
      if (opt.dataset.term !== undefined) {
        if (S.tab === "howoften") { const ti = INS.D.terms.findIndex(t => INS.DN[t.term] === opt.dataset.term); if (ti >= 0) S.hoTerm = ti; }
        else { query = opt.dataset.term; if (apart()) S.topics = new Set(); }
        const m = $("#termMenu"), b = $("#termBtn");
        if (m) m.hidden = true;
        if (b) b.setAttribute("aria-expanded", "false");
        INS.commit({ push: true, focus: "#termBtn" });
        return;
      }
      const slug = opt.dataset.cat;
      S.topics = slug ? new Set([slug]) : new Set();
      if (apart()) query = "";
      closeMenus();
      INS.commit({ push: true, focus: "#catBtn" });
      return;
    }
  });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") {
      const b = closeMenus(); if (b) { b.focus(); return; }
    }
    if ((e.key === "ArrowDown" || e.key === "ArrowUp") && e.target.classList.contains("cat-opt")) {
      e.preventDefault();
      const opts = [...$("#catMenu").querySelectorAll(".cat-opt")];
      const i = opts.indexOf(e.target);
      const j = (i + (e.key === "ArrowDown" ? 1 : opts.length - 1)) % opts.length;
      opts[j].focus();
      return;
    }
    if ((e.key === "Enter" || e.key === " ") && e.target.classList.contains("cat-opt")) {
      e.preventDefault();
      e.target.click();
      return;
    }
  }, true);
  const narrowTerms = () => {
    const inp = $("#termFilterInput"), on = $("#termMenu .tcat.on"), list = $("#termMenu .term-list");
    if (!inp || !list) return;
    const v = inp.value.trim().toLowerCase(), c = on ? on.dataset.tcat : "";
    [...list.querySelectorAll(".term-opt")].forEach(li => {
      const label = li.textContent.toLowerCase();
      li.hidden = (!!v && !label.includes(v)) || (!!c && !(li.dataset.cats || "").split(" ").includes(c));
    });
  };
  document.addEventListener("input", e => { if (e.target.id === "termFilterInput") narrowTerms(); });
  /* A category in the Term menu's left column narrows its list; the menu stays open. */
  document.addEventListener("click", e => {
    const b = e.target.closest("[data-tcat]"); if (!b) return;
    $$("#termMenu .tcat").forEach(x => { const on = x === b; x.classList.toggle("on", on); x.setAttribute("aria-pressed", String(on)); });
    narrowTerms();
  });
}

/* ---------- the shell ---------- */
function titleFocus() { const h = $("#view h1"); if (h) { h.tabIndex = -1; h.focus({ preventScroll: true }); } }

/* The tabs are written in index.html and only marked here: a link replaced between a press and its release loses the click. */
function markTab() {
  const at = ["explorer", "howoften", "method"].indexOf(S.tab);
  [...$("#tabs").children].forEach((a, i) => { if (i === at) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
}

INS.render = (o = {}) => {
  lastKey = INS.addressFor();
  document.title = S.tab === "howoften" && S.hoTerm !== undefined ? INS.dn(S.hoTerm).replace(/[“”]/g, "") + " · Campaign Website Language" : "Campaign Website Language";
  $("#tabs").children[1].setAttribute("href", "#/t/" + INS.tslug(S.hoTerm !== undefined ? S.hoTerm : INS.TERM_BY_SLUG["health-care"]));
  markTab();
  if (S.tab !== "howoften") termPage = null;   // a term opened again starts with every name counted
  ({ howoften: renderHowOften, method: renderMethod }[S.tab] || renderTable)($("#view"));
  if (o.focus) { const el = $(o.focus); if (el) el.focus(); }
};

function wire() {
  /* A chart in the grid opens its term, as the Term menu does. */
  const pick = el => { S.tab = "howoften"; S.hoTerm = +el.dataset.pick; INS.commit({ push: true }); scrollTo(0, 0); };
  document.addEventListener("click", e => {
    const f = e.target.closest("[data-pick]"); if (f) { e.preventDefault(); pick(f); return; }
  });
  document.addEventListener("keydown", e => { const f = e.target.closest && e.target.closest("[data-pick]"); if (f && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); pick(f); } });
  $("#skip").addEventListener("click", e => {
    e.preventDefault();
    const h = $("#view h1"); if (h) { h.tabIndex = -1; h.focus(); }
  });
  window.addEventListener("hashchange", () => {
    const before = lastKey;
    const a = document.activeElement, again = a && a.id ? "#" + a.id : "";
    INS.readAddress();
    if (apart()) query = "";
    const now = INS.addressFor();
    INS.render();
    // a new view, reached by a link, starts at its title, so focus is never left on the page behind
    if (now.split("?")[0] !== before.split("?")[0]) { window.scrollTo(0, 0); titleFocus(); }
    else if (now !== before && again) { const el = $(again); if (el) el.focus({ preventScroll: true }); }   // the same view, with another category or sort
  });
  let rt, lastW = innerWidth;
  window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (innerWidth !== lastW) { lastW = innerWidth; INS.render(); } }, 150); });
}

(async () => {
  // before the data is in, the page already shows its tabs, and Overview its title
  INS.readAddress();
  markTab();
  if (/^#?\/?$/.test(location.hash)) $("#view").innerHTML = OVERVIEW_HEAD;
  await INS.init();
  setup(); setupTip(); wire();
  INS.readAddress();
  /* The charts measure each label in the page's own faces, so every face is loaded before the first drawing: a first load
     lays a view out as a later one does. */
  await Promise.all(["400", "500", "600", "700"].map(w => document.fonts.load(`${w} 16px "IBM Plex Sans"`)));
  await document.fonts.ready;
  if (S.tab === "howoften") await INS.countedIn;   // a term is drawn whole, not its chart first
  INS.render();
  document.documentElement.dataset.ready = "1";
})();
})();
