/* SchoolTest 2.0 — быстрый поиск Ctrl+K и окно техподдержки */
"use strict";
(function () {
  var h = ST.h, t = ST.t, api = ST.api;
  function ico(n, c) { return window.ICO ? ICO.ico(n, c) : ""; }
  function lsGet(k) { try { var v = JSON.parse(localStorage.getItem(k) || "[]"); return Array.isArray(v) ? v : []; } catch (e) { return []; } }
  function lsSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* приватный режим */ } }

  /* ---------------- техподдержка СЮП ---------------- */
  A.supportUrl = function () {
    var ab = (A.me && A.me.about) || {};
    return ((A.me && A.me.refs && A.me.refs.support_url) || "https://id.syp.by/support.php") + "?from=schooltest&ver=" + encodeURIComponent(ab.version || "") + "&bits=" + (ab.bits || 32) +
      "&school=" + encodeURIComponent((A.me && A.me.settings && A.me.settings.school_name) || "");
  };
  A.supportDialog = function () {
    var url = A.supportUrl(), qr = h("div", { class: "sup-qr" });
    try { qr.innerHTML = QR.svg(url, { size: 200, margin: 2 }); } catch (e) { /* очень длинный адрес */ }
    var ab = (A.me && A.me.about) || {};
    ST.modal(t("Техподдержка СЮП"), h("div", { class: "sup" },
      h("div", null,
        h("p", { style: { marginTop: 0 } }, t("Опишите вопрос или ошибку в форме техподдержки. Версия программы, разрядность и учреждение уже подставлены.")),
        h("p", null, h("a", { class: "btn pri", href: url, target: "_blank", rel: "noopener" }, ico("headset", "mr"), t("Открыть форму"))),
        h("p", { class: "muted small" }, t("На этом компьютере нет интернета? Отсканируйте код камерой телефона — форма откроется на телефоне.")),
        h("p", { class: "muted small" }, "SchoolTest " + (ab.version || "") + " · " + (ab.bits || 32) + " " + t("бит"))), qr));
  };

  /* ---------------- быстрый поиск ---------------- */
  function pages() {
    var out = [];
    Array.prototype.forEach.call(document.querySelectorAll(".side .nav a"), function (a) {
      var href = a.getAttribute("href");
      if (!href || href.charAt(0) !== "#") return;
      out.push({ icon: a.getAttribute("data-ico") || (a.querySelector(".ic") ? "" : "circle-info"), node: a.querySelector(".ic"), title: a.textContent.trim(), href: href, page: true });
    });
    if (A.isAdmin()) (A.ADMIN_TABS || []).forEach(function (x) { out.push({ icon: x[2], title: t("Администрирование") + ": " + t(x[1]), href: "#/" + x[0], page: true }); });
    return out;
  }
  window.addEventListener("hashchange", function () {
    var hs = location.hash.split("?")[0];
    var p = pages().filter(function (x) { return x.href === hs; })[0];
    if (!p || hs === "#/tests") return;
    var r = lsGet("st_recent").filter(function (x) { return x !== hs; }); r.unshift(hs); lsSet("st_recent", r.slice(0, 6));
  });
  A.spotlight = function () {
    if (document.querySelector(".spot-bg") || !A.me) return;
    var bg = h("div", { class: "spot-bg" });
    var inp = h("input", { type: "search", placeholder: t("Раздел или тест…"), autocomplete: "off", "aria-label": t("Быстрый поиск") });
    var list = h("div", { class: "spot-list" });
    var items = [], cur = 0, tests = null, seq = 0;
    function close() { bg.remove(); document.removeEventListener("keydown", onKey, true); }
    function go(it) { close(); location.hash = it.href; }
    function norm(x) { return String(x || "").toLowerCase().replace(/ё/g, "е"); }
    function favs() { return lsGet("st_fav"); }
    function icoOf(it) { return it.node ? it.node.cloneNode(true) : ico(it.icon || "circle-info", "spot-ic"); }
    function render(groups) {
      list.innerHTML = ""; items = [];
      groups.forEach(function (g) {
        if (!g[1].length) return;
        list.appendChild(h("div", { class: "spot-h" }, g[0]));
        g[1].forEach(function (it) {
          var idx = items.length; items.push(it);
          var star = it.page ? h("a", { href: "javascript:void 0", class: "spot-star" + (favs().indexOf(it.href) >= 0 ? " on" : ""), title: t("В избранное"), onclick: function (e) {
            e.stopPropagation(); e.preventDefault();
            var f = favs(), i = f.indexOf(it.href); if (i >= 0) f.splice(i, 1); else f.unshift(it.href); lsSet("st_fav", f.slice(0, 12)); draw(inp.value);
          } }, ico("star")) : null;
          var ic = icoOf(it); if (ic && ic.classList) { ic.classList.add("spot-ic"); }
          list.appendChild(h("div", { class: "spot-it" + (idx === cur ? " on" : ""), onmousemove: function () { if (cur !== idx) { cur = idx; mark(); } }, onclick: function () { go(it); } },
            ic, h("span", { class: "spot-t" }, it.title), it.sub ? h("span", { class: "spot-s" }, it.sub) : null, star));
        });
      });
      if (!items.length) list.appendChild(h("div", { class: "spot-empty" }, t("Ничего не найдено")));
    }
    function mark() { Array.prototype.forEach.call(list.querySelectorAll(".spot-it"), function (e, i) { e.classList.toggle("on", i === cur); if (i === cur) e.scrollIntoView({ block: "nearest" }); }); }
    function draw(q) {
      var my = ++seq; cur = 0;
      var f = norm(q.trim()), P = pages();
      function byHref(hh) { return P.filter(function (x) { return x.href === hh; })[0]; }
      if (!f) {
        var fv = favs().map(byHref).filter(Boolean);
        var rc = lsGet("st_recent").filter(function (x) { return favs().indexOf(x) < 0; }).map(byHref).filter(Boolean);
        render([[t("Избранное"), fv], [t("Недавние"), rc], [t("Все разделы"), fv.length || rc.length ? [] : P.slice(0, 8)]]);
        return;
      }
      var pg = P.filter(function (x) { return norm(x.title).indexOf(f) >= 0; });
      render([[t("Разделы"), pg]]);
      if (f.length < 2) return;
      (tests ? Promise.resolve(tests) : api("GET", "/api/tests").then(function (r) { tests = r; return r; })).then(function (ts) {
        if (my !== seq) return;
        var found = ts.filter(function (x) { return norm(x.title + " " + (x.subject || "")).indexOf(f) >= 0; }).slice(0, 8).map(function (x) {
          return { icon: "clipboard-question", title: x.title, sub: [x.subject, x.grade ? ST.tf("{0} класс", x.grade) : null].filter(Boolean).join(" · "), href: "#/test/" + x.id };
        });
        render([[t("Разделы"), pg], [t("Тесты"), found]]);
      }).catch(function () { });
    }
    function onKey(e) {
      if (e.key === "Escape") { e.preventDefault(); close(); }
      else if (e.key === "ArrowDown") { e.preventDefault(); if (items.length) { cur = (cur + 1) % items.length; mark(); } }
      else if (e.key === "ArrowUp") { e.preventDefault(); if (items.length) { cur = (cur - 1 + items.length) % items.length; mark(); } }
      else if (e.key === "Enter") { e.preventDefault(); if (items[cur]) go(items[cur]); }
    }
    var tmr = null;
    inp.addEventListener("input", function () { clearTimeout(tmr); tmr = setTimeout(function () { draw(inp.value); }, 140); });
    bg.addEventListener("mousedown", function (e) { if (e.target === bg) close(); });
    document.addEventListener("keydown", onKey, true);
    bg.appendChild(h("div", { class: "spot" }, h("div", { class: "spot-in" }, ico("magnifying-glass", "spot-ic"), inp, h("kbd", null, "Esc")), list,
      h("div", { class: "spot-foot" }, h("span", null, h("kbd", null, "↑"), h("kbd", null, "↓"), " " + t("выбор")), h("span", null, h("kbd", null, "Enter"), " " + t("открыть")), h("span", null, ico("star"), " — " + t("в избранное")))));
    document.body.appendChild(bg);
    draw("");
    setTimeout(function () { inp.focus(); }, 20);
  };
  document.addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && !e.altKey && /^[kKлЛ]$/.test(e.key) && A.me && document.querySelector(".side")) { e.preventDefault(); A.spotlight(); }
  });
})();
