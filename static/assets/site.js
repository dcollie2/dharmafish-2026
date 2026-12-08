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
  var ths = $$("[data-thought]");
  if (ths.length) {
    fetch(BASE + "assets/thoughts.json").then(function (r) { return r.json(); }).then(function (list) {
      if (!list.length) return;
      ths.forEach(function (th) {
        var i = Math.floor(Math.random() * list.length);
        var body = $(".thought-body", th), next = $("[data-thought-next]", th);
        body.innerHTML = list[i];
        if (next) {
          next.hidden = false;
          next.addEventListener("click", function () { i = (i + 1 + Math.floor(Math.random() * (list.length - 1))) % list.length; body.innerHTML = list[i]; });
        }
      });
    }).catch(function () { ths.forEach(function (th) { if (!$(".thought-body", th).textContent.trim()) th.hidden = true; }); });
  }

  // "More" menu: close when clicking elsewhere or pressing Escape
  var more = $(".sitenav .more details");
  if (more) {
    document.addEventListener("click", function (e) { if (more.open && !more.contains(e.target)) more.open = false; });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && more.open) { more.open = false; $("summary", more).focus(); } });
  }

  // musician birthdays in the tracking strip: today, else later this month
  var bd = $("[data-birthday]");
  if (bd) {
    fetch(BASE + "assets/birthdays.json").then(function (r) { return r.json(); }).then(function (list) {
      var now = new Date(), m = now.getMonth() + 1, d = now.getDate();
      var months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
      var today = list.filter(function (x) { return x.m === m && x.d === d; });
      var soon = list.filter(function (x) { return x.m === m && x.d > d; }).sort(function (a, b) { return a.d - b.d; });
      var pick = today.length ? today : soon.slice(0, 1);
      if (!pick.length) return;
      bd.innerHTML = " · Happy birthday" + (today.length ? " today" : "") + " to " + pick.map(function (x) {
        return '<a href="' + x.u + '"></a> (' + months[x.m - 1] + " " + x.d + ")";
      }).join(" and ");
      $$("a", bd).forEach(function (a, k) { a.textContent = pick[k].n; });
      bd.hidden = false;
    }).catch(function () {});
  }

  // home page: show a random illustrated wish
  var wc = $("[data-wish]");
  if (wc) {
    try {
      var ws = JSON.parse($("[data-wishes]", wc).textContent);
      var w = ws[Math.floor(Math.random() * ws.length)];
      if (w) {
        $(".wish-link", wc).href = BASE + "wishes/#wish-" + w.id;
        $(".sticker", wc).src = w.i;
        $(".wish-title", wc).textContent = w.t;
        $(".wish-desc", wc).textContent = w.d;
      }
    } catch (e) {}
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

// Visit with Boris: checkers, Ask Boris and the Akvarium Name Generator (all from the 2001 site).
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var BASE = window.SITE_BASE || "/";

  // ---- Akvarium Name Generator: letters a=1..z=26, summed, mod 90 (the 2001 algorithm)
  var ng = $("[data-namegen]");
  if (ng) {
    var names = JSON.parse($("[data-names]").textContent);
    ng.addEventListener("submit", function (e) {
      e.preventDefault();
      var full = (ng.first.value + ng.last.value).toLowerCase(), x = 0, cur = 0;
      for (var i = 0; i < full.length; i++) {
        var c = full.charCodeAt(i);
        if (c >= 97 && c <= 122) cur = c - 96;
        x += cur; // like the original, a non-letter repeats the previous letter's value
      }
      var out = $("[data-namegen-out]");
      if (!full.trim()) { out.textContent = "Do you not know who you are? Type a name first."; return; }
      var n = names[x % 90];
      out.innerHTML = "";
      if (n) {
        out.appendChild(document.createTextNode("Your Akvarium name is "));
        var b = document.createElement("strong"); b.textContent = n; out.appendChild(b);
        out.appendChild(document.createTextNode(". I hope you like it."));
      } else {
        out.textContent = "Your Akvarium name has not been revealed yet. The Bodhisattvas are still meditating on it.";
      }
    });
  }

  // ---- Ask Boris: the 2001 answers were server-side and lost, so these are new.
  // The same question always gets the same answer.
  var ask = $("[data-ask]");
  if (ask) {
    var answers = [
      "Da.", "Nyet.", "Da. Davai!", "Nyet. Kak strana.", "Da, but only on Tuesdays.",
      "Nyet, my friend. Life has rules.", "Ask me again after tea.", "It is Karma. There is nothing I can do about it.",
      "Perhaps. You can do anything if you want. If you want.", "The fastest fish already knows the answer.",
      "Da, if the moon agrees.", "Nyet. But it would make a good song.", "Tchoooo!", "Ask the Bodhisattvas. I am busy being a thangka."
    ];
    ask.addEventListener("submit", function (e) {
      e.preventDefault();
      var q = ask.q.value.trim().toLowerCase().replace(/[^\p{L}\p{N} ]/gu, "").replace(/\s+/g, " ");
      var out = $("[data-ask-answer]");
      if (!q) { out.textContent = "Silence is also a question. Here is my answer: …"; return; }
      var h = 0;
      for (var i = 0; i < q.length; i++) h = (h * 31 + q.charCodeAt(i)) >>> 0;
      out.textContent = "Boris says: " + answers[h % answers.length];
    });
  }

  // ---- Checkers. Board cells hold 0 (empty), 1 / 2 (pilgrim / pilgrim king), -1 / -2 (Boris / Boris king).
  // Pilgrims start at the bottom and move up (row index decreasing).
  var root = $("[data-checkers]");
  if (!root) return;
  var boardEl = $(".board", root), msgEl = $("[data-checkers-msg]", root);
  var board, sel, chain, busy, over, cells = [];
  var IMG_YOU = BASE + "img/ornament/pilgrim-piece.gif", IMG_ME = BASE + "img/ornament/boris-piece.gif";

  function say(s) { msgEl.textContent = s; }
  function dark(r, c) { return (r + c) % 2 === 1; }
  function owner(v) { return v > 0 ? 1 : v < 0 ? -1 : 0; }
  function king(v) { return Math.abs(v) === 2; }
  function dirs(v) { return king(v) ? [-1, 1] : (v > 0 ? [-1] : [1]); }
  function inb(r, c) { return r >= 0 && r < 8 && c >= 0 && c < 8; }

  function movesFor(r, c, onlyJumps) {
    var v = board[r][c], out = [];
    dirs(v).forEach(function (dr) {
      [-1, 1].forEach(function (dc) {
        var r1 = r + dr, c1 = c + dc, r2 = r + 2 * dr, c2 = c + 2 * dc;
        if (!onlyJumps && inb(r1, c1) && board[r1][c1] === 0) out.push({ r: r, c: c, tr: r1, tc: c1, jump: false });
        if (inb(r2, c2) && board[r2][c2] === 0 && owner(board[r1][c1]) === -owner(v)) out.push({ r: r, c: c, tr: r2, tc: c2, jump: true, mr: r1, mc: c1 });
      });
    });
    return out;
  }
  function allMoves(side) {
    var out = [];
    for (var r = 0; r < 8; r++) for (var c = 0; c < 8; c++) if (owner(board[r][c]) === side) out = out.concat(movesFor(r, c, false));
    return out;
  }
  function apply(m) {
    var v = board[m.r][m.c];
    board[m.r][m.c] = 0;
    if (m.jump) board[m.mr][m.mc] = 0;
    var crowned = false;
    if (v === 1 && m.tr === 0) { v = 2; crowned = true; }
    if (v === -1 && m.tr === 7) { v = -2; crowned = true; }
    board[m.tr][m.tc] = v;
    return crowned;
  }
  function count(side) {
    var n = 0;
    for (var r = 0; r < 8; r++) for (var c = 0; c < 8; c++) if (owner(board[r][c]) === side) n++;
    return n;
  }

  function render() {
    for (var r = 0; r < 8; r++) for (var c = 0; c < 8; c++) {
      var b = cells[r][c], v = board[r][c];
      b.innerHTML = "";
      b.classList.toggle("sel", !!sel && sel.r === r && sel.c === c);
      if (v) {
        var img = document.createElement("img");
        img.src = v > 0 ? IMG_YOU : IMG_ME; img.alt = "";
        b.appendChild(img);
        if (king(v)) { var k = document.createElement("span"); k.className = "crown"; k.textContent = "♛"; b.appendChild(k); }
      }
      var label = v === 0 ? "empty" : (v > 0 ? "your " : "Boris’s ") + (king(v) ? "king" : "piece");
      b.setAttribute("aria-label", "Row " + (8 - r) + ", column " + (c + 1) + ": " + label);
    }
    $("[data-count-you]", root).textContent = count(1);
    $("[data-count-me]", root).textContent = count(-1);
  }

  function checkEnd() {
    if (!count(-1) || !allMoves(-1).length) { over = true; say("You beat me. I know it’s Karma and there’s nothing I can do against it."); return true; }
    if (!count(1) || !allMoves(1).length) { over = true; say("I have defeated you. Let’s drink tea."); return true; }
    return false;
  }

  function safeAfter(m) {
    // would the piece be capturable right after this move?
    var saved = board.map(function (row) { return row.slice(); });
    apply(m);
    var danger = allMoves(1).some(function (x) { return x.jump && x.mr === m.tr && x.mc === m.tc; });
    board = saved;
    return !danger;
  }

  function borisTurn() {
    busy = true;
    setTimeout(function () {
      var moves = allMoves(-1);
      var jumps = moves.filter(function (m) { return m.jump; });
      var pick;
      if (jumps.length) pick = jumps[Math.floor(Math.random() * jumps.length)];
      else {
        var safe = moves.filter(safeAfter);
        var pool = safe.length ? safe : moves;
        // prefer advancing toward the far row a little
        pool.sort(function (a, b) { return b.tr - a.tr; });
        pick = pool[Math.floor(Math.random() * Math.min(3, pool.length))];
      }
      if (!pick) { checkEnd(); busy = false; return; }
      var crowned = apply(pick);
      render();
      // keep jumping with the same piece if possible
      function more(r, c) {
        var next = (crowned || r < 0) ? [] : movesFor(r, c, true);
        if (next.length) {
          setTimeout(function () {
            var n = next[Math.floor(Math.random() * next.length)];
            crowned = apply(n); render(); more(n.tr, n.tc);
          }, 450);
        } else {
          busy = false;
          if (!checkEnd()) say(pick.jump ? "Ok. It’s your turn. You will not make me paranoid." : "Ok. It’s your turn. You may make your move. Davai.");
        }
      }
      if (pick.jump) more(pick.tr, pick.tc); else more(-1, -1);
    }, 600);
  }

  function click(r, c) {
    if (over) { say("The game is over. Start again, or have some tea."); return; }
    if (busy) { say("It’s not your turn yet. You will not make me paranoid, Kenny."); return; }
    var v = board[r][c];
    if (owner(v) === 1) {
      if (chain) {
        if (chain.r === r && chain.c === c) { chain = sel = null; render(); borisTurn(); }
        else say("Finish the jump with the same piece, or click it to stay still.");
        return;
      }
      sel = (sel && sel.r === r && sel.c === c) ? null : { r: r, c: c };
      render();
      return;
    }
    if (!sel) { say("First click one of your pieces, then click where you want to move it. Maybe a song will help you relax?"); return; }
    if (!dark(r, c) || v !== 0) { say("You may only move diagonally. Life has rules, my friend."); return; }
    var m = movesFor(sel.r, sel.c, !!chain).filter(function (x) { return x.tr === r && x.tc === c; })[0];
    if (!m) { say("Invalid move. You may only move diagonally. Life has rules, my friend."); return; }
    var crowned = apply(m);
    if (m.jump && !crowned && movesFor(r, c, true).length) {
      chain = sel = { r: r, c: c };
      render();
      say("You may complete the double jump or click your piece to stay still. You can do anything if you want. If you want.");
      return;
    }
    chain = sel = null;
    render();
    if (!checkEnd()) borisTurn();
  }

  function reset() {
    board = [];
    for (var r = 0; r < 8; r++) {
      board.push([]);
      for (var c = 0; c < 8; c++) board[r].push(dark(r, c) ? (r < 3 ? -1 : r > 4 ? 1 : 0) : 0);
    }
    sel = chain = null; busy = over = false;
    render();
    say("Make your move. Davai.");
  }

  for (var r = 0; r < 8; r++) {
    cells.push([]);
    for (var c = 0; c < 8; c++) {
      var b = document.createElement(dark(r, c) ? "button" : "span");
      b.className = "sq " + (dark(r, c) ? "dark" : "light");
      if (dark(r, c)) { b.type = "button"; b.addEventListener("click", click.bind(null, r, c)); }
      boardEl.appendChild(b);
      cells[r].push(b);
    }
  }
  $("[data-checkers-reset]", root).addEventListener("click", reset);
  reset();
})();
