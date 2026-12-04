/* Operntod-Explorer – vanilla JS, keine Abhängigkeiten */
(function () {
  "use strict";
  const D = window.OPERNTOD;
  const CASES = D.cases;
  const CAUSES = D.causes;
  const EPOCHS = D.epochs;
  const AGES = D.ages;
  const SEXES = [
    { key: "w", label: "weiblich", color: "#c98a9a" },
    { key: "m", label: "männlich", color: "#7f9ec4" },
    { key: "x", label: "ohne Zuordnung", color: "#8a7f6a" },
  ];
  const nf = new Intl.NumberFormat("de-DE");

  const state = {
    epochs: new Set(),
    causes: new Set(),
    sexes: new Set(),
    ages: new Set(),
    q: "",
    verified: false,
    sort: { key: "year", dir: 1 },
    causeMode: "abs",
    stackMode: "abs",
  };

  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const el = (tag, cls, txt) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt != null) n.textContent = txt;
    return n;
  };
  const pct = (n, total) => {
    if (!total) return "0";
    const v = (n / total) * 100;
    if (v > 0 && v < 1) return "<1";
    return String(Math.round(v));
  };

  /* ---------- Filter ---------- */
  function match(c, o) {
    o = o || {};
    if (state.verified && c.certainty !== "belegt") return false;
    if (!o.ignoreEpoch && state.epochs.size && !state.epochs.has(c.epoch)) return false;
    if (!o.ignoreCause && state.causes.size && !state.causes.has(c.cause)) return false;
    if (!o.ignoreSex && state.sexes.size && !state.sexes.has(c.sex)) return false;
    if (!o.ignoreAge && state.ages.size && !state.ages.has(c.age)) return false;
    if (state.q) {
      const hay = (c.figure + " " + c.opera + " " + c.composer + " " + c.detail).toLowerCase();
      if (!hay.includes(state.q)) return false;
    }
    return true;
  }
  const filtered = (o) => CASES.filter((c) => match(c, o));

  /* ---------- Facetten-Zähler ---------- */
  function countsFor(dim) {
    const ignore = { ignoreEpoch: dim === "epoch", ignoreCause: dim === "cause",
                     ignoreSex: dim === "sex", ignoreAge: dim === "age" };
    const base = filtered(ignore);
    const m = {};
    base.forEach((c) => { m[c[dim]] = (m[c[dim]] || 0) + 1; });
    return m;
  }

  /* ---------- Chips ---------- */
  function chip(label, n, color, active, onClick) {
    const b = el("button", "chip");
    b.type = "button";
    b.setAttribute("aria-pressed", active ? "true" : "false");
    if (color) {
      const d = el("span", "dot");
      d.style.background = color;
      b.appendChild(d);
    }
    b.appendChild(document.createTextNode(label));
    const c = el("span", "n", n);
    b.appendChild(c);
    if (!n && !active) b.style.opacity = ".45";
    b.addEventListener("click", onClick);
    return b;
  }

  function buildChips() {
    const ce = countsFor("epoch");
    const ebox = $("#f-epoch"); ebox.innerHTML = "";
    EPOCHS.forEach((e) => {
      ebox.appendChild(chip(e.label, ce[e.key] || 0, null, state.epochs.has(e.key), () => {
        toggle(state.epochs, e.key); render();
      }));
    });

    const cc = countsFor("cause");
    const cbox = $("#f-cause"); cbox.innerHTML = "";
    Object.entries(CAUSES).forEach(([k, v]) => {
      cbox.appendChild(chip(v.short, cc[k] || 0, v.color, state.causes.has(k), () => {
        toggle(state.causes, k); render();
      }));
    });

    const cs = countsFor("sex");
    const sbox = $("#f-sex"); sbox.innerHTML = "";
    SEXES.forEach((s) => {
      sbox.appendChild(chip(s.label, cs[s.key] || 0, s.color, state.sexes.has(s.key), () => {
        toggle(state.sexes, s.key); render();
      }));
    });

    const ca = countsFor("age");
    const abox = $("#f-age"); abox.innerHTML = "";
    AGES.forEach((a) => {
      abox.appendChild(chip(a.label, ca[a.key] || 0, null, state.ages.has(a.key), () => {
        toggle(state.ages, a.key); render();
      }));
    });
  }

  function toggle(set, k) {
    if (set.has(k)) set.delete(k); else set.add(k);
  }

  /* ---------- KPIs ---------- */
  function renderKPIs() {
    const f = filtered();
    $("#kpi-cases").textContent = nf.format(f.length);
    $("#kpi-operas").textContent = nf.format(new Set(f.map((c) => c.opera)).size);
    $("#kpi-composers").textContent = nf.format(new Set(f.map((c) => c.composer)).size);
    const years = f.map((c) => c.year);
    $("#kpi-span").textContent = years.length ? Math.min(...years) + "–" + Math.max(...years) : "–";
  }

  /* ---------- Todesarten ---------- */
  function renderCauses() {
    const base = filtered({ ignoreCause: true });
    const total = base.length;
    const rows = Object.entries(CAUSES).map(([k, v]) => ({
      key: k, label: v.label, color: v.color,
      n: base.filter((c) => c.cause === k).length,
    })).sort((a, b) => b.n - a.n);

    const max = Math.max(1, ...rows.map((r) => r.n));
    const box = $("#cause-bars");
    box.innerHTML = "";
    const shown = state.causeMode === "pct" ? total : max;
    rows.forEach((r) => {
      const row = el("div", "hbar");
      row.setAttribute("role", "button");
      row.tabIndex = 0;
      row.setAttribute("aria-pressed", state.causes.has(r.key) ? "true" : "false");
      if (state.causes.size && !state.causes.has(r.key)) row.classList.add("dim");
      row.title = r.label + ": " + r.n + " Fälle" + (total ? " (" + pct(r.n, total) + " %)" : "");

      const lbl = el("div", "lbl");
      const d = el("span", "dot"); d.style.background = r.color;
      const sp = el("span", null, r.label);
      lbl.append(d, sp);

      const track = el("div", "track");
      const fill = el("div", "fill");
      fill.style.background = r.color;
      fill.style.width = ((state.causeMode === "pct" ? r.n / (total || 1) : r.n / shown) * 100) + "%";
      track.appendChild(fill);

      const val = el("div", "val", nf.format(r.n));
      if (state.causeMode === "pct") {
        const s = el("small", null, "%");
        val.append(s);
      } else {
        const s = el("small", null, "· " + pct(r.n, total) + " %");
        val.append(s);
      }

      row.append(lbl, track, val);
      const act = () => { toggle(state.causes, r.key); render(); };
      row.addEventListener("click", act);
      row.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); act(); }
      });
      box.appendChild(row);
    });
    $("#cause-sub").textContent = total
      ? nf.format(total) + " Fälle · die Grafik schlüsselt die Todesart selbst auf, der Todesart-Filter wirkt hier nicht"
      : "Keine Fälle in dieser Auswahl.";
  }

  /* ---------- Geschlecht (100%-Balken) ---------- */
  function renderSex() {
    const base = filtered({ ignoreSex: true });
    const total = base.length;
    const bar = $("#sex-share"); bar.innerHTML = "";
    const leg = $("#sex-legend"); leg.innerHTML = "";
    SEXES.forEach((s) => {
      const n = base.filter((c) => c.sex === s.key).length;
      const seg = el("div");
      seg.style.flex = n + " 0 0%";
      seg.style.background = s.color;
      seg.title = s.label + ": " + n;
      if (n && total && n / total > 0.08) {
        seg.appendChild(el("span", null, pct(n, total) + " %"));
      }
      bar.appendChild(seg);

      const row = el("div", "row");
      const left = el("span");
      const d = el("span", "dot"); d.style.background = s.color; d.style.marginRight = "7px";
      left.append(d, document.createTextNode(s.label));
      const b = el("b", null, nf.format(n) + "  (" + pct(n, total) + " %)");
      row.append(left, b);
      leg.appendChild(row);
    });
  }

  /* ---------- Alter ---------- */
  function renderAges() {
    const base = filtered({ ignoreAge: true });
    const total = base.length;
    const rows = AGES.map((a) => ({ ...a, n: base.filter((c) => c.age === a.key).length }));
    const max = Math.max(1, ...rows.map((r) => r.n));
    const known = total - (rows.find((r) => r.key === "?") || { n: 0 }).n;
    const note = $("#age-note");
    if (note) note.textContent = total
      ? `Bei ${known} von ${total} Fällen lässt sich das Alter bestimmen (${Math.round(known / total * 100)} %) – der Rest bleibt bewusst offen.`
      : "";
    const box = $("#age-bars"); box.innerHTML = "";
    rows.forEach((r) => {
      const row = el("div", "hbar");
      row.tabIndex = 0;
      row.setAttribute("role", "button");
      row.setAttribute("aria-pressed", state.ages.has(r.key) ? "true" : "false");
      if (state.ages.size && !state.ages.has(r.key)) row.classList.add("dim");
      const lbl = el("div", "lbl");
      const sp = el("span", null, r.label);
      lbl.appendChild(sp);
      const track = el("div", "track");
      const fill = el("div", "fill");
      fill.style.background = r.key === "?" ? "#5c5349" : "#a8843f";
      fill.style.width = (r.n / max) * 100 + "%";
      track.appendChild(fill);
      const val = el("div", "val", nf.format(r.n));
      val.append(el("small", null, "· " + pct(r.n, total) + " %"));
      row.append(lbl, track, val);
      const act = () => { toggle(state.ages, r.key); render(); };
      row.addEventListener("click", act);
      row.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); act(); }
      });
      box.appendChild(row);
    });
  }

  /* ---------- Epochen-Stack ---------- */
  function renderStack() {
    const base = filtered({ ignoreCause: true });
    const box = $("#stack"); box.innerHTML = "";
    const totals = EPOCHS.map((e) => base.filter((c) => c.epoch === e.key));
    const grandMax = Math.max(1, ...totals.map((t) => t.length));

    EPOCHS.forEach((e, i) => {
      const cases = totals[i];
      const total = cases.length;
      const col = el("div", "col");
      const bars = el("div", "bars");
      bars.style.height = "100%";
      const scale = state.stackMode === "pct" ? (total ? 100 / total : 0) : 1;
      Object.entries(CAUSES).forEach(([k, v]) => {
        const n = cases.filter((c) => c.cause === k).length;
        if (!n) return;
        const seg = el("div", "seg");
        const h = state.stackMode === "pct" ? (n / total) * 100 : (n / grandMax) * 100;
        seg.style.flex = "0 0 " + h + "%";
        seg.style.background = v.color;
        seg.title = e.label + " · " + v.label + ": " + n;
        bars.appendChild(seg);
      });
      col.appendChild(bars);
      const tot = el("div", "tot", nf.format(total));
      const xl = el("div", "xl");
      xl.appendChild(document.createTextNode(e.label));
      const small = el("small", null, e.span);
      xl.appendChild(small);
      col.appendChild(tot);
      col.appendChild(xl);
      col.title = e.label + ": " + total + " Fälle";
      box.appendChild(col);
    });

    const legend = $("#stack-legend"); legend.innerHTML = "";
    Object.entries(CAUSES).forEach(([k, v]) => {
      const b = el("button");
      b.type = "button";
      const d = el("span", "dot"); d.style.background = v.color;
      b.append(d, document.createTextNode(v.label));
      b.addEventListener("click", () => { toggle(state.causes, k); render(); });
      b.title = "Nach dieser Todesart filtern";
      legend.appendChild(b);
    });
  }

  /* ---------- Tabelle ---------- */
  function sortCases(list) {
    const { key, dir } = state.sort;
    const v = (c) => {
      if (key === "cause") return CAUSES[c.cause] ? CAUSES[c.cause].label : c.cause;
      if (key === "sex") return c.sex;
      if (key === "age") return AGES.findIndex((a) => a.key === c.age);
      return c[key];
    };
    return list.slice().sort((a, b) => {
      const x = v(a), y = v(b);
      if (x === y) return a.year - b.year;
      return (x > y ? 1 : -1) * dir;
    });
  }

  function badge(c) {
    const v = CAUSES[c.cause];
    const b = el("span", "badge");
    b.style.color = v.color;
    b.style.borderColor = v.color;
    b.style.background = v.color + "18";
    const d = el("span", "dot"); d.style.background = v.color;
    b.append(d, document.createTextNode(v.short));
    return b;
  }

  function evidenceBlock(c) {
    const det = el("details", "ev");
    const sum = el("summary", null, "Quelle");
    det.appendChild(sum);
    const body = el("div", "ev-body");
    const q = el("blockquote", null, "„" + c.evidence + "“");
    body.appendChild(q);
    if (c.evidence2) {
      body.appendChild(el("blockquote", null, "„" + c.evidence2 + "“"));
    }
    const a = el("a", null, "→ " + c.sourceTitle + " (" + (c.sourceKind || "Wikipedia") + ")");
    a.href = c.source;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    body.appendChild(a);
    if (c.vorgeschichte) {
      body.appendChild(el("div", "dupe", "Tod liegt vor der Handlung: Figur stirbt in der Vorgeschichte, nicht auf der Bühne."));
    }
    if (c.certainty !== "belegt") {
      const p = el("div", "dupe", "Als strittig markiert: Deutung in der Quelle nicht eindeutig.");
      body.appendChild(p);
    }
    det.appendChild(body);
    return det;
  }

  function renderRows() {
    const f = sortCases(filtered());
    const tbody = $("#rows"); tbody.innerHTML = "";
    const cards = $("#cards"); if (cards) cards.innerHTML = "";

    f.forEach((c) => {
      const tr = el("tr");
      const td1 = el("td");
      const fig = el("div", "fig", c.figure);
      td1.appendChild(fig);
      if (c.certainty !== "belegt") {
        const w = el("span", "warn", "strittig");
        w.style.marginTop = "4px";
        w.style.display = "inline-block";
        td1.appendChild(w);
      }
      const td2 = el("td");
      const op = el("div", "opera", c.opera);
      op.appendChild(el("small", null, c.composer));
      td2.appendChild(op);
      const td3 = el("td", "num", String(c.year));
      const td4 = el("td"); td4.appendChild(badge(c));
      if (c.vorgeschichte) td4.appendChild(el("span", "vorg", "vor der Handlung"));
      const td5 = el("td", "num", c.sex === "w" ? "w" : c.sex === "m" ? "m" : "–");
      const td6 = el("td", "num", c.age === "?" ? "–" : c.age);
      const td7 = el("td"); td7.appendChild(evidenceBlock(c));
      tr.append(td1, td2, td3, td4, td5, td6, td7);
      tbody.appendChild(tr);

      if (cards) {
        const card = el("div", "mcard");
        const head = el("div", "mcard-head");
        const left = el("div");
        left.appendChild(el("div", "fig", c.figure));
        left.appendChild(el("div", "opera", c.opera + " · " + c.composer + " · " + c.year));
        head.append(left, badge(c));
        card.appendChild(head);
        const meta = el("div", "mcard-meta");
        meta.append(
          el("span", null, c.sex === "w" ? "weiblich" : c.sex === "m" ? "männlich" : "o. Zuordnung"),
          el("span", null, "Alter: " + (c.age === "?" ? "nicht bestimmbar" : c.age))
        );
        if (c.certainty !== "belegt") meta.appendChild(el("span", "warn", "strittig"));
        card.appendChild(meta);
        card.appendChild(evidenceBlock(c));
        cards.appendChild(card);
      }
    });

    $("#empty").hidden = f.length > 0;
    $("#table-sub").textContent =
      nf.format(f.length) + " Fälle · " + nf.format(new Set(f.map((c) => c.opera)).size) +
      " Opern · jede Zeile mit Quellenbeleg";
    $("#src-count").textContent = nf.format(new Set(filtered().map((c) => c.source)).size);
  }

  /* ---------- Sortierung ---------- */
  $$("thead th[data-sort]").forEach((th) => {
    th.addEventListener("click", () => {
      const k = th.dataset.sort;
      if (state.sort.key === k) state.sort.dir *= -1;
      else state.sort = { key: k, dir: 1 };
      $$("thead th").forEach((o) => o.removeAttribute("aria-sort"));
      th.setAttribute("aria-sort", state.sort.dir === 1 ? "ascending" : "descending");
      renderRows();
    });
  });

  /* ---------- Direktvergleich ---------- */
  function renderCompare() {
    const dim = $("#cmp-dim").value;
    const a = $("#cmp-a").value;
    const b = $("#cmp-b").value;
    const base = CASES.filter((c) => state.verified ? c.certainty === "belegt" : true);
    const gA = base.filter((c) => String(c[dim]) === a);
    const gB = base.filter((c) => String(c[dim]) === b);

    const metrics = [
      { label: "Fälle", get: (g) => g.length, fmt: (v) => nf.format(v) },
      { label: "Anteil Suizid", get: (g) => g.length ? g.filter((c) => c.cause === "suizid").length / g.length * 100 : 0, fmt: (v) => (Math.round(v * 10) / 10) + " %" },
      { label: "Anteil Mord/Tötung", get: (g) => g.length ? g.filter((c) => c.cause === "mord").length / g.length * 100 : 0, fmt: (v) => (Math.round(v * 10) / 10) + " %" },
      { label: "Anteil natürlicher Tod", get: (g) => g.length ? g.filter((c) => c.cause === "natur").length / g.length * 100 : 0, fmt: (v) => (Math.round(v * 10) / 10) + " %" },
      { label: "Anteil weiblicher Figuren", get: (g) => g.length ? g.filter((c) => c.sex === "w").length / g.length * 100 : 0, fmt: (v) => (Math.round(v * 10) / 10) + " %" },
      { label: "Alter nicht bestimmbar", get: (g) => g.length ? g.filter((c) => c.age === "?").length / g.length * 100 : 0, fmt: (v) => (Math.round(v * 10) / 10) + " %" },
    ];
    const box = $("#cmp-body"); box.innerHTML = "";
    metrics.forEach((m) => {
      const va = m.get(gA), vb = m.get(gB);
      const row = el("div", "cmp-row");
      const label = el("div", "cmp-label", m.label);
      const ca = el("div", "cmp-col");
      const cb = el("div", "cmp-col");
      const scale = Math.max(va, vb, 1);
      const ba = el("div", "cmp-bar");
      const fa = el("div", "cmp-fill"); fa.style.width = (va / scale) * 100 + "%";
      ba.appendChild(fa);
      const bb = el("div", "cmp-bar");
      const fb = el("div", "cmp-fill"); fb.style.width = (vb / scale) * 100 + "%";
      bb.appendChild(fb);
      ca.append(ba, el("b", null, m.fmt(va)));
      cb.append(bb, el("b", null, m.fmt(vb)));
      row.append(label, ca, cb);
      box.appendChild(row);
    });
  }

  function fillCompareSelects() {
    const dim = $("#cmp-dim").value;
    const opts = dim === "epoch" ? EPOCHS.map((e) => ({ k: e.key, l: e.label }))
      : dim === "cause" ? Object.entries(CAUSES).map(([k, v]) => ({ k, l: v.short }))
      : dim === "sex" ? SEXES.map((s) => ({ k: s.key, l: s.label }))
      : AGES.map((a) => ({ k: a.key, l: a.label }));
    ["#cmp-a", "#cmp-b"].forEach((sel, i) => {
      const s = $(sel);
      const prev = s.value;
      s.innerHTML = "";
      opts.forEach((o) => {
        const op = el("option", null, o.l);
        op.value = o.k;
        s.appendChild(op);
      });
      if (opts.some((o) => o.k === prev)) s.value = prev;
      else s.value = opts[i === 0 ? 0 : Math.min(opts.length - 1, 1)].k;
    });
  }

  /* ---------- URL-Hash ---------- */
  function syncHash() {
    const p = new URLSearchParams();
    if (state.epochs.size) p.set("e", [...state.epochs].join(","));
    if (state.causes.size) p.set("c", [...state.causes].join(","));
    if (state.sexes.size) p.set("s", [...state.sexes].join(","));
    if (state.ages.size) p.set("a", [...state.ages].join(","));
    if (state.q) p.set("q", state.q);
    if (state.verified) p.set("v", "1");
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
    if (p.get("q")) { state.q = p.get("q"); $("#q").value = state.q; }
    if (p.get("v") === "1") { state.verified = true; $("#only-verified").checked = true; }
  }

  /* ---------- Render-Orchestrierung ---------- */
  function render() {
    buildChips();
    renderKPIs();
    renderCauses();
    renderSex();
    renderAges();
    renderStack();
    renderRows();
    renderCompare();
    syncHash();
  }

  /* ---------- Events ---------- */
  $("#q").addEventListener("input", (e) => {
    state.q = e.target.value.trim().toLowerCase();
    clearTimeout(window.__qt);
    window.__qt = setTimeout(render, 120);
  });
  $("#only-verified").addEventListener("change", (e) => {
    state.verified = e.target.checked; render();
  });
  $("#reset").addEventListener("click", () => {
    state.epochs.clear(); state.causes.clear(); state.sexes.clear(); state.ages.clear();
    state.q = ""; state.verified = false; $("#q").value = ""; $("#only-verified").checked = false;
    render();
  });
  $$("#cause-mode button").forEach((b) => b.addEventListener("click", () => {
    state.causeMode = b.dataset.m;
    $$("#cause-mode button").forEach((o) => o.setAttribute("aria-pressed", o === b ? "true" : "false"));
    renderCauses();
  }));
  $$("#stack-mode button").forEach((b) => b.addEventListener("click", () => {
    state.stackMode = b.dataset.m;
    $$("#stack-mode button").forEach((o) => o.setAttribute("aria-pressed", o === b ? "true" : "false"));
    renderStack();
  }));
  $("#cmp-dim").addEventListener("change", () => { fillCompareSelects(); renderCompare(); });
  $("#cmp-a").addEventListener("change", renderCompare);
  $("#cmp-b").addEventListener("change", renderCompare);

  /* ---------- Start ---------- */
  $("#gen").textContent = D.generated;
  (function () {
    const s = D.stats;
    const ec = s.epochCounts || {};
    const el2 = document.getElementById("corpus-facts");
    if (el2) {
      el2.innerHTML =
        "<strong>" + nf.format(s.screened) + "</strong> Fälle wurden geprüft, " +
        "<strong>" + nf.format(s.cases) + "</strong> haben einen tragfähigen Beleg. " +
        nf.format(s.dropped) + " Kandidaten wurden verworfen, weil die Quelle den Tod der Figur nicht belegt. " +
        "Bei <strong>" + nf.format(s.ageUnknown) + " von " + nf.format(s.cases) + "</strong> Fällen ist die Altersgruppe nicht bestimmbar. " +
        "Als strittig markiert: " + nf.format(s.certainty_flagged) + ". " +
        "Verteilung: " + D.epochs.map(function (e) { return e.label + " " + (ec[e.key] || 0); }).join(" · ") + ".";
    }
  })();
  readHash();
  fillCompareSelects();
  render();
})();
