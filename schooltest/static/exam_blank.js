/* SchoolTest — бланк ответов ЦЭ/ЦТ (1.7.2): общий виджет для экрана ученика и для ввода с бумажных бланков.
   ExamBlank.build({na, nb, value}) -> {el, get(), set(v)};  ExamBlank.printHtml({...}) — чистый бланк для печати. */
"use strict";
window.ExamBlank = (function () {
  var h = ST.h, t = ST.t;
  var OPTS = [1, 2, 3, 4, 5], MAX_CANCEL = 6, MAX_REPLACE = 4;

  function num(inp) { var v = parseInt(inp.value, 10); return isNaN(v) ? 0 : v; }

  function build(o) {
    var na = o.na, nb = o.nb;
    var marks = {};                       // n -> {1:true}
    var root = h("div", { class: "xb" });

    /* ---- часть А */
    var gridA = h("div", { class: "xb-a" });
    var btns = {};
    for (var n = 1; n <= na; n++) {
      (function (n) {
        var row = h("div", { class: "xb-arow" }, h("span", { class: "xb-n" }, "A" + n));
        OPTS.forEach(function (k) {
          var b = h("button", { type: "button", class: "xb-opt", "aria-pressed": "false", "aria-label": "A" + n + " — " + k,
            onclick: function () {
              var s = marks[n] || (marks[n] = {});
              if (s[k]) delete s[k]; else s[k] = true;
              b.setAttribute("aria-pressed", s[k] ? "true" : "false");
              b.className = "xb-opt" + (s[k] ? " on" : "");
            } }, String(k));
          (btns[n] = btns[n] || {})[k] = b;
          row.appendChild(b);
        });
        gridA.appendChild(row);
      })(n);
    }
    root.appendChild(h("h3", null, t("Часть А")));
    root.appendChild(h("p", { class: "muted small" }, t("Отметьте номер(а) верного ответа в каждом задании.")));
    root.appendChild(gridA);

    /* ---- отмена ошибочных отметок */
    var cancelRows = [];
    var cancelBox = h("div", { class: "xb-pairs" });
    for (var c = 0; c < MAX_CANCEL; c++) {
      var q = h("input", { type: "number", min: 1, max: na, inputmode: "numeric", "aria-label": t("№ вопроса") });
      var m = h("input", { type: "number", min: 1, max: 5, inputmode: "numeric", "aria-label": t("№ метки") });
      cancelRows.push([q, m]);
      cancelBox.appendChild(h("div", { class: "xb-pair" }, q, h("span", null, "–"), m));
    }
    root.appendChild(h("h4", null, t("Отмена ошибочных отметок в части А")));
    root.appendChild(h("p", { class: "muted small" }, t("Номер задания и номер метки, которую нужно считать снятой (не более 6).")));
    root.appendChild(cancelBox);

    /* ---- часть В */
    var bInputs = {};
    var gridB = h("div", { class: "xb-b" });
    for (var i = 1; i <= nb; i++) {
      var inp = h("input", { type: "text", maxlength: 60, autocomplete: "off", autocapitalize: "off", spellcheck: "false",
        "aria-label": "B" + i });
      bInputs[i] = inp;
      gridB.appendChild(h("label", { class: "xb-brow" }, h("span", { class: "xb-n" }, "B" + i), inp));
    }
    root.appendChild(h("h3", null, t("Часть В")));
    root.appendChild(h("p", { class: "muted small" }, t("Запишите краткий ответ без пробелов и единиц измерения.")));
    root.appendChild(gridB);

    /* ---- замена ответов части В */
    var repRows = [];
    var repBox = h("div", { class: "xb-pairs wide" });
    for (var r = 0; r < MAX_REPLACE; r++) {
      var rn = h("input", { type: "number", min: 1, max: nb, inputmode: "numeric", "aria-label": t("№ задания") });
      var rv = h("input", { type: "text", maxlength: 60, autocomplete: "off", "aria-label": t("Верный ответ") });
      repRows.push([rn, rv]);
      repBox.appendChild(h("div", { class: "xb-pair" }, h("span", null, "B"), rn, h("span", null, "–"), rv));
    }
    root.appendChild(h("h4", null, t("Замена ошибочных ответов в части В")));
    root.appendChild(h("p", { class: "muted small" }, t("Номер задания и новый ответ (не более 4).")));
    root.appendChild(repBox);

    function get() {
      var a = {};
      Object.keys(marks).forEach(function (k) {
        var list = Object.keys(marks[k]).filter(function (x) { return marks[k][x]; }).map(Number).sort();
        if (list.length) a[k] = list;
      });
      var b = {};
      Object.keys(bInputs).forEach(function (k) { var v = bInputs[k].value.trim(); if (v) b[k] = v; });
      var cancel = cancelRows.map(function (p) { return [num(p[0]), num(p[1])]; }).filter(function (p) { return p[0] && p[1]; });
      var replace = repRows.map(function (p) { return [num(p[0]), p[1].value.trim()]; }).filter(function (p) { return p[0] && p[1]; });
      return { a: a, b: b, cancel: cancel, replace: replace };
    }
    function reset() {
      Object.keys(btns).forEach(function (n) { Object.keys(btns[n]).forEach(function (k) {
        btns[n][k].className = "xb-opt"; btns[n][k].setAttribute("aria-pressed", "false"); }); });
      marks = {};
      Object.keys(bInputs).forEach(function (k) { bInputs[k].value = ""; });
      cancelRows.concat(repRows).forEach(function (p) { p[0].value = ""; p[1].value = ""; });
    }
    function set(v) {
      reset();
      v = v || {};
      Object.keys(v.a || {}).forEach(function (n) {
        (v.a[n] || []).forEach(function (k) {
          if (btns[n] && btns[n][k]) { (marks[n] = marks[n] || {})[k] = true; btns[n][k].className = "xb-opt on"; btns[n][k].setAttribute("aria-pressed", "true"); }
        });
      });
      Object.keys(v.b || {}).forEach(function (k) { if (bInputs[k]) bInputs[k].value = v.b[k]; });
      (v.cancel || []).slice(0, MAX_CANCEL).forEach(function (p, i) { cancelRows[i][0].value = p[0]; cancelRows[i][1].value = p[1]; });
      (v.replace || []).slice(0, MAX_REPLACE).forEach(function (p, i) { repRows[i][0].value = p[0]; repRows[i][1].value = p[1]; });
    }
    if (o.value) set(o.value);
    return { el: root, get: get, set: set, reset: reset };
  }

  /* ---------- печать чистого бланка (белый фон, чёрный текст) ---------- */
  var PRINT_CSS =
    ".xp{page-break-after:always;font:12px Arial,sans-serif;color:#000}.xp:last-child{page-break-after:auto}" +
    ".xp h1{font-size:16px;text-align:center;margin:0 0 6px}.xp .row{display:flex;gap:14px;margin:4px 0;align-items:center}" +
    ".xp .box{border:1.5px solid #000;padding:2px 10px;min-width:60px;text-align:center;font-weight:bold}" +
    ".xp .fio{flex:1;border-bottom:1px solid #000;padding:2px 4px;min-height:18px}" +
    ".xp table{border-collapse:collapse;width:auto}.xp td,.xp th{border:1px solid #000;padding:1px 5px;text-align:center;font-size:11px}" +
    ".xp .cols{display:flex;gap:10px;align-items:flex-start}.xp .circ{display:inline-block;width:15px;height:15px;border:1px solid #000;border-radius:50%;line-height:15px;font-size:10px}" +
    ".xp h2{font-size:13px;margin:10px 0 3px}.xp .bcell{height:20px;min-width:150px;text-align:left}.xp small{font-size:10px}";

  function printHtml(o) {
    var esc = ST.esc, na = o.na, nb = o.nb;
    function colA(from, to) {
      var rows = "";
      for (var n = from; n <= to && n <= na; n++) {
        rows += "<tr><th>A" + n + "</th>" + OPTS.map(function (k) { return "<td><span class='circ'>" + k + "</span></td>"; }).join("") + "</tr>";
      }
      return "<table>" + rows + "</table>";
    }
    var per = Math.ceil(na / 3) || 1;
    var cancel = "";
    for (var i = 0; i < MAX_CANCEL; i++) cancel += "<tr><td style='width:52px'>&nbsp;</td><td style='width:52px'>&nbsp;</td></tr>";
    var rep = "";
    for (var j = 0; j < MAX_REPLACE; j++) rep += "<tr><td style='width:42px'>B</td><td class='bcell'>&nbsp;</td></tr>";
    var b = "";
    for (var k = 1; k <= nb; k++) b += "<tr><th>B" + k + "</th><td class='bcell'>&nbsp;</td></tr>";
    return "<div class='xp'><h1>" + esc(t("БЛАНК ОТВЕТОВ")) + " — " + esc(t("подготовка к ЦЭ/ЦТ")) + "</h1>" +
      "<div class='row'><span>" + esc(t("Предмет")) + ":</span><span class='box'>" + esc(o.subject_num || "") + "</span>" +
      "<span>" + esc(o.subject_name || "") + "</span><span style='flex:1'></span><span>" + esc(t("Вариант")) + ":</span><span class='box'>" +
      esc(o.variant_no || "") + "</span></div>" +
      "<div class='row'><span>" + esc(t("Учащийся")) + ":</span><span class='fio'>" + esc(o.fio || "") + "</span></div>" +
      "<h2>" + esc(t("Часть А")) + "</h2><div class='cols'>" + colA(1, per) + colA(per + 1, per * 2) + colA(per * 2 + 1, na) + "</div>" +
      "<h2>" + esc(t("Отмена ошибочных отметок в части А")) + "</h2><table><tr><th>" + esc(t("№ вопроса")) + "</th><th>" + esc(t("№ метки")) + "</th></tr>" + cancel + "</table>" +
      "<h2>" + esc(t("Часть В")) + "</h2><div class='cols'><table>" + b + "</table>" +
      "<div><small>" + esc(t("Замена ошибочных ответов в части В")) + "</small><table>" + rep + "</table></div></div></div>";
  }

  return { build: build, printHtml: printHtml, PRINT_CSS: PRINT_CSS };
})();
