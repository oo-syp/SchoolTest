/* Бланк ответов ЦТ/ЦЭ для печати: векторный чертёж по образцу РИКЗ, адаптированный под чёрно-белую печать.
   Координаты — в пикселях образца (ширина 923). Бланк строится «под вариант»: рисуются только клетки заданий варианта,
   раздел части А занимает один или два блока, часть В — столько строк, сколько нужно.
   ExamSheet.svg({na, nb, subject_num, variant_no}) -> строка <svg>;  ExamSheet.PRINT_CSS — стили страницы. */
(function () {
  "use strict";
  var W = 923;
  var FONT = "Arial,Helvetica,'Liberation Sans',sans-serif";
  var CYR = "АБВГДЕЖЗИЙІКЛМНОПРСТУЎФХЦЧШЩЪЫЬЭЮЯ'".split("");
  var GRAY = "#555";
  var LIGHT = "#777";

  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;"); }
  function n1(x) { return Math.round(x * 10) / 10; }

  function svg(o) {
    o = o || {};
    var na = Math.max(0, +o.na || 0), nb = Math.max(0, +o.nb || 0);
    var out = [];
    function add(s) { out.push(s); }
    function rect(x, y, w, h, sw, fill, rx) {
      add('<rect x="' + n1(x) + '" y="' + n1(y) + '" width="' + n1(w) + '" height="' + n1(h) + '"' + (rx ? ' rx="' + rx + '"' : "") +
        ' fill="' + (fill || "none") + '" stroke="#000" stroke-width="' + sw + '"/>');
    }
    function line(x1, y1, x2, y2, sw, col) {
      add('<line x1="' + n1(x1) + '" y1="' + n1(y1) + '" x2="' + n1(x2) + '" y2="' + n1(y2) + '" stroke="' + (col || "#000") + '" stroke-width="' + sw + '"/>');
    }
    function text(x, y, s, size, o2) {
      o2 = o2 || {};
      add('<text x="' + n1(x) + '" y="' + n1(y) + '" font-size="' + size + '" fill="' + (o2.fill || "#000") + '"' +
        (o2.bold ? ' font-weight="700"' : "") + (o2.italic ? ' font-style="italic"' : "") +
        (o2.anchor ? ' text-anchor="' + o2.anchor + '"' : "") + (o2.rot ? ' transform="rotate(' + o2.rot + " " + n1(x) + " " + n1(y) + ')"' : "") +
        (o2.len ? ' textLength="' + o2.len + '" lengthAdjust="spacingAndGlyphs"' : "") + ">" + esc(s) + "</text>");
    }
    function bi(x, y, ru, by, size, o2) {         // русская строка и белорусская под ней
      o2 = o2 || {};
      text(x, y, ru, size, { bold: o2.bold !== false, italic: o2.italic, anchor: o2.anchor });
      text(x, y + size + 1.5, by, size - 0.5, { fill: GRAY, italic: o2.italic, anchor: o2.anchor });
    }
    function cell(x, y, w, h, ch, size) {
      rect(x, y, w, h, 0.9, "#fff", 2.5);
      if (ch !== undefined && ch !== "") text(x + w / 2, y + h / 2 + (size || 17) * 0.35, ch, size || 17, { bold: true, anchor: "middle" });
    }
    function cellRow(x0, y, n, pitch, w, h, str) {
      for (var i = 0; i < n; i++) cell(x0 + pitch * i, y, w, h, str ? str.charAt(i) : "");
    }
    function mark(cx, cy) { rect(cx - 8.2, cy - 8.2, 16.4, 16.4, 1.6, "#fff"); }
    function corner(x, y) { add('<rect x="' + x + '" y="' + y + '" width="24" height="24" fill="#000"/>'); }
    function vtext(x, y, s, size, o2) { text(x, y, s, size, Object.assign({ rot: -90, anchor: "middle" }, o2 || {})); }

    var blocks = na > 30 ? 2 : 1;
    var yCancel = 774 - (blocks === 1 ? 185.5 : 0);
    var yLine = yCancel + 69;
    var rows = Math.ceil(nb / 2);
    var bTop0 = yLine + 21;
    var lastTop = rows ? bTop0 + 42 * (rows - 1) : yLine - 6;
    var yFrame = lastTop + 143;
    var H = Math.ceil(yFrame + 99);

    // ------------------------------------------------------------ шапка
    corner(37, 22); corner(884, 22);
    rect(4, 59, 99, 31, 1.2);
    text(160, 68, "БЛАНК ОТВЕТОВ", 32, { bold: true, len: 365 });
    text(160, 96, "БЛАНК АДКАЗАЎ", 25, { bold: true, fill: GRAY, len: 358 });
    text(539, 80, "№", 34, { bold: true });
    rect(594, 41, 155, 44, 1.6);
    // кириллица и цифры
    text(36, 113, "Кириллица", 12, { bold: true });
    text(36, 127, "Кірыліца", 11, { fill: GRAY, italic: true });
    for (var k = 0; k < CYR.length; k++) cell(104 + 17.55 * k, 103, 14, 17, CYR[k], 12.5);
    text(748, 117, "Цифры", 14, { bold: true });
    text(748, 134, "Лічбы", 12.5, { fill: GRAY, italic: true });
    for (k = 0; k < 5; k++) { cell(807 + 17.5 * k, 103, 14, 17, String(k + 1), 12.5); cell(807 + 17.5 * k, 122, 14, 17, String((k + 6) % 10), 12.5); }
    text(283, 134, "Образец метки", 14, { bold: true });
    rect(428, 122, 16, 16, 1.4, "#fff");
    line(430, 124, 442, 136, 1.3); line(442, 124, 430, 136, 1.3);
    text(452, 134, "Узор меткі", 13, { fill: GRAY, italic: true });

    // ------------------------------------------------------------ область регистрации
    line(2, 147, W - 2, 147, 1.6);
    function regBox(x0, x1, ru, by, cellsX, str, wLabelSize) {
      rect(x0, 150, x1 - x0, 57, 1);
      text(x0 + 12, 162, ru, wLabelSize || 12, { bold: true });
      text(x0 + 12, 203, by, (wLabelSize || 12) - 0.5, { fill: GRAY, italic: true });
      cellsX.forEach(function (cx, i) { cell(cx, 167, 21, 26, str ? str.charAt(i) : ""); });
    }
    regBox(31, 226, "Код пункта тестирования", "Код пункта тэсціравання", [67, 93, 120, 146], "");
    regBox(248, 358, "Корпус", "Корпус", [265, 292, 318], "");
    regBox(381, 532, "Номер аудитории", "Нумар аўдыторыі", [408, 434, 461, 487], "");
    regBox(559, 658, "Код предмета", "Код прадмета", [586, 612], String(o.subject_num || ""));
    regBox(680, 889, "Краткое название предмета", "Скарочаная назва прадмета", [752, 778, 805], "", 11.5);
    text(395, 223, "Сведения об участнике тестирования", 14, { bold: true, anchor: "end" });
    text(399, 223, "/ Звесткі аб удзельніку тэсціравання", 14, { fill: GRAY, italic: true });
    bi(44, 243, "Фамилия", "Прозвішча", 13, { italic: true });
    bi(44, 278, "Имя", "Імя", 13, { italic: true });
    bi(44, 313, "Отчество", "Імя па бацьку", 13, { italic: true });
    [232, 267, 302].forEach(function (y) { cellRow(134, y, 22, 26.33, 21, 26, ""); });
    // номер варианта (рамка справа)
    rect(755, 219, 118, 87, 1);
    text(814, 231, "Номер варианта теста", 9.5, { anchor: "middle" });
    rect(767, 235, 97, 55, 1.8);
    if (o.variant_no) text(815.5, 273, String(o.variant_no), 34, { bold: true, anchor: "middle" });
    text(814, 301, "Нумар варыянту тэсту", 9.5, { anchor: "middle", fill: GRAY });
    // документ
    text(97, 362, "Документ", 14, { bold: true, italic: true });
    text(97, 376, "Дакумент", 12.5, { fill: GRAY, italic: true });
    text(188, 360, "Серия", 12, { bold: true });
    text(188, 373, "Серыя", 11.5, { fill: GRAY, italic: true });
    cellRow(232, 351, 8, 24.35, 20, 24, "");
    text(455, 360, "Номер", 12, { bold: true });
    text(455, 373, "Нумар", 11.5, { fill: GRAY, italic: true });
    cellRow(499, 351, 13, 24.4, 20, 24, "");
    corner(38, 333); corner(868, 333);
    line(2, 395, W - 2, 395, 1.6);

    // ------------------------------------------------------------ часть А
    function blockA(first, count, y0) {
      for (var i = 0; i < count; i++) {
        var cx = 76 + 27.14 * i;
        text(cx, y0 + 3, "A" + (first + i), 9.5, { anchor: "middle" });
        for (var r = 0; r < 5; r++) mark(cx, y0 + 25 + 31.2 * r);
      }
      for (var q = 0; q < 5; q++) {
        var cy = y0 + 25 + 31.2 * q;
        text(53, cy + 5, String(q + 1), 14, { bold: true, anchor: "middle" });
        text(893, cy + 5, String(q + 1), 14, { bold: true, anchor: "middle" });
        line(44, cy + 13, 62, cy + 13, 2.8); line(884, cy + 13, 902, cy + 13, 2.8);
      }
    }
    if (na) {
      blockA(1, Math.min(na, 30), 413);
      if (na > 30) blockA(31, na - 30, 598.5);
    }
    // ------------------------------------------------------------ отмена ошибочных меток
    var yc = yCancel;
    text(34, yc + 12, "Отмена", 11, { bold: true });
    text(34, yc + 25, "ошибочных меток", 11, { bold: true });
    text(34, yc + 52, "Адмена", 10.5, { fill: GRAY });
    text(34, yc + 64, "памылковых метак", 10.5, { fill: GRAY });
    [256, 381, 507, 635, 763].forEach(function (x) { line(x, yc, x, yc + 64, 1.2); });
    for (var g = 0; g < 6; g++) {
      var x0 = 155 + 126.2 * g;
      text(x0 - 18, yc + 40, "A", 15, { bold: true });
      cell(x0, yc + 22, 22, 26, ""); cell(x0 + 24.5, yc + 22, 22, 26, ""); cell(x0 + 66, yc + 22, 22, 26, "");
      line(x0 + 50, yc + 37, x0 + 61, yc + 37, 2.6);
      text(x0 + 24, yc + 12, "№ вопроса", 9.5, { anchor: "middle" });
      text(x0 + 77, yc + 12, "№ метки", 9.5, { anchor: "middle" });
      text(x0 + 24, yc + 60, "№ пытання", 9, { anchor: "middle", fill: GRAY });
      text(x0 + 77, yc + 60, "№ меткі", 9, { anchor: "middle", fill: GRAY });
    }
    line(52, yLine, 877, yLine, 3);

    // ------------------------------------------------------------ часть В
    for (var i = 0; i < rows; i++) {
      var top = bTop0 + 42 * i;
      text(37, top + 18, "B" + (i + 1), 13, { bold: true });
      line(38, top + 36, 53, top + 36, 2.6);
      cellRow(66, top, 15, 26.35, 22, 26, "");
      if (rows + i + 1 <= nb) {
        text(474, top + 18, "B" + (rows + i + 1), 13, { bold: true });
        line(475, top + 36, 490, top + 36, 2.6);
        cellRow(509, top, 15, 26.35, 22, 26, "");
      }
    }
    // замена ошибочных ответов части В
    var yr = lastTop + 48;
    text(121, yr, "Замена ошибочных ответов части В", 11.5, { bold: true });
    text(121 + 224, yr, "/ Замена памылковых адказаў часткі В", 11.5, { fill: GRAY, italic: true });
    [1138 - 1074, 1173 - 1074].forEach(function (d) {
      var ty = lastTop + d;
      text(53, ty + 20, "B", 17, { bold: true });
      cell(83, ty, 22, 26, ""); cell(109, ty, 22, 26, "");
      line(143, ty + 14, 160, ty + 14, 2.8);
      cellRow(171, ty, 15, 26.35, 22, 26, "");
    });
    line(52, lastTop + 107, 70, lastTop + 107, 2.8);
    rect(595, lastTop + 52, 245, 53, 1.6);
    corner(868, lastTop + 80);
    line(2, yFrame, W - 2, yFrame, 1.6);

    // ------------------------------------------------------------ дата и подпись
    var yd = yFrame;
    text(85, yd + 20, "Дата тестирования", 12, { bold: true });
    text(207, yd + 20, "/ Дата тэсціравання", 12, { fill: GRAY, italic: true });
    text(124, yd + 34, "День", 10.5, { anchor: "middle", bold: true });
    text(190, yd + 34, "Месяц", 10.5, { anchor: "middle", bold: true });
    text(256, yd + 34, "Год", 10.5, { anchor: "middle", bold: true });
    [100, 166, 231].forEach(function (x) { cell(x, yd + 43, 22, 26, ""); cell(x + 26, yd + 43, 22, 26, ""); });
    text(156, yd + 66, ".", 22, { bold: true, anchor: "middle" });
    text(221, yd + 66, ".", 22, { bold: true, anchor: "middle" });
    text(124, yd + 87, "Дзень", 10, { anchor: "middle", fill: GRAY });
    text(190, yd + 87, "Месяц", 10, { anchor: "middle", fill: GRAY });
    text(256, yd + 87, "Год", 10, { anchor: "middle", fill: GRAY });
    corner(39, yd + 38); corner(316, yd + 38);
    rect(353, yd + 16, 247, 62, 0.8);
    var leg = ["Совпадение номеров вариантов теста в задании", "и бланке ответов подтверждаю / Супадзенне нумароў",
      "варыянтаў тэсту ў заданні і бланку адказаў пацвярджаю."];
    leg.forEach(function (s, j) { text(476.5, yd + 28 + j * 10.5, s, 8.6, { anchor: "middle" }); });
    text(476.5, yd + 66, "Подпись тестируемого строго внутри окошка /", 9, { anchor: "middle" });
    text(476.5, yd + 76, "Подпіс тэсціруемага строга ўнутры акенца.", 9, { anchor: "middle", fill: GRAY });
    rect(624, yd + 21, 155, 54, 1.6);
    text(834, yd + 17, "Номер варианта теста", 9.5, { anchor: "middle" });
    rect(786, yd + 23, 97, 54, 1.8);
    if (o.variant_no) text(834.5, yd + 62, String(o.variant_no), 32, { bold: true, anchor: "middle" });
    text(834, yd + 90, "Нумар варыянту тэсту", 9, { anchor: "middle", fill: GRAY });
    line(97, yd + 96, 913, yd + 96, 3);

    // ------------------------------------------------------------ рамка и боковые подписи
    line(21, 147, 21, yFrame, 1.4); line(904, 147, 904, yFrame, 1.4);
    vtext(11, 271, "Область регистрации", 15, { bold: true });
    vtext(915, 271, "Вобласць рэгістрацыі", 14, { fill: GRAY, rot: 90 });
    var midA = (395 + yCancel) / 2 + 8;
    vtext(11, midA, "Часть А", 20, { bold: true });
    vtext(915, midA, "Частка А", 18, { fill: GRAY, rot: 90 });
    vtext(11, yCancel + 36, "Область ответов", 14, { bold: true });
    vtext(915, yCancel + 36, "Вобласць адказаў", 13, { fill: GRAY, rot: 90 });
    if (rows) {
      var midB = (bTop0 + lastTop + 26) / 2;
      vtext(11, midB, "Часть В", 20, { bold: true });
      vtext(915, midB, "Частка В", 18, { fill: GRAY, rot: 90 });
    }
    add('<rect x="1" y="1" width="' + (W - 2) + '" height="' + (H - 2) + '" fill="none" stroke="#000" stroke-width="0.6"/>');

    return '<svg class="xsheet" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + W + " " + H + '" font-family="' + FONT + '" ' +
      'preserveAspectRatio="xMidYMin meet">' + out.join("") + "</svg>";
  }

  var PRINT_CSS = "@page{size:A4 portrait;margin:6mm}" +
    "@media print{html,body{background:#fff!important}}" +
    ".xs{page-break-after:always;margin:0;padding:0;background:#fff}.xs:last-child{page-break-after:auto}" +
    ".xs svg{display:block;margin:0 auto;width:198mm;height:auto;max-height:285mm;background:#fff}" +
    ".xs .fio{font:13px Arial,sans-serif;margin:0 0 4px 4px}";

  /* страница бланка: svg + необязательная строка с фамилией учащегося над бланком (вне зоны сканирования) */
  function page(o) { return "<div class='xs'>" + svg(o) + "</div>"; }

  window.ExamSheet = { svg: svg, page: page, PRINT_CSS: PRINT_CSS, W: W };
})();
