/* Значки интерфейса: Font Awesome Free 6 (данные — icons_data.js), эмодзи не используются.
   ICO.ico("play") — <span class="ic"><svg…></span>.
   ICO.decorate(root) — заменяет текстовые символы (＋ ⬇ ▶ ✓ …) на значки, ставит значки в меню, на кнопки и в заголовки.
   Вызывается автоматически при любом изменении страницы. */
"use strict";
(function () {
  var NS = "http://www.w3.org/2000/svg";
  var D = window.SG_ICONS || {};

  function ico(name, cls) {
    var span = document.createElement("span");
    span.className = "ic" + (cls ? " " + cls : "");
    span.setAttribute("aria-hidden", "true");
    var def = D[name];
    if (!def) return span;
    var svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", def[0]);
    svg.setAttribute("focusable", "false");
    (Array.isArray(def[1]) ? def[1] : [def[1]]).forEach(function (d) {
      var p = document.createElementNS(NS, "path");
      p.setAttribute("d", d);
      p.setAttribute("fill", "currentColor");
      svg.appendChild(p);
    });
    span.appendChild(svg);
    return span;
  }

  // символы в тексте -> значки
  var GLYPHS = { "＋": "plus", "+": null, "⬆": "upload", "⬇": "download", "▶": "play", "◀": "play:flip", "⟳": "arrows-rotate", "↻": "arrows-rotate",
    "⟲": "link", "✓": "check", "✗": "xmark", "✕": "xmark", "🖶": "print", "📎": "paperclip", "🖼": "image", "🔊": "volume-high", "⚡": "bolt",
    "🖥": "display", "👤": "user", "👥": "user-group", "★": "star", "☆": "star:dim", "☰": "bars", "⚠": "triangle-exclamation", "◐": "circle-half-stroke",
    "■": "stop", "⏱": "stopwatch", "⏭": "forward", "▲": "arrow-up", "▼": "arrow-down" };
  // флаг u обязателен: 🖶 📎 🖼 🔊 🖥 👤 👥 — символы вне BMP (суррогатные пары)
  var GRE = /[＋⬆⬇▶◀⟳↻⟲✓✗✕🖶📎🖼🔊⚡🖥👤👥★☆☰⚠◐■⏱⏭▲▼]/gu;
  var SKIP = /^(SCRIPT|STYLE|TEXTAREA|OPTION|SELECT|INPUT|TITLE|CODE|PRE|svg)$/i;

  function glyphIcon(g) {
    var n = GLYPHS[g] || "";
    var cls = "";
    if (n.indexOf(":") > 0) { cls = n.split(":")[1]; n = n.split(":")[0]; }
    return ico(n, cls);
  }
  function replaceGlyphs(root) {
    var w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        if (!n.nodeValue || !GRE.test(n.nodeValue)) { GRE.lastIndex = 0; return NodeFilter.FILTER_REJECT; }
        GRE.lastIndex = 0;
        for (var p = n.parentNode; p && p !== root.parentNode; p = p.parentNode) {
          if (p.nodeType === 1 && (SKIP.test(p.tagName) || p.classList.contains("katex") || p.isContentEditable)) return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var list = [], n;
    while ((n = w.nextNode())) list.push(n);
    list.forEach(function (node) {
      var parent = node.parentNode, text = node.nodeValue, last = 0, m, frag = document.createDocumentFragment();
      GRE.lastIndex = 0;
      while ((m = GRE.exec(text))) {
        if (m.index > last) frag.appendChild(document.createTextNode(text.slice(last, m.index)));
        var ic = glyphIcon(m[0]);
        // пробел после значка заменяем отступом
        var end = m.index + m[0].length, after = text.charAt(end);
        if (after === " " || after === "\u00a0") { ic.classList.add("mr"); GRE.lastIndex = end + 1; last = end + 1; }
        else last = end;
        frag.appendChild(ic);
      }
      GRE.lastIndex = 0;
      if (last < text.length) frag.appendChild(document.createTextNode(text.slice(last)));
      parent.replaceChild(frag, node);
    });
  }

  // меню: по адресу (не зависит от языка)
  var NAV = { tests: "clipboard-question", test: "clipboard-question", runs: "play", surveys: "square-poll-vertical", exam: "file-pen", examvar: "file-pen", examrun: "file-pen", classes: "school", leavers: "box-archive", psy: "brain",
    admin: "gear", users: "users-gear", years: "calendar", compilers: "code", backup: "database", https: "certificate", audit: "clipboard-list",
    help: "circle-question", about: "circle-info", password: "key", dynamics: "chart-line", bank: "layer-group", favorites: "star", folders: "folder", refs: "book-bookmark" };
  // правила для кнопок и заголовков: русские и белорусские основы
  var RULES = [
    [/удал|выдал|очист/i, "trash-can"], [/печат|друк|бланк/i, "print"], [/excel/i, "file-excel"], [/скачать|экспорт|спампав|выгруз/i, "download"],
    [/загруз|импорт|прикреп|імпарт/i, "upload"], [/сохран|захав|записать/i, "floppy-disk"], [/добав|создат|новый|нов(ая|ое|ую)\b|дадаць|стварыц|стварыць/i, "plus"],
    [/измен|редакт|змяні|перемен|пераназ/i, "pen"], [/^назад|вернуть|назад/i, "arrow-left"], [/закрыть|закрыц|отмена|адмена/i, "xmark"],
    [/найти|поиск|пошук/i, "magnifying-glass"], [/копир|скапі/i, "copy"], [/обнов|пересчит|перепровер|абнав/i, "arrows-rotate"], [/^войти|увайсці/i, "right-to-bracket"],
    [/выйти|выход|выйсці/i, "right-from-bracket"], [/провести|начать|запустить|правесці|пачаць/i, "play"], [/остановить|завершить|закончить|спыніць|завяршыць/i, "stop"],
    [/показать|открыть|смотреть|адкрыць|паказаць/i, "eye"], [/выбыл|выбыў/i, "person-walking-arrow-right"], [/история|гісторыя/i, "clock-rotate-left"], [/архив|архіў/i, "box-archive"],
    [/сбросить пароль|пароль|пароля/i, "key"], [/проверить|праверыць/i, "circle-check"], [/вернуть|вярнуць/i, "rotate-left"]
  ];
  var HEADS = [
    [/архив|выбывш/i, "box-archive"], [/организац/i, "building-columns"], [/шкала|отмет/i, "scale-balanced"], [/связь|schoolgrade/i, "link"],
    [/пароль|безопасн/i, "key"], [/резерв/i, "database"], [/сертификат|https/i, "certificate"], [/результат/i, "chart-simple"], [/ученик|учащ/i, "user-group"],
    [/класс/i, "school"], [/тест/i, "clipboard-question"], [/вопрос/i, "circle-question"], [/анкет/i, "square-poll-vertical"], [/компилятор|код/i, "code"],
    [/настройк/i, "sliders"], [/пользовател/i, "users-gear"], [/год/i, "calendar"], [/блиц/i, "bolt"], [/списыван|проверка/i, "shield-halved"], [/психо/i, "brain"],
    [/файл|картинк/i, "paperclip"], [/язык/i, "language"]
  ];
  function pick(rules, text) {
    for (var i = 0; i < rules.length; i++) if (rules[i][0].test(text)) return rules[i][1];
    return "";
  }
  function plainText(el) {
    var t = "";
    for (var n = el.firstChild; n; n = n.nextSibling) {
      if (n.nodeType === 3) t += n.nodeValue;
      else if (n.nodeType === 1 && !n.classList.contains("ic") && !/^(INPUT|SELECT|TEXTAREA)$/.test(n.tagName)) t += n.textContent;
    }
    return t.replace(/\s+/g, " ").trim();
  }
  function put(el, name) {
    if (!name || !D[name] || el.getAttribute("data-ico")) return;
    el.setAttribute("data-ico", name);
    el.insertBefore(ico(name, "mr"), el.firstChild);
  }

  function decorate(root) {
    root = root || document.body;
    if (!root || !root.querySelectorAll) return;
    replaceGlyphs(root);
    Array.prototype.forEach.call(root.querySelectorAll(".nav a"), function (a) {
      if (a.getAttribute("data-ico")) return;
      var m = /#\/([a-z_]+)/.exec(a.getAttribute("href") || "");
      var n = m && NAV[m[1]];
      if (n) { a.setAttribute("data-ico", n); a.insertBefore(ico(n, "nv"), a.firstChild); }
    });
    Array.prototype.forEach.call(root.querySelectorAll("button, a.btn"), function (b) {
      if (b.getAttribute("data-ico") || b.querySelector(".ic") || b.classList.contains("menu-btn")) return;
      var t = plainText(b);
      if (!t || t.length > 50) return;
      put(b, pick(RULES, t));
    });
    Array.prototype.forEach.call(root.querySelectorAll("h1, .card > h2, .card > h3, .bar > h2"), function (e) {
      if (e.getAttribute("data-ico") || e.querySelector(".ic")) return;
      var t = plainText(e);
      if (!t || t.length > 80) return;
      put(e, pick(HEADS, t));
    });
    Array.prototype.forEach.call(root.querySelectorAll("label.f, .field > label, .field > span.lb"), function (l) {
      if (l.getAttribute("data-ico") || l.querySelector(":scope > .ic")) return;
      var t = plainText(l), n = "";
      if (/фамили|имя|отчеств|логин|фио/i.test(t)) n = "user"; else if (/пароль/i.test(t)) n = "key"; else if (/класс/i.test(t)) n = "school";
      else if (/адрес|url/i.test(t)) n = "globe"; else if (/название|наименован/i.test(t)) n = "tag"; else if (/врем|минут|срок/i.test(t)) n = "clock";
      if (n) {
        l.setAttribute("data-ico", n);
        var tn = null;
        for (var k = l.firstChild; k; k = k.nextSibling) if (k.nodeType === 3 && /\S/.test(k.nodeValue)) { tn = k; break; }
        if (tn) { var w = document.createElement("span"); w.className = "lt"; l.insertBefore(w, tn); w.appendChild(ico(n, "fld mr")); w.appendChild(tn); }
        else l.insertBefore(ico(n, "fld mr"), l.firstChild);
      }
    });
  }

  var timer = null;
  function schedule() { if (!timer) timer = setTimeout(function () { timer = null; decorate(document.body); }, 30); }
  function start() {
    if (window.MutationObserver) new MutationObserver(schedule).observe(document.body, { childList: true, subtree: true, characterData: true });
    schedule();
  }
  window.ICO = { ico: ico, decorate: decorate };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
