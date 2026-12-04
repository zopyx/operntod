/* OPERNTOD — Leichenhaus-Register. Vanilla JS, keine Abhängigkeiten. */
(function () {
  "use strict";
  const D = window.OPERNTOD;
  const CASES = D.cases;
  const CAUSES = D.causes;
  const EPOCHS = D.epochs;
  const AGES = D.ages;

  /* Eigene Palette: Theaterblut statt Corporate-Blau */
  const CC = {
    mord: "#b3181f",
    suizid: "#6b4a8f",
    hinrichtung: "#b8863b",
    natur: "#4e8c74",
    unfall: "#3f7fa8",
    uebernatuerlich: "#7d6f58",
    unklar: "#5d564c",
  };
  const color = (k) => CC[k] || CAUSES[k] && CAUSES[k].color || "#666";
  const SEXES = [
    { key: "w", label: "weiblich", color: "#b4657a", skull: "☠" },
    { key: "m", label: "männlich", color: "#6d88ab", skull: "☠" },
    { key: "x", label: "ohne Zuordnung", color: "#6f6555", skull: "☠" },
  ];
  const nf = new Intl.NumberFormat("de-DE");

  const state = {
    causes: new Set(), epochs: new Set(), sexes: new Set(), ages: new Set(),
    q: "", onlySolid: false, sort: "year", dir: 1,
  };

  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const el = (tag, cls, txt) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt != null) n.textContent = txt;
    return n;
  };
  const pctOf = (n, total) => (total ? Math.round((n / total) * 1000) / 10 : 0);
  const pct = (n, total) => {
    if (!total) return "0";
    const v = (n / total) * 100;
    return v > 0 && v < 1 ? "<1" : String(Math.round(v));
  };

  /* ---------- Filterlogik ---------- */
  function match(c, o) {
    o = o || {};
    if (state.onlySolid && c.certainty !== "belegt") return false;
    if (!o.ignoreEpoch && state.epochs.size && !state.epochs.has(c.epoch)) return false;
    if (!o.ignoreCause && state.causes.size && !state.causes.has(c.cause)) return false;
    if (!o.ignoreSex && state.sexes.size && !state.sexes.has(c.sex)) return false;
    if (!o.ignoreAge && state.ages.size && !state.ages.has(c.age)) return false;
    if (state.q) {
      const hay = (c.figure + " " + c.opera + " " + c.composer + " " + c.detail + " " + c.year).toLowerCase();
      if (!hay.includes(state.q)) return false;
    }
    return true;
  }
  const filtered = (o) => CASES.filter((c) => match(c, o));
  const counts = (dim) => {
    const ignore = { ignoreEpoch: dim === "epoch", ignoreCause: dim === "cause", ignoreSex: dim === "sex", ignoreAge: dim === "age" };
    const m = {};
    filtered(ignore).forEach((c) => { m[c[dim]] = (m[c[dim]] || 0) + 1; });
    return m;
  };
  function toggle(set, k) { set.has(k) ? set.delete(k) : set.add(k); }

  /* ---------- Marken (Filter) ---------- */
  function mark(label, n, col, active, cb) {
    const b = el("button", "mk");
    b.type = "button";
    b.setAttribute("aria-pressed", active ? "true" : "false");
    if (col) { const d = el("span", "d"); d.style.background = col; b.appendChild(d); }
    b.appendChild(document.createTextNode(label));
    b.appendChild(el("span", "n", n));
    if (!n && !active) b.style.opacity = ".4";
    b.addEventListener("click", cb);
    return b;
  }

  function buildMarks() {
    const ce = counts("epoch");
    const ebox = $("#f-epoch"); ebox.innerHTML = "";
    EPOCHS.forEach((e) => ebox.appendChild(mark(e.label, ce[e.key] || 0, null, state.epochs.has(e.key), () => { toggle(state.epochs, e.key); render(); })));

    const cc = counts("cause");
    const cbox = $("#f-cause"); cbox.innerHTML = "";
    Object.entries(CAUSES).forEach(([k, v]) => cbox.appendChild(mark(v.short || v.label, cc[k] || 0, color(k), state.causes.has(k), () => { toggle(state.causes, k); render(); })));

    const cs = counts("sex");
    const sbox = $("#f-sex"); sbox.innerHTML = "";
    SEXES.forEach((s) => sbox.appendChild(mark(s.label, cs[s.key] || 0, s.color, state.sexes.has(s.key), () => { toggle(state.sexes, s.key); render(); })));

    const ca = counts("age");
    const abox = $("#f-age"); abox.innerHTML = "";
    AGES.forEach((a) => abox.appendChild(mark(a.label, ca[a.key] || 0, null, state.ages.has(a.key), () => { toggle(state.ages, a.key); render(); })));
  }

  /* ---------- Kennzahlen ---------- */
  function renderKPIs() {
    const f = filtered();
    const years = f.map((c) => c.year);
    const rows = [
      { v: nf.format(f.length), l: "Tote in der Auswahl", hot: true },
      { v: nf.format(new Set(f.map((c) => c.opera)).size), l: "Opern" },
      { v: nf.format(new Set(f.map((c) => c.composer)).size), l: "Komponisten" },
      { v: years.length ? Math.min.apply(null, years) + "–" + Math.max.apply(null, years) : "–", l: "Uraufführungen" },
    ];
    const box = $("#kpis"); box.innerHTML = "";
    rows.forEach((r) => {
      const d = el("div", "kpi");
      d.appendChild(el("b", null, r.v));
      d.appendChild(el("span", null, r.l));
      if (r.hot) d.firstChild.style.color = "var(--blood2)";
      box.appendChild(d);
    });
  }

  /* ---------- Sarg-Diagramm ---------- */
  function renderCauses() {
    const base = filtered({ ignoreCause: true });
    const total = base.length;
    const rows = Object.keys(CAUSES).map((k) => ({
      k, label: (CAUSES[k].label || CAUSES[k].short || k), n: base.filter((c) => c.cause === k).length,
    })).sort((a, b) => b.n - a.n);
    const max = Math.max(1, ...rows.map((r) => r.n));
    const box = $("#ch-cause"); box.innerHTML = "";

    rows.forEach((r) => {
      const b = el("button", "coffin");
      b.type = "button";
      b.setAttribute("aria-pressed", state.causes.has(r.k) ? "true" : "false");
      b.title = r.label + ": " + r.n + " Fälle (" + pct(r.n, total) + " %)";
      if (state.causes.size && !state.causes.has(r.k)) b.classList.add("dim");

      b.appendChild(el("span", "lb", r.label));
      const track = el("span", "track");
      const bar = el("span", "bar");
      bar.style.background = color(r.k);
      bar.style.width = Math.max(2, (r.n / max) * 100) + "%";
      track.appendChild(bar);
      b.appendChild(track);
      const num = el("span", "num", nf.format(r.n));
      num.appendChild(el("i", null, pct(r.n, total) + " %"));
      b.appendChild(num);

      b.addEventListener("click", () => { toggle(state.causes, r.k); render(); });
      box.appendChild(b);
    });
  }

  /* ---------- Geschlecht ---------- */
  function renderSex() {
    const base = filtered({ ignoreSex: true });
    const total = base.length;
    const box = $("#ch-sex"); box.innerHTML = "";
    const split = el("div", "split");
    const leg = el("div", "split-legend");

    SEXES.forEach((s) => {
      const n = base.filter((c) => c.sex === s.key).length;
      if (!n) return;
      const h = el("div", "half");
      h.style.flex = n + " 1 0";
      h.style.background = "linear-gradient(180deg," + s.color + "cc," + s.color + "55)";
      h.style.borderTop = "2px solid " + s.color;
      h.title = s.label + ": " + n + " (" + pct(n, total) + " %)";
      h.appendChild(el("span", "skull", s.skull));
      const share = total ? n / total : 0;
      if (share >= 0.08) {
        h.appendChild(el("b", null, pct(n, total) + " %"));
        h.appendChild(el("span", null, s.label));
      }
      split.appendChild(h);

      const item = el("span");
      const d = el("i"); d.style.background = s.color;
      item.append(d, document.createTextNode(s.label + " " + n));
      leg.appendChild(item);
    });

    box.appendChild(split);
    box.appendChild(leg);
  }

  /* ---------- Alter ---------- */
  function renderAges() {
    const base = filtered({ ignoreAge: true });
    const total = base.length;
    /* "nicht bestimmbar" steht nicht als Balken: zwei Maßstäbe in einer Grafik wären eine Lüge */
    const rows = AGES.filter((a) => a.key !== "?").map((a) => ({ ...a, n: base.filter((c) => c.age === a.key).length }));
    const unknown = base.filter((c) => c.age === "?").length;
    const max = Math.max(1, ...rows.map((r) => r.n));
    const known = total - unknown;

    $("#age-note").textContent = total
      ? "Bestimmbar bei " + known + " von " + total + " Fällen (" + Math.round((known / total) * 100) + " %). " +
        nf.format(unknown) + " Fälle ohne Altersangabe stehen hier nicht als Balken — sie würden jeden anderen Maßstab erschlagen."
      : "";

    const box = $("#ch-age"); box.innerHTML = "";
    rows.forEach((r) => {
      const row = el("div", "arow" + (r.key === "?" ? " q" : ""));
      row.appendChild(el("span", null, r.label));
      const t = el("span", "at");
      const f = el("span", "af");
      f.style.width = (r.n ? Math.max(2, (r.n / max) * 100) : 0) + "%";
      t.appendChild(f);
      row.appendChild(t);
      row.appendChild(el("span", "an", nf.format(r.n)));
      box.appendChild(row);
    });
  }

  /* ---------- Epochenstapel ---------- */
  function renderStack() {
    const base = filtered({ ignoreCause: true });
    const box = $("#ch-epoch"); box.innerHTML = "";
    const totals = EPOCHS.map((e) => base.filter((c) => c.epoch === e.key));
    const maxTotal = Math.max(1, ...totals.map((t) => t.length));

    EPOCHS.forEach((e, i) => {
      const cases = totals[i];
      const wrap = el("div");
      const stack = el("div", "col-stack");
      Object.keys(CAUSES).forEach((k) => {
        const n = cases.filter((c) => c.cause === k).length;
        if (!n) return;
        const seg = el("div", "seg");
        seg.style.height = (n / maxTotal * 100) + "%";
        seg.style.background = color(k);
        seg.title = e.label + " · " + (CAUSES[k].label || k) + ": " + n;
        stack.appendChild(seg);
      });
      wrap.appendChild(stack);
      const meta = el("div", "col-meta");
      meta.appendChild(el("b", null, nf.format(cases.length)));
      meta.appendChild(document.createTextNode(e.label));
      const sm = el("span", null, " " + e.span);
      meta.appendChild(sm);
      wrap.appendChild(meta);
      wrap.title = e.label + ": " + cases.length + " Fälle";
      box.appendChild(wrap);
    });
  }

  /* ---------- Register ---------- */
  function sorted(list) {
    const key = state.sort, dir = state.dir;
    const val = (c) => key === "cause" ? (CAUSES[c.cause] ? CAUSES[c.cause].label : c.cause) : c[key];
    return list.slice().sort((a, b) => {
      const x = val(a), y = val(b);
      if (x === y) return a.year - b.year;
      return (x > y ? 1 : -1) * dir;
    });
  }

  function tag(c) {
    const card = el("article", "tag");

    const head = el("div", "tag-head");
    const left = el("div");
    left.appendChild(el("p", "fig", c.figure));
    const op = el("p", "op");
    op.appendChild(el("em", null, c.opera));
    op.appendChild(document.createTextNode(" · " + c.composer + " · " + c.year));
    left.appendChild(op);
    head.appendChild(left);

    const badge = el("span", "cause", (CAUSES[c.cause] && (CAUSES[c.cause].short || CAUSES[c.cause].label)) || c.cause);
    badge.style.color = color(c.cause);
    head.appendChild(badge);
    card.appendChild(head);

    const meta = el("div", "meta");
    meta.appendChild(el("span", null, c.sex === "w" ? "weiblich" : c.sex === "m" ? "männlich" : "ohne Zuordnung"));
    meta.appendChild(el("span", null, "Alter: " + (c.age === "?" ? "nicht bestimmbar" : c.age)));
    if (c.detail) meta.appendChild(el("span", null, c.detail));
    card.appendChild(meta);

    const det = el("details");
    det.appendChild(el("summary", null, "Beleg und Quelle"));
    const q = el("blockquote", null, "„" + c.evidence + "“");
    det.appendChild(q);
    if (c.evidence2) det.appendChild(el("blockquote", null, "„" + c.evidence2 + "“"));
    const src = el("span", "src");
    const a = el("a", null, "→ " + c.sourceTitle + " (" + (c.sourceKind || "Quelle") + ")");
    a.href = c.source; a.target = "_blank"; a.rel = "noopener noreferrer";
    src.appendChild(a);
    det.appendChild(src);
    if (c.vorgeschichte) det.appendChild(el("p", "note", "Der Tod liegt vor der Handlung: Die Figur stirbt in der Vorgeschichte, nicht auf der Bühne."));
    if (c.certainty !== "belegt") det.appendChild(el("p", "note", "Als strittig geführt: Die Quelle lässt die Deutung offen."));
    card.appendChild(det);

    const stamped = (c.certainty !== "belegt") || c.vorgeschichte;
    if (stamped) card.style.paddingBottom = "42px";
    if (c.certainty !== "belegt") card.appendChild(el("span", "stamp", "strittig"));
    if (c.vorgeschichte) card.appendChild(el("span", "stamp pre", "vor der Handlung"));
    return card;
  }

  function renderRegister() {
    const f = sorted(filtered());
    const box = $("#tags"); box.innerHTML = "";
    f.forEach((c) => box.appendChild(tag(c)));
    $("#empty").hidden = f.length > 0;
    $("#reg-sub").textContent = nf.format(f.length) + " Fälle · " +
      nf.format(new Set(f.map((c) => c.opera)).size) + " Opern · " +
      nf.format(new Set(f.map((c) => c.source)).size) + " Quellen";
    $("#src-count").textContent = nf.format(new Set(filtered().map((c) => c.source)).size);
  }

  /* ---------- Vergleich ---------- */
  function fillCompare() {
    const dim = $("#cmp-dim").value;
    const opts = dim === "epoch" ? EPOCHS.map((e) => ({ k: e.key, l: e.label }))
      : dim === "cause" ? Object.keys(CAUSES).map((k) => ({ k, l: CAUSES[k].short || CAUSES[k].label }))
      : SEXES.map((s) => ({ k: s.key, l: s.label }));
    /* Voreinstellung: die beiden größten Gruppen, nicht die ersten zwei im Alphabet */
    const cnt = {};
    CASES.forEach((c) => { const k = String(c[dim]); cnt[k] = (cnt[k] || 0) + 1; });
    const bySize = opts.slice().sort((x, y) => (cnt[y.k] || 0) - (cnt[x.k] || 0));
    ["#cmp-a", "#cmp-b"].forEach((sel, i) => {
      const s = $(sel), prev = s.value;
      s.innerHTML = "";
      opts.forEach((o) => { const op = el("option", null, o.l); op.value = o.k; s.appendChild(op); });
      s.value = opts.some((o) => o.k === prev) ? prev : bySize[Math.min(i, bySize.length - 1)].k;
    });
  }

  function renderCompare() {
    const dim = $("#cmp-dim").value;
    const A = $("#cmp-a").value, B = $("#cmp-b").value;
    const base = CASES.filter((c) => (state.onlySolid ? c.certainty === "belegt" : true));
    const gA = base.filter((c) => String(c[dim]) === A);
    const gB = base.filter((c) => String(c[dim]) === B);
    const share = (g, pred) => g.length ? (g.filter(pred).length / g.length) * 100 : 0;

    const metrics = [
      ["Fälle", (g) => g.length, (v) => nf.format(v)],
      ["Anteil Mord", (g) => share(g, (c) => c.cause === "mord"), (v) => pctOf(v, 100) + " %"],
      ["Anteil Suizid", (g) => share(g, (c) => c.cause === "suizid"), (v) => pctOf(v, 100) + " %"],
      ["Anteil natürlich", (g) => share(g, (c) => c.cause === "natur"), (v) => pctOf(v, 100) + " %"],
      ["Anteil weiblich", (g) => share(g, (c) => c.sex === "w"), (v) => pctOf(v, 100) + " %"],
      ["Alter bestimmbar", (g) => share(g, (c) => c.age !== "?"), (v) => pctOf(v, 100) + " %"],
      ["Median UA-Jahr", (g) => {
        if (!g.length) return 0;
        const ys = g.map((c) => c.year).sort((a, b) => a - b);
        return ys[Math.floor(ys.length / 2)];
      }, (v) => String(v)],
    ];

    const box = $("#cmp-body"); box.innerHTML = "";
    [gA, gB].forEach((g) => {
      const col = el("div", "cmp-col");
      const title = dim === "epoch" ? (EPOCHS.find((e) => e.key === (g === gA ? A : B)) || {}).label
        : dim === "cause" ? ((CAUSES[g === gA ? A : B] || {}).label)
        : (SEXES.find((s) => s.key === (g === gA ? A : B)) || {}).label;
      col.appendChild(el("h4", null, title || "—"));
      col.appendChild(el("div", "small", nf.format(g.length) + " Fälle in diesem Korpus"));
      metrics.slice(1).forEach(([label, get, fmt]) => {
        const row = el("div", "metric");
        row.appendChild(el("span", null, label));
        row.appendChild(el("b", null, fmt(get(g))));
        col.appendChild(row);
      });
      box.appendChild(col);
    });
  }

  /* ---------- Hash ---------- */
  function syncHash() {
    const p = new URLSearchParams();
    if (state.epochs.size) p.set("e", [...state.epochs].join(","));
    if (state.causes.size) p.set("c", [...state.causes].join(","));
    if (state.sexes.size) p.set("s", [...state.sexes].join(","));
    if (state.ages.size) p.set("a", [...state.ages].join(","));
    if (state.q) p.set("q", state.q);
    if (state.onlySolid) p.set("v", "1");
    const h = p.toString();
    history.replaceState(null, "", h ? "#" + h : location.pathname + location.search);
  }
  function readHash() {
    if (!location.hash) return;
    const p = new URLSearchParams(location.hash.slice(1));
    (p.get("e") || "").split(",").filter(Boolean).forEach((k) => state.epochs.add(k));
    (p.get("c") || "").split(",").filter(Boolean).forEach((k) => state.causes.add(k));
    (p.get("s") || "").split(",").filter(Boolean).forEach((k) => state.sexes.add(k));
    (p.get("a") || "").split(",").filter(Boolean).forEach((k) => state.ages.add(k));
    if (p.get("q")) { state.q = p.get("q").toLowerCase(); $("#q").value = p.get("q"); }
    if (p.get("v") === "1") { state.onlySolid = true; $("#only-solid").checked = true; }
  }

  /* ---------- Render ---------- */
  function render() {
    buildMarks();
    renderKPIs();
    renderCauses();
    renderSex();
    renderAges();
    renderStack();
    renderRegister();
    renderCompare();
    syncHash();
  }

  /* ---------- Events ---------- */
  let qt;
  $("#q").addEventListener("input", (e) => {
    clearTimeout(qt);
    const v = e.target.value.trim().toLowerCase();
    qt = setTimeout(() => { state.q = v; render(); }, 130);
  });
  $("#only-solid").addEventListener("change", (e) => { state.onlySolid = e.target.checked; render(); });
  $("#reset").addEventListener("click", () => {
    state.causes.clear(); state.epochs.clear(); state.sexes.clear(); state.ages.clear();
    state.q = ""; state.onlySolid = false;
    $("#q").value = ""; $("#only-solid").checked = false;
    render();
  });
  $$("#sortbar button").forEach((b) => b.addEventListener("click", () => {
    const k = b.dataset.sort;
    if (state.sort === k) state.dir *= -1; else { state.sort = k; state.dir = 1; }
    $$("#sortbar button").forEach((o) => o.classList.toggle("on", o === b));
    renderRegister();
  }));
  $("#cmp-dim").addEventListener("change", () => { fillCompare(); renderCompare(); });
  $("#cmp-a").addEventListener("change", renderCompare);
  $("#cmp-b").addEventListener("change", renderCompare);

  /* ---------- Start ---------- */
  const S = D.stats;
  $("#gen").textContent = "Stand " + D.generated;
  $("#gen2").textContent = D.generated;
  $("#sf-cases").textContent = nf.format(S.cases);
  $("#sf-operas").textContent = nf.format(S.operas);
  $("#age-known").textContent = nf.format(S.cases - S.ageUnknown);
  $("#age-total").textContent = nf.format(S.cases);
  $("#ep-rom").textContent = nf.format((S.epochCounts && S.epochCounts.romantik) || 0);

  (function corpus() {
    const box = $("#corpus");
    if (!box) return;
    const rows = [
      ["Fälle im Register", nf.format(S.cases)],
      ["Opern", nf.format(S.operas)],
      ["Komponisten", nf.format(S.composers)],
      ["Uraufführungen", S.first + "–" + S.last],
      ["geprüfte Kandidaten", nf.format(S.screened)],
      ["verworfen (ohne Beleg)", nf.format(S.dropped)],
      ["als strittig geführt", nf.format(S.certainty_flagged)],
      ["vor der Handlung", nf.format(S.vorgeschichte || 0)],
      ["Alter unbekannt", nf.format(S.ageUnknown)],
    ];
    rows.forEach(([l, v]) => { box.appendChild(el("span", null, l)); box.appendChild(el("b", null, v)); });
  })();

  readHash();
  fillCompare();
  render();
})();
