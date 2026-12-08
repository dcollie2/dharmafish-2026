(function () {
  "use strict";
  var BASE = window.SITE_BASE || "/";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  function norm(s) {
    return (s || "").toLowerCase().replace(/ё/g, "е").normalize("NFD").replace(/[\u0300-\u036f]/g, "")
      .replace(/[й]/g, "и").replace(/[«»"“”„'’.,!?;:()\-–—]/g, " ").replace(/\s+/g, " ").trim();
  }

  // mobile nav
  var tog = $(".nav-toggle"), nav = $("#sitenav");
  if (tog && nav) tog.addEventListener("click", function () {
    var open = nav.classList.toggle("open");
    tog.setAttribute("aria-expanded", open ? "true" : "false");
  });

  // thought for the day
  var th = $("[data-thought]");
  if (th) {
    fetch(BASE + "assets/thoughts.json").then(function (r) { return r.json(); }).then(function (list) {
      if (!list.length) return;
      $(".thought-body", th).innerHTML = list[Math.floor(Math.random() * list.length)];
    }).catch(function () { th.hidden = true; });
  }

  // generic list filters
  $$("[data-list-filter]").forEach(function (input) {
    var root = $(input.getAttribute("data-list-filter"));
    var items = $$("li[data-text]", root);
    var onlyT = $("[data-only-translated]"), onlyI = $("[data-only-ivanov]");
    var empty = root.parentNode.querySelector(".empty");
    function run() {
      var q = norm(input.value), shown = 0;
      items.forEach(function (li) {
        var ok = !q || norm(li.getAttribute("data-text")).indexOf(q) !== -1;
        if (ok && onlyT && onlyT.checked) ok = !!li.querySelector(".mini");
        if (ok && onlyI && onlyI.checked) ok = li.hasAttribute("data-ivanov");
        li.hidden = !ok; if (ok) shown++;
      });
      $$("h2", root).forEach(function (h) {
        var ul = h.nextElementSibling;
        if (ul) { var any = $$("li", ul).some(function (li) { return !li.hidden; }); h.hidden = !any; ul.hidden = !any; }
      });
      if (empty) empty.hidden = shown > 0;
    }
    input.addEventListener("input", run);
    if (onlyT) onlyT.addEventListener("change", run);
    if (onlyI) onlyI.addEventListener("change", run);
  });

  // album grid tools
  var tools = $("[data-album-tools]");
  if (tools) {
    var grid = tools.nextElementSibling, cards = $$(".card", grid), cat = "";
    var text = $("[data-text]", tools), sort = $("[data-sort]", tools), empty = $(".empty");
    function apply() {
      var q = norm(text.value), shown = 0;
      cards.forEach(function (c) {
        var ok = (!cat || c.dataset.cat === cat) && (!q || norm(c.textContent).indexOf(q) !== -1);
        c.hidden = !ok; if (ok) shown++;
      });
      empty.hidden = shown > 0;
    }
    $$(".chip", tools).forEach(function (b) {
      b.addEventListener("click", function () {
        $$(".chip", tools).forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on"); cat = b.dataset.filter; apply();
      });
    });
    text.addEventListener("input", apply);
    sort.addEventListener("change", function () {
      var by = sort.value;
      cards.sort(function (a, b) {
        if (by === "title") return a.dataset.title.localeCompare(b.dataset.title);
        return (parseInt(a.dataset.year, 10) || 9999) - (parseInt(b.dataset.year, 10) || 9999) || a.dataset.title.localeCompare(b.dataset.title);
      });
      cards.forEach(function (c) { grid.appendChild(c); });
    });
  }

  // lyrics/translation layout
  var vt = $(".view-toggle");
  if (vt) {
    var body = $(".song-body");
    var pref = localStorage.getItem("df-view");
    function setView(v) {
      body.classList.toggle("side", v === "side");
      $$(".chip", vt).forEach(function (b) { b.classList.toggle("on", b.dataset.view === v); });
      try { localStorage.setItem("df-view", v); } catch (e) {}
    }
    if (pref) setView(pref);
    $$(".chip", vt).forEach(function (b) { b.addEventListener("click", function () { setView(b.dataset.view); }); });
  }

  // search
  var form = $("[data-search-form]");
  if (form) {
    var input = $("input", form), out = $("[data-search-results]"), status = $("[data-search-status]");
    var type = "", index = null, timer = null;
    var LABEL = { album: "Album", song: "Song", translation: "Translation", musician: "Musician", page: "Page" };
    var params = new URLSearchParams(location.search);
    if (params.get("q")) input.value = params.get("q");
    if (params.get("type")) type = params.get("type");

    function esc(s) { return s.replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
    function load() {
      if (index) return Promise.resolve(index);
      status.textContent = "Loading the index…";
      return fetch(BASE + "assets/search-index.json").then(function (r) { return r.json(); }).then(function (d) {
        index = d.map(function (e) { e.nh = norm(e.h); e.ns = norm(e.s); e.nk = norm(e.k); e.nx = norm(e.x); return e; });
        return index;
      });
    }
    function snippet(text, terms) {
      var lower = norm(text), pos = -1;
      for (var i = 0; i < terms.length && pos < 0; i++) pos = lower.indexOf(terms[i]);
      // norm() can change length (e.g. punctuation collapsing), so search the raw text loosely
      var raw = text, start = 0;
      if (pos >= 0) {
        var re = new RegExp(terms[0].replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/е/g, "[её]").replace(/и/g, "[ий]"), "i");
        var m = re.exec(raw); if (m) start = Math.max(0, m.index - 60);
      }
      var s = raw.slice(start, start + 200);
      var h = esc((start > 0 ? "…" : "") + s + (start + 200 < raw.length ? "…" : ""));
      terms.forEach(function (t) {
        if (t.length < 2) return;
        var re = new RegExp("(" + esc(t).replace(/[.*+?^${}()|[\]\\]/g, "\\$&").replace(/е/g, "[её]").replace(/и/g, "[ий]") + ")", "gi");
        h = h.replace(re, "<mark>$1</mark>");
      });
      return h;
    }
    function run() {
      var q = norm(input.value);
      var url = new URL(location.href);
      if (q) url.searchParams.set("q", input.value); else url.searchParams.delete("q");
      if (type) url.searchParams.set("type", type); else url.searchParams.delete("type");
      history.replaceState(null, "", url);
      if (!q) { out.innerHTML = ""; status.textContent = "Type to search. Works with Russian or English, and ignores ё/е."; return; }
      load().then(function (idx) {
        var terms = q.split(" ").filter(Boolean);
        var res = [];
        idx.forEach(function (e) {
          if (type && e.t !== type) return;
          var score = 0;
          for (var i = 0; i < terms.length; i++) {
            var t = terms[i], s = 0;
            if (e.nh === q) s += 100;
            if (e.nh.indexOf(t) === 0) s += 30; else if (e.nh.indexOf(t) !== -1) s += 20;
            if (e.ns.indexOf(t) !== -1 || e.nk.indexOf(t) !== -1) s += 12;
            if (e.nx.indexOf(t) !== -1) s += 3;
            if (!s) return;
            score += s;
          }
          if (e.nx.indexOf(q) !== -1 && terms.length > 1) score += 15;
          if (e.t === "album") score += 2;
          res.push([score, e]);
        });
        res.sort(function (a, b) { return b[0] - a[0]; });
        status.textContent = res.length ? res.length + " result" + (res.length === 1 ? "" : "s") + (res.length > 100 ? ", showing the first 100" : "") : "Nothing found. Try fewer words, or the other alphabet.";
        out.innerHTML = res.slice(0, 100).map(function (r) {
          var e = r[1];
          var hitBody = e.nx && terms.some(function (t) { return e.nh.indexOf(t) === -1 && e.nx.indexOf(t) !== -1; });
          return '<li><span class="rtype">' + LABEL[e.t] + '</span><a href="' + BASE + e.u + '">' + esc(e.h) + "</a>" +
            (e.s ? ' <span class="rsub">' + esc(e.s) + "</span>" : "") +
            (hitBody ? '<div class="rsnip">' + snippet(e.x, terms) + "</div>" : "") + "</li>";
        }).join("");
      });
    }
    $$("[data-search-filters] .chip").forEach(function (b) {
      if (b.dataset.type === type) { $$("[data-search-filters] .chip").forEach(function (x) { x.classList.remove("on"); }); b.classList.add("on"); }
      b.addEventListener("click", function () {
        $$("[data-search-filters] .chip").forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on"); type = b.dataset.type; run();
      });
    });
    form.addEventListener("submit", function (e) { e.preventDefault(); run(); });
    input.addEventListener("input", function () { clearTimeout(timer); timer = setTimeout(run, 160); });
    if (input.value) run();
  }
})();

// Old-site addresses (pre-2009 CMS and the Rails site) land on the 404 page: send them to their new home.
(function () {
  var note = document.querySelector("[data-old-redirect]");
  if (!note) return;
  var BASE = window.SITE_BASE || "/";
  var path = location.pathname, q = new URLSearchParams(location.search);
  var rel = path.indexOf(BASE) === 0 ? path.slice(BASE.length) : path.replace(/^\//, "");
  fetch(BASE + "assets/old-ids.json").then(function (r) { return r.json(); }).then(function (m) {
    var dest = null, cid = q.get("content_id");
    if (cid) {
      if (m.ids.album[cid]) dest = "albums/" + m.ids.album[cid] + "/";
      else if (m.ids.song[cid]) dest = "songs/" + m.ids.song[cid] + "/";
      else if (m.ids.musician[cid]) dest = "musicians/" + m.ids.musician[cid] + "/";
    }
    var sec = rel.match(/^s(\d{4})\//);
    if (!dest && sec && sec[1] in m.sections) dest = m.sections[sec[1]];
    if (!dest && /ivanovs_beatles/.test(rel)) dest = "pages/ivanov/";
    if (!dest && /^resource_categories/.test(rel)) dest = "resources/";
    if (!dest && /^(topics|guest_book|index\.htm)/.test(rel)) dest = "";
    var rails = rel.match(/^(albums|songs|musicians|categories)\/(\d+)\/?$/);
    if (!dest && rails && !/\/$/.test(rel)) dest = rel + "/";
    if (dest !== null) { note.hidden = false; location.replace(BASE + dest); }
  }).catch(function () {});
})();
