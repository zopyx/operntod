/* OPERNTOD — Leichenhaus-Register. Vanilla JS, keine Abhängigkeiten. */
(function () {
  "use strict";
  const D = window.OPERNTOD;
  const CASES = D.cases;
  const CAUSES = D.causes;
  const EPOCHS = D.epochs;
  const GENRES = [
    { key: "oper", label: "Oper" }, { key: "operette", label: "Operette" },
    { key: "zarzuela", label: "Zarzuela" }, { key: "singspiel", label: "Singspiel" },
    { key: "musical", label: "Musical" },
  ];
  const AGES = D.ages;

  /* Eigene Palette: Theaterblut statt Corporate-Blau */
  /* Farben kommen aus CSS-Variablen — so wechseln sie mit dem Theme. */
  const CC = {
    mord: "var(--c-mord)",
    suizid: "var(--c-suizid)",
    hinrichtung: "var(--c-hinrichtung)",
    natur: "var(--c-natur)",
    unfall: "var(--c-unfall)",
    uebernatuerlich: "var(--c-uebernatuerlich)",
    unklar: "var(--c-unklar)",
  };
  const color = (k) => CC[k] || CAUSES[k] && CAUSES[k].color || "#666";
  const SEXES = [
    { key: "w", label: "weiblich", color: "var(--s-w)", skull: "☠" },
    { key: "m", label: "männlich", color: "var(--s-m)", skull: "☠" },
    { key: "x", label: "ohne Zuordnung", color: "var(--s-x)", skull: "☠" },
  ];
  const nf = new Intl.NumberFormat("de-DE");

  const state = {
    causes: new Set(), epochs: new Set(), genres: new Set(), sexes: new Set(), ages: new Set(),
    q: "", composerQ: "", titleQ: "", worksGroup: "alpha", allWorks: false,
    onlySolid: false, sort: "year", dir: 1,
    toYear: null, playing: false, sound: false,
  };
  const Y_MIN = Math.min.apply(null, CASES.map((c) => c.year));
  const Y_MAX = Math.max.apply(null, CASES.map((c) => c.year));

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
    if (!o.ignoreYear && state.toYear != null && c.year > state.toYear) return false;
    if (!o.ignoreEpoch && state.epochs.size && !state.epochs.has(c.epoch)) return false;
    if (state.genres.size && !state.genres.has(c.genre || "oper")) return false;
    if (!o.ignoreCause && state.causes.size && !state.causes.has(c.cause)) return false;
    if (!o.ignoreSex && state.sexes.size && !state.sexes.has(c.sex)) return false;
    if (!o.ignoreAge && state.ages.size && !state.ages.has(c.age)) return false;
    if (state.q) {
      const hay = (c.figure + " " + c.opera + " " + c.composer + " " + c.detail + " " + c.year).toLowerCase();
      if (!hay.includes(state.q)) return false;
    }
    if (!o.ignoreComposer && state.composerQ && !c.composer.toLowerCase().includes(state.composerQ)) return false;
    if (!o.ignoreTitle && state.titleQ && !c.opera.toLowerCase().includes(state.titleQ)) return false;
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

    const cg = counts("genre");
    const gbox = $("#f-genre");
    if (gbox) {
      gbox.innerHTML = "";
      GENRES.forEach((g) => {
        const n = cg[g.key] || 0;
        if (!n && g.key !== "oper") return;
        gbox.appendChild(mark(g.label, n, null, state.genres.has(g.key),
          () => { toggle(state.genres, g.key); render(); }));
      });
    }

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

  /* ---------- Komponistenliste ---------- */
  function sortName(n) {
    return String(n).replace(/\s*\(.*\)\s*$/, "").split(/\s+/).pop().toLowerCase();
  }

  function buildComposerList() {
    const base = filtered({ ignoreComposer: true, ignoreTitle: true });
    const cnt = new Map(), ops = new Map();
    base.forEach((c) => {
      cnt.set(c.composer, (cnt.get(c.composer) || 0) + 1);
      if (!ops.has(c.composer)) ops.set(c.composer, new Set());
      ops.get(c.composer).add(c.opera);
    });
    const names = Array.from(cnt.keys()).sort((a, b) => sortName(a).localeCompare(sortName(b), "de"));
    const frag = document.createDocumentFragment();
    names.forEach((n) => {
      const o = document.createElement("option");
      o.value = n;
      o.label = cnt.get(n) + " Fälle · " + ops.get(n).size + " Opern";
      frag.appendChild(o);
    });
    const list = $("#composer-list");
    list.innerHTML = "";
    list.appendChild(frag);
    $("#composer-clear").hidden = !state.composerQ;

    /* Titel-Vorschläge: Operntitel mit Komponist und Jahr als Zusatz */
    const byTitle = new Map();
    filtered({ ignoreTitle: true }).forEach((c) => {
      if (!byTitle.has(c.opera)) byTitle.set(c.opera, { composer: c.composer, year: c.year, n: 0 });
      byTitle.get(c.opera).n += 1;
    });
    const titles = Array.from(byTitle.keys()).sort((a, b) => a.localeCompare(b, "de"));
    const tfrag = document.createDocumentFragment();
    titles.forEach((t) => {
      const v = byTitle.get(t);
      const o = document.createElement("option");
      o.value = t;
      o.label = v.composer + " · " + v.year;
      tfrag.appendChild(o);
    });
    const tlist = $("#title-list");
    tlist.innerHTML = "";
    tlist.appendChild(tfrag);
    $("#title-clear").hidden = !state.titleQ;

    const hitC = names.filter((n) => n.toLowerCase().includes(state.composerQ));
    const hitT = titles.filter((n) => n.toLowerCase().includes(state.titleQ));
    const parts = [];
    if (state.composerQ) parts.push(hitC.length + " Komponist" + (hitC.length === 1 ? "" : "en"));
    if (state.titleQ) parts.push(hitT.length + " Titel");
    $("#composer-hint").textContent = parts.length
      ? parts.join(" · ") + " in der Auswahl"
      : "Titel und Komponist filtern Register und Werke. Vorschläge zählen die Fälle.";
  }

  /* ---------- Werke-Übersicht ---------- */
  const EPOCH_BOUNDS = [[1750, "barock"], [1800, "klassik"], [1900, "romantik"], [1950, "moderne"], [9999, "gegenwart"]];
  function epochOf(y) {
    for (let i = 0; i < EPOCH_BOUNDS.length; i++) if (y < EPOCH_BOUNDS[i][0]) return EPOCH_BOUNDS[i][1];
    return "gegenwart";
  }
  let caseByOpera = null;
  function caseIndex() {
    if (!caseByOpera) {
      caseByOpera = new Map();
      CASES.forEach((c) => { if (!caseByOpera.has(c.opera)) caseByOpera.set(c.opera, c); });
    }
    return caseByOpera;
  }

  function worksFromCases() {
    const byOpera = new Map();
    filtered().forEach((c) => {
      let w = byOpera.get(c.opera);
      if (!w) { w = { opera: c.opera, composer: c.composer, year: c.year, n: 0, ids: [], causes: [] }; byOpera.set(c.opera, w); }
      w.n += 1;
      w.ids.push(c.id);
      w.causes.push(c.cause);
    });
    return Array.from(byOpera.values());
  }

  function worksFromCatalog() {
    const W = (window.OPERNTOD_CATALOG && window.OPERNTOD_CATALOG.works) || [];
    const idx = caseIndex();
    const out = [];
    for (let i = 0; i < W.length; i++) {
      const w = W[i];
      if (state.q) {
        const hay = (w.t + " " + (w.c || "")).toLowerCase();
        if (!hay.includes(state.q)) continue;
      }
      if (state.titleQ && !w.t.toLowerCase().includes(state.titleQ)) continue;
      if (state.composerQ && !(w.c || "").toLowerCase().includes(state.composerQ)) continue;
      if (state.epochs.size) {
        if (!w.y || !state.epochs.has(epochOf(w.y))) continue;
      }
      if (state.toYear != null && w.y && w.y > state.toYear) continue;
      if (state.onlySolid && !w.d) continue;
      const c = w.d ? idx.get(w.t) : null;
      out.push({ opera: w.t, composer: w.c || "", year: w.y || 0, n: w.d || 0,
                 ids: [], causes: c ? [c.cause] : [] });
    }
    return out;
  }

  function renderWorks() {
    const works = state.allWorks ? worksFromCatalog() : worksFromCases();
    const total = state.allWorks ? (((window.OPERNTOD_CATALOG || {}).works || []).length) : 0;
    const g = state.worksGroup;
    const strip = (t) => t.replace(/^(la|le|il|lo|gli|i|the|das|die|der|les|l’|l')\s+/i, "");
    const groupOf = (w) => g === "composer" ? (w.composer || "ohne Zuordnung")
      : g === "decade" ? (w.year ? (Math.floor(w.year / 10) * 10) + "er" : "ohne Jahr")
      : ((strip(w.opera).replace(/^[^\p{L}]+/u, "")[0] || "?").toUpperCase());

    const groups = new Map();
    works.forEach((w) => {
      const k = groupOf(w);
      if (!groups.has(k)) groups.set(k, []);
      groups.get(k).push(w);
    });
    const keys = Array.from(groups.keys());
    if (g === "composer") keys.sort((a, b) => sortName(a).localeCompare(sortName(b), "de") || a.localeCompare(b, "de"));
    else if (g === "decade") keys.sort((a, b) => {
      const na = parseInt(a, 10), nb = parseInt(b, 10);
      if (isNaN(na)) return 1;
      if (isNaN(nb)) return -1;
      return na - nb;
    });
    else keys.sort((a, b) => a.localeCompare(b, "de"));

    const box = $("#works");
    const frag = document.createDocumentFragment();
    keys.forEach((k) => {
      const cmp = g === "alpha"
        ? (a, b) => a.opera.localeCompare(b.opera, "de")
        : (a, b) => (a.year || 9999) - (b.year || 9999) || a.opera.localeCompare(b.opera, "de");
      const list = groups.get(k).sort(cmp);
      const sec = el("section", "wgroup");
      const h = el("h3");
      h.appendChild(document.createTextNode(k));
      const deaths = list.reduce((n, w) => n + w.n, 0);
      h.appendChild(el("span", null, list.length + (list.length === 1 ? " Werk" : " Werke") +
        (deaths ? " · " + deaths + (deaths === 1 ? " Toter" : " Tote") : "")));
      sec.appendChild(h);

      const ul = el("ul", "wlist");
      list.forEach((w) => {
        const li = el("li");
        const clickable = w.n > 0;
        const row = el(clickable ? "button" : "div", "wrow" + (clickable ? "" : " bare"));
        if (clickable) {
          row.type = "button";
          row.setAttribute("aria-label", w.opera + (w.composer ? " von " + w.composer : "") + " — Fall öffnen");
        }
        row.appendChild(el("span", "wy", w.year ? String(w.year) : "–"));
        const t = el("span", "wt");
        t.appendChild(el("em", null, w.opera));
        row.appendChild(t);
        row.appendChild(el("span", "wcomp", w.composer));
        row.appendChild(el("span", "wcnt", clickable ? String(w.n) : "·"));
        const dots = el("span", "wdots");
        w.causes.forEach((k2) => {
          const d = el("i");
          d.style.background = color(k2);
          dots.appendChild(d);
        });
        row.appendChild(dots);
        if (clickable) row.addEventListener("click", () => {
          const cid = w.ids[0] || ((caseIndex().get(w.opera) || {}).id);
          if (cid) openCase(cid);
        });
        li.appendChild(row);
        ul.appendChild(li);
      });
      sec.appendChild(ul);
      frag.appendChild(sec);
    });
    box.className = "works by-" + g;
    box.innerHTML = "";
    box.appendChild(frag);
    if (state.allWorks) {
      const withD = works.reduce((n, w) => n + (w.n ? 1 : 0), 0);
      $("#works-sub").textContent = nf.format(works.length) + " von " + nf.format(total) +
        " Werken · " + nf.format(withD) + " mit Todesfall";
    } else {
      $("#works-sub").textContent = nf.format(works.length) + " Opern · " + nf.format(filtered().length) +
        " Fälle · " + nf.format(groups.size) + " Gruppen";
    }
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
    card.dataset.cause = c.cause;
    card.dataset.epoch = c.epoch;
    card.dataset.id = c.id;
    card.tabIndex = 0;
    card.setAttribute("role", "button");
    card.setAttribute("aria-label", c.figure + " in " + c.opera + " — Sektionsbericht öffnen");
    card.addEventListener("click", (e) => {
      if (e.target.closest("summary, a")) return;
      openCase(c.id);
    });
    card.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openCase(c.id); }
    });

    const head = el("div", "tag-head");
    const left = el("div");
    left.appendChild(el("p", "fig", c.figure));
    const op = el("p", "op");
    op.appendChild(el("em", null, c.opera));
    op.appendChild(document.createTextNode(" · "));
    const cbtn = el("button", "clink", c.composer);
    cbtn.type = "button";
    cbtn.title = "Nach diesem Komponisten filtern";
    cbtn.addEventListener("click", (e) => {
      e.stopPropagation();
      state.composerQ = c.composer.toLowerCase();
      $("#composer").value = c.composer;
      render();
      const w = document.getElementById("werke");
      if (w) w.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    op.appendChild(cbtn);
    op.appendChild(document.createTextNode(" · " + c.year));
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

  /* Karten werden einmal gebaut und danach nur aus- und eingeblendet.
     Das frühere Leeren und Neubauen aller 234 Karten liess das Register bei
     jedem Filterklick sichtbar flackern und warf die Scrollposition weg. */
  const cardCache = new Map();
  let cardsBuilt = false;

  function renderRegister() {
    const f = sorted(filtered());
    const box = $("#tags");
    if (!cardsBuilt) {
      const frag = document.createDocumentFragment();
      CASES.forEach((c) => {
        const n = tag(c);
        cardCache.set(c.id, n);
        frag.appendChild(n);
      });
      box.appendChild(frag);
      cardsBuilt = true;
    }
    const vis = new Set(f.map((c) => c.id));
    f.forEach((c) => box.appendChild(cardCache.get(c.id)));
    cardCache.forEach((n, id) => n.classList.toggle("hide", !vis.has(id)));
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
    if (state.genres.size) p.set("g", [...state.genres].join(","));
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
    (p.get("g") || "").split(",").filter(Boolean).forEach((k) => state.genres.add(k));
    (p.get("c") || "").split(",").filter(Boolean).forEach((k) => state.causes.add(k));
    (p.get("s") || "").split(",").filter(Boolean).forEach((k) => state.sexes.add(k));
    (p.get("a") || "").split(",").filter(Boolean).forEach((k) => state.ages.add(k));
    if (p.get("q")) { state.q = p.get("q").toLowerCase(); $("#q").value = p.get("q"); }
    if (p.get("v") === "1") { state.onlySolid = true; $("#only-solid").checked = true; }
  }

  /* ================= Zeitraffer ================= */
  function decadeOf(y) { return Math.floor(y / 10) * 10; }
  const D_FROM = decadeOf(Y_MIN), D_TO = decadeOf(Y_MAX);
  const DECADES = [];
  for (let d = D_FROM; d <= D_TO; d += 10) DECADES.push(d);

  function renderTimeline() {
    const base = filtered({ ignoreYear: true });
    const byDec = {};
    base.forEach((c) => { const d = decadeOf(c.year); byDec[d] = (byDec[d] || 0) + 1; });
    const max = Math.max(1, ...DECADES.map((d) => byDec[d] || 0));
    const bars = $("#tl-bars");
    bars.innerHTML = "";
    DECADES.forEach((d) => {
      const n = byDec[d] || 0;
      const b = el("div", "tl-bar");
      b.style.height = Math.max(1.5, (n / max) * 100) + "%";
      b.title = d + "er: " + n + (n === 1 ? " Fall" : " Fälle");
      const on = state.toYear == null || d <= state.toYear;
      if (on) b.classList.add("on");
      if (state.toYear != null && d <= state.toYear && d + 9 > state.toYear) b.classList.add("hit");
      bars.appendChild(b);
    });
    const span = Y_MAX - Y_MIN || 1;
    const p = state.toYear == null ? 1 : Math.max(0, Math.min(1, (state.toYear - Y_MIN) / span));
    $("#tl-cursor").style.left = (p * 100) + "%";
    const ax = $("#tl-axis");
    ax.innerHTML = "";
    [D_FROM, Math.round((D_FROM + D_TO) / 20) * 10, D_TO + 9].forEach((y) => ax.appendChild(el("span", null, String(y))));

    const shown = filtered().length;
    $("#tl-readout").textContent = (state.toYear == null ? "alle Jahre" : "bis " + state.toYear) +
      " · " + nf.format(shown) + " Fälle";
    const tl = $("#timeline");
    tl.setAttribute("aria-valuenow", String(state.toYear == null ? Y_MAX : state.toYear));
    tl.setAttribute("aria-valuetext", (state.toYear == null ? "alle Jahre" : "bis " + state.toYear) + ", " + shown + " Fälle");
  }

  let rafPending = false;
  function renderSoon() {
    if (rafPending) return;
    rafPending = true;
    requestAnimationFrame(() => { rafPending = false; render(); });
  }

  function setYearFromX(clientX) {
    const r = $("#timeline").getBoundingClientRect();
    const p = Math.min(1, Math.max(0, (clientX - r.left) / r.width));
    const y = Math.round(Y_MIN + p * (Y_MAX - Y_MIN));
    state.toYear = y >= Y_MAX ? null : y;
    renderSoon();
  }

  function stopPlay() {
    state.playing = false;
    $("#tl-play").setAttribute("aria-pressed", "false");
    $("#tl-play").innerHTML = '<span class="ic">▶</span> Zeitraffer';
  }

  function startPlay() {
    if (state.playing) { stopPlay(); return; }
    closeCase();
    state.playing = true;
    $("#tl-play").setAttribute("aria-pressed", "true");
    $("#tl-play").innerHTML = '<span class="ic">❚❚</span> läuft';
    const t0 = performance.now(), dur = 11000;
    let last = 0;
    /* beim Fortsetzen dort weiterlaufen, wo pausiert wurde */
    const from = state.toYear != null ? state.toYear : Y_MIN;
    state.toYear = from;
    function frame(t) {
      if (!state.playing) return;
      const p = Math.min(1, (t - t0) / dur);
      state.toYear = Math.round(from + p * (Y_MAX - from));
      if (t - last > 70) { last = t; render(); }
      if (p < 1) requestAnimationFrame(frame);
      else { state.toYear = null; stopPlay(); render(); }
    }
    requestAnimationFrame(frame);
  }

  /* ================= Ton ================= */
  let AC = null;
  function thud(freq, dur, gain) {
    if (!state.sound) return;
    try {
      AC = AC || new (window.AudioContext || window.webkitAudioContext)();
      const now = AC.currentTime;
      const o = AC.createOscillator(), g = AC.createGain();
      o.type = "sine";
      o.frequency.setValueAtTime(freq || 70, now);
      o.frequency.exponentialRampToValueAtTime(32, now + (dur || 0.35));
      g.gain.setValueAtTime(0.0001, now);
      g.gain.exponentialRampToValueAtTime(gain || 0.2, now + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, now + (dur || 0.35));
      o.connect(g); g.connect(AC.destination);
      o.start(now); o.stop(now + (dur || 0.35) + 0.03);
    } catch (e) { /* Ton ist Beiwerk */ }
  }

  /* ================= Sektionsbericht ================= */
  let current = null;

  function openCase(id) {
    const list = sorted(filtered());
    const idx = list.findIndex((c) => c.id === id);
    if (idx < 0) return;
    current = { list, idx };
    renderPanel();
    $("#case-panel").hidden = false;
    document.body.style.overflow = "hidden";
    $("#case-close").focus();
    const u = new URL(location.href);
    u.searchParams.set("fall", id);
    history.replaceState(null, "", u);
    thud(64, 0.4, 0.22);
  }

  function closeCase() {
    if (!current) return;
    $("#case-panel").hidden = true;
    document.body.style.overflow = "";
    current = null;
    const u = new URL(location.href);
    u.searchParams.delete("fall");
    history.replaceState(null, "", u);
  }

  function stepCase(d) {
    if (!current) return;
    current.idx = (current.idx + d + current.list.length) % current.list.length;
    renderPanel();
    thud(58, 0.22, 0.12);
  }

  function renderPanel() {
    if (!current) return;
    const c = current.list[current.idx];
    $("#case-fig").textContent = c.figure;
    $("#case-op").textContent = c.opera + " · " + c.composer + " · UA " + c.year;
    $("#case-kind").textContent = "Sektionsbericht Nr. " + (current.idx + 1);

    const facts = $("#case-facts");
    facts.innerHTML = "";
    const ep = (EPOCHS.find((e) => e.key === c.epoch) || {}).label || c.epoch;
    const rows = [
      ["Todesart", (CAUSES[c.cause] && (CAUSES[c.cause].label || CAUSES[c.cause].short)) || c.cause],
      ["Epoche", ep],
      ["Geschlecht", c.sex === "w" ? "weiblich" : c.sex === "m" ? "männlich" : "ohne Zuordnung"],
      ["Alter", c.age === "?" ? "nicht bestimmbar" : c.age],
      ["Belegstatus", c.certainty === "belegt" ? "belegt" : "strittig"],
      ["Quellenart", c.sourceKind || "Wikipedia"],
    ];
    rows.forEach(([k, v]) => { facts.appendChild(el("dt", null, k)); facts.appendChild(el("dd", null, v)); });

    $("#case-quote").textContent = "„" + c.evidence + "“";
    const q2 = $("#case-quote2");
    if (c.evidence2) { q2.textContent = "„" + c.evidence2 + "“"; q2.hidden = false; } else { q2.hidden = true; }

    const warn = $("#case-warn");
    const notes = [];
    if (c.vorgeschichte) notes.push("Der Tod liegt vor der Handlung.");
    if (c.certainty !== "belegt") notes.push("Als strittig geführt: die Quelle lässt die Deutung offen.");
    warn.hidden = notes.length === 0;
    warn.textContent = notes.join(" ");

    const src = $("#case-src");
    src.href = c.source;
    src.textContent = "→ " + c.sourceTitle + " (" + (c.sourceKind || "Quelle") + ")";

    $("#case-idx").textContent = (current.idx + 1) + " / " + current.list.length;
  }

  function drawRandom() {
    const pool = filtered();
    if (!pool.length) return;
    const pick = pool[Math.floor(Math.random() * pool.length)];
    openCase(pick.id);
    const figEl = $("#case-fig");
    let n = 0;
    const iv = setInterval(() => {
      figEl.textContent = pool[Math.floor(Math.random() * pool.length)].figure;
      if (++n > 7) { clearInterval(iv); renderPanel(); }
    }, 55);
    thud(48, 0.6, 0.3);
  }

  /* ================= Hover-Verbindung ================= */
  function clearHl() {
    const tags = $("#tags");
    if (!tags) return;
    tags.classList.remove("hovering");
    $$(".tag.hl", tags).forEach((t) => t.classList.remove("hl"));
  }
  function hlBy(attr, value) {
    const tags = $("#tags");
    if (!tags) return;
    tags.classList.add("hovering");
    $$(".tag", tags).forEach((t) => t.classList.toggle("hl", t.dataset[attr] === value));
  }
  function bindHover() {
    $$(".coffin").forEach((b) => {
      const key = b.querySelector(".lb").textContent;
      const hit = Object.keys(CAUSES).find((k) => (CAUSES[k].label || CAUSES[k].short) === key);
      if (!hit) return;
      b.addEventListener("mouseenter", () => hlBy("cause", hit));
      b.addEventListener("mouseleave", clearHl);
      b.addEventListener("focus", () => hlBy("cause", hit));
      b.addEventListener("blur", clearHl);
    });
    $$("#ch-epoch > div").forEach((col, i) => {
      const key = EPOCHS[i] && EPOCHS[i].key;
      if (!key) return;
      col.addEventListener("mouseenter", () => hlBy("epoch", key));
      col.addEventListener("mouseleave", clearHl);
    });
  }

  /* ---------- Render ---------- */
  function render() {
    buildMarks();
    buildComposerList();
    renderKPIs();
    renderTimeline();
    renderCauses();
    renderSex();
    renderAges();
    renderStack();
    renderWorks();
    renderRegister();
    bindHover();
    renderCompare();
    syncHash();
  }

  /* ---------- Hell/Dunkel ---------- */
  const themeBtn = $("#theme");
  const themeNow = () => document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
  function paintTheme() {
    if (!themeBtn) return;
    const t = themeNow();
    themeBtn.setAttribute("aria-pressed", t === "light" ? "true" : "false");
    themeBtn.setAttribute("aria-label", t === "light" ? "Zu dunkel wechseln" : "Zu hell wechseln");
    const lbl = themeBtn.querySelector(".lbl");
    if (lbl) lbl.textContent = t === "light" ? "Dunkel" : "Hell";
  }
  paintTheme();
  if (themeBtn) themeBtn.addEventListener("click", () => {
    const next = themeNow() === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", next);
    try { localStorage.setItem("operntod-theme", next); } catch (e) {}
    paintTheme();
  });

  /* ---------- Events ---------- */
  let qt;
  $("#q").addEventListener("input", (e) => {
    clearTimeout(qt);
    const v = e.target.value.trim().toLowerCase();
    qt = setTimeout(() => { state.q = v; render(); }, 130);
  });
  let ct;
  $("#composer").addEventListener("input", (e) => {
    clearTimeout(ct);
    const v = e.target.value.trim().toLowerCase();
    ct = setTimeout(() => { state.composerQ = v; render(); }, 140);
  });
  $("#composer-clear").addEventListener("click", () => {
    $("#composer").value = ""; state.composerQ = ""; render();
    $("#composer").focus();
  });
  let tt;
  $("#title").addEventListener("input", (e) => {
    clearTimeout(tt);
    const v = e.target.value.trim().toLowerCase();
    tt = setTimeout(() => { state.titleQ = v; render(); }, 140);
  });
  $("#title-clear").addEventListener("click", () => {
    $("#title").value = ""; state.titleQ = ""; render();
    $("#title").focus();
  });
  function ensureCatalog(cb) {
    if (window.OPERNTOD_CATALOG) return cb();
    const st = $("#works-sub");
    if (st) st.textContent = "Werkverzeichnis wird geladen …";
    const sc = document.createElement("script");
    sc.src = "catalog.js";
    sc.onload = () => cb();
    sc.onerror = () => { if (st) st.textContent = "Werkverzeichnis konnte nicht geladen werden."; };
    document.head.appendChild(sc);
  }
  $$("#works-scope button").forEach((b) => b.addEventListener("click", () => {
    $$("#works-scope button").forEach((o) => o.classList.toggle("on", o === b));
    if (b.dataset.s === "all") { state.allWorks = true; ensureCatalog(() => renderWorks()); }
    else { state.allWorks = false; renderWorks(); }
  }));
  $$("#works-group button").forEach((b) => b.addEventListener("click", () => {
    state.worksGroup = b.dataset.g;
    $$("#works-group button").forEach((o) => o.classList.toggle("on", o === b));
    renderWorks();
  }));
  $("#only-solid").addEventListener("change", (e) => { state.onlySolid = e.target.checked; render(); });
  $("#reset").addEventListener("click", () => {
    state.causes.clear(); state.epochs.clear(); state.genres.clear(); state.sexes.clear(); state.ages.clear();
    state.q = ""; state.composerQ = ""; state.titleQ = ""; state.onlySolid = false;
    $("#q").value = ""; $("#composer").value = ""; $("#title").value = ""; $("#only-solid").checked = false;
    render();
  });
  $$("#sortbar button").forEach((b) => b.addEventListener("click", () => {
    const k = b.dataset.sort;
    if (state.sort === k) state.dir *= -1; else { state.sort = k; state.dir = 1; }
    $$("#sortbar button").forEach((o) => o.classList.toggle("on", o === b));
    renderRegister();
  }));
  $("#cmp-dim").addEventListener("change", () => { fillCompare(); renderCompare(); });

  /* Zeitraffer-Bedienung */
  const tl = $("#timeline");
  tl.addEventListener("pointerdown", (e) => {
    if (state.playing) stopPlay();
    tl.setPointerCapture(e.pointerId);
    setYearFromX(e.clientX);
  });
  tl.addEventListener("pointermove", (e) => { if (e.buttons) setYearFromX(e.clientX); });
  tl.addEventListener("keydown", (e) => {
    const step = e.shiftKey ? 50 : 10;
    const cur = state.toYear == null ? Y_MAX : state.toYear;
    if (e.key === "ArrowLeft") { state.toYear = Math.max(Y_MIN, cur - step); render(); }
    else if (e.key === "ArrowRight") { const n = Math.min(Y_MAX, cur + step); state.toYear = n >= Y_MAX ? null : n; render(); }
    else if (e.key === "Home") { state.toYear = Y_MIN; render(); }
    else if (e.key === "End") { state.toYear = null; render(); }
    else return;
    e.preventDefault();
  });
  $("#tl-play").addEventListener("click", startPlay);
  $("#tl-reset").addEventListener("click", () => { stopPlay(); state.toYear = null; render(); });
  $("#tl-random").addEventListener("click", drawRandom);
  $("#tl-sound").addEventListener("click", (e) => {
    state.sound = !state.sound;
    e.currentTarget.setAttribute("aria-pressed", state.sound ? "true" : "false");
    e.currentTarget.textContent = state.sound ? "Ton: an" : "Ton: aus";
    if (state.sound) thud(70, 0.3, 0.18);
  });

  /* Sektionsbericht */
  $("#case-close").addEventListener("click", closeCase);
  $("#case-prev").addEventListener("click", () => stepCase(-1));
  $("#case-next").addEventListener("click", () => stepCase(1));
  $("#case-panel").addEventListener("click", (e) => { if (e.target.id === "case-panel") closeCase(); });

  document.addEventListener("keydown", (e) => {
    const inField = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName);
    if (e.key === "Escape" && current) { closeCase(); return; }
    if (current && e.key === "ArrowRight") { stepCase(1); e.preventDefault(); return; }
    if (current && e.key === "ArrowLeft") { stepCase(-1); e.preventDefault(); return; }
    if (inField) return;
    if (e.key === "/") { e.preventDefault(); $("#q").focus(); }
    if (e.key === "r" || e.key === "R") { e.preventDefault(); drawRandom(); }
  });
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
  const vg = $("#vg-count"); if (vg) vg.textContent = nf.format(S.vorgeschichte || 0);
  const rc = $("#res-cases"); if (rc) rc.textContent = nf.format(S.researchCases || 0);
  const ro = $("#res-operas"); if (ro) ro.textContent = nf.format(S.researchOperas || 0);
  const mc = $("#ml-cases"); if (mc) mc.textContent = nf.format(S.mlCases || 0);
  const mo = $("#ml-operas"); if (mo) mo.textContent = nf.format(S.mlOperas || 0);

  (function corpus() {
    const box = $("#corpus");
    if (!box) return;
    const rows = [
      ["Fälle im Register", nf.format(S.cases)],
      ["Opern", nf.format(S.operas)],
      ["Komponisten", nf.format(S.composers)],
      ["Uraufführungen", S.first + "–" + S.last],
      ["gesichtete Artikel", nf.format(S.articlesScreened || 0)],
      ["verworfen (ohne Beleg)", nf.format(S.dropped)],
      ["davon aus Volltext-Recherche", nf.format(S.researchCases || 0)],
      ["davon mehrsprachig", nf.format(S.mlCases || 0)],
      ["Recherche-Fälle verworfen", nf.format((S.researchDropped || 0) + (S.mlDropped || 0))],
      ["als strittig geführt", nf.format(S.certainty_flagged)],
      ["vor der Handlung", nf.format(S.vorgeschichte || 0)],
      ["Alter unbekannt", nf.format(S.ageUnknown)],
    ];
    rows.forEach(([l, v]) => { box.appendChild(el("span", null, l)); box.appendChild(el("b", null, v)); });
  })();

  readHash();
  fillCompare();
  render();

  (function deepLink() {
    const id = new URL(location.href).searchParams.get("fall");
    if (id) openCase(id);
  })();
})();
