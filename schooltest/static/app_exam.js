/* SchoolTest — подготовка к ЦЭ/ЦТ (1.7.2): варианты с ключами, проведение по коду, ввод с бумажных бланков, разбор */
"use strict";
(function () {
  var h = ST.h, t = ST.t, api = ST.api;
  var KINDS = [["free", t("Слово или число (0 или 2)")], ["match", t("Соответствие, например А3Б1В2")], ["set", t("Цифры, порядок не важен")]];
  var SHOW = [["score", t("Баллы")], ["full", t("Баллы и разбор с верными ответами")], ["none", t("Не показывать")]];

  function pad(n) { return n < 10 ? "0" + n : String(n); }

  /* ---------------- список вариантов ---------------- */
  A.route("exam", function (box) {
    A.head(box, t("Подготовка к ЦЭ / ЦТ"),
      t("Ключи ответов, онлайн-бланк для учащихся, ввод ответов с бумажных бланков и автоматический подсчёт баллов."),
      [h("button", { class: "pri", onclick: newVariant }, "＋ " + t("Создать вариант"))]);
    var list = h("div");
    box.appendChild(list);
    return api("GET", "/api/exam/variants").then(function (r) {
      if (!r.items.length) {
        list.appendChild(h("div", { class: "card empty" }, t("Вариантов пока нет. Создайте вариант, введите ключи ответов и проведите работу по коду или по бумажным бланкам.")));
        return;
      }
      var grid = h("div", { class: "tlist" });
      r.items.forEach(function (v) {
        grid.appendChild(h("div", { class: "tcard", onclick: function () { A.go("#/examvar/" + v.id); } },
          h("h3", null, v.title), h("div", { class: "meta" }, v.subject + (v.variant_no ? " · " + t("вариант") + " " + v.variant_no : "") +
            " · A" + v.a_count + " B" + v.b_count), h("div", { class: "meta" }, ST.tf("Введено ключей: {0}", v.keyed) + " · " + ST.tf("Проведений: {0}", v.runs)),
          h("div", { class: "acts" }, h("button", { class: "sm", onclick: function (e) { e.stopPropagation(); A.go("#/examvar/" + v.id); } }, t("Открыть")))));
      });
      list.appendChild(grid);
    });
  });

  function newVariant() {
    api("GET", "/api/exam/templates").then(function (r) {
      var subj = A.select(r.subjects.map(function (s) { return [s.code, s.num + " · " + s.name + " (A" + s.a + ", B" + s.b + ", " + s.max + " " + t("б.") + ")"]; }), "РУС");
      var no = h("input", { type: "text", maxlength: 10, style: { width: "100%" } });
      var title = h("input", { type: "text", style: { width: "100%" }, placeholder: t("Например: Физика, демонстрационный вариант") });
      ST.modal(t("Новый вариант"), h("div", { class: "form" }, A.field(t("Предмет"), subj, "wide"), A.field(t("Номер варианта"), no),
        A.field(t("Название (необязательно)"), title, "wide"),
        h("div", { class: "muted small" }, t("Число заданий и баллы подставятся по схеме РИКЗ для выбранного предмета; их можно изменить."))),
        [{ text: t("Отмена"), value: null }, { text: t("Создать"), value: 1, cls: "pri" }]).then(function (v) {
        if (!v) return;
        var name = r.subjects.filter(function (s) { return s.code === subj.value; })[0].name;
        api("POST", "/api/exam/variants", { subject: subj.value, variant_no: no.value.trim(),
          title: title.value.trim() || (name + (no.value.trim() ? ", " + t("вариант") + " " + no.value.trim() : "")) })
          .then(function (x) { A.go("#/examvar/" + x.id); }).catch(A.err);
      });
    }).catch(A.err);
  }

  /* ---------------- редактор варианта ---------------- */
  function parseKeys(text, kind) {
    return String(text || "").split("\n").map(function (l) { return l.trim(); }).filter(Boolean).map(function (l) {
      return l.replace(kind === "a" ? /^[AaАа]\s*\d+\s*[:.)\-–]\s*/ : /^[BbВв]\s*\d+\s*[:.)\-–]\s*/, "");
    });
  }

  A.route("examvar", function (box, args) {
    var id = +args[0];
    return Promise.all([api("GET", "/api/exam/variants/" + id), api("GET", "/api/exam/templates")]).then(function (res) {
      var v = res[0], tpl = res[1].subjects, spec = v.spec;
      var title = h("input", { type: "text", value: v.title, style: { width: "100%" } });
      var no = h("input", { type: "text", value: v.variant_no, maxlength: 10, style: { width: "100%" } });
      var subj = A.select(tpl.map(function (s) { return [s.code, s.num + " · " + s.name]; }), v.subject);
      var conv = h("textarea", { rows: 6, style: { width: "100%" }, placeholder: "0=0\n1=3\n2=6\n…" }, v.conv_text || "");

      A.head(box, v.title, t("Вариант ЦЭ/ЦТ"), [
        h("button", { onclick: function () { printBlank(v, null); } }, t("Печать чистого бланка")),
        h("button", { class: "pri", onclick: function () { save().then(function () { startRun(v); }); } }, t("Провести"))]);

      box.appendChild(h("div", { class: "card" }, h("div", { class: "form" }, A.field(t("Название"), title, "wide"),
        A.field(t("Предмет"), subj), A.field(t("Номер варианта"), no))));

      /* часть А */
      var aBox = h("div", { class: "card" });
      box.appendChild(aBox);
      function drawA() {
        aBox.innerHTML = "";
        aBox.appendChild(h("h2", { style: { marginTop: 0 } }, t("Ключи части А")));
        aBox.appendChild(h("p", { class: "muted small" }, t("Отметьте верные варианты. Если верных ответов несколько, выберите схему оценивания: 0 или 1 балл, либо 0, 1 или 2 балла (одна ошибка — на балл меньше).")));
        spec.a.forEach(function (it, i) {
          var keys = h("div", { class: "xk-keys" });
          [1, 2, 3, 4, 5].forEach(function (k) {
            var b = h("button", { type: "button", class: it.key.indexOf(k) >= 0 ? "on" : null, "aria-pressed": it.key.indexOf(k) >= 0 ? "true" : "false",
              onclick: function () {
                var p = it.key.indexOf(k);
                if (p >= 0) it.key.splice(p, 1); else { it.key.push(k); it.key.sort(); }
                drawA();
              } }, String(k));
            keys.appendChild(b);
          });
          var pts = A.select([[1, "1 " + t("балл")], [2, "2 " + t("балла")]], it.pts, function (x) { it.pts = +x; });
          var mode = it.key.length >= 2 ? A.select([["01", t("0 или 1")], ["012", t("0, 1 или 2")]], it.mode, function (x) { it.mode = x; }) : h("span", { class: "muted small" }, "");
          aBox.appendChild(h("div", { class: "xk-row" }, h("b", null, "A" + (i + 1)), keys, pts, mode));
        });
      }
      drawA();

      /* часть В */
      var bBox = h("div", { class: "card" });
      box.appendChild(bBox);
      function drawB() {
        bBox.innerHTML = "";
        bBox.appendChild(h("h2", { style: { marginTop: 0 } }, t("Ключи части В")));
        bBox.appendChild(h("p", { class: "muted small" }, t("Допустимые варианты записи ответа разделяйте косой чертой: трёхсот/трехсот. Пробелы и регистр при проверке не учитываются.")));
        spec.b.forEach(function (it, i) {
          var key = h("input", { type: "text", value: it.key, maxlength: 80, style: { width: "100%" }, "aria-label": "B" + (i + 1),
            oninput: function (e) { it.key = e.target.value; } });
          var kind = A.select(KINDS, it.kind, function (x) { it.kind = x; drawB(); });
          var pts = A.select([[1, "1"], [2, "2"], [3, "3"], [4, "4"]], it.pts, function (x) { it.pts = +x; });
          var part = it.kind === "free" ? h("span") : A.check(t("0, 1 или 2 балла"), it.partial, function (c) { it.partial = c; });
          bBox.appendChild(h("div", { class: "xk-row", style: { gridTemplateColumns: "44px minmax(120px,1fr) minmax(150px,220px) 56px auto" } },
            h("b", null, "B" + (i + 1)), key, kind, pts, part));
        });
      }
      drawB();

      box.appendChild(h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Перевод в тестовый балл (необязательно)")),
        h("p", { class: "muted small" }, t("По одной паре в строке: первичный балл = тестовый балл (по действующей таблице соответствия). Если оставить пустым, будет показан только первичный балл.")),
        conv));

      function save() {
        return api("PUT", "/api/exam/variants/" + v.id, { title: title.value, subject: subj.value, variant_no: no.value, spec: spec, conv_text: conv.value })
          .then(function () { v.title = title.value; v.subject = subj.value; v.variant_no = no.value; ST.toast(t("Сохранено")); }).catch(A.err);
      }
      function bulk() {
        var ta = h("textarea", { rows: 8, style: { width: "100%" }, placeholder: "1, 2, 4\n3\n2, 5" });
        var tb = h("textarea", { rows: 8, style: { width: "100%" }, placeholder: "12,5\nА3Б1В2\n2, 5" });
        ST.modal(t("Вставить ключи списком"), h("div", { class: "form" },
          A.field(t("Часть А: по одной строке на задание, номера верных ответов"), ta, "wide"),
          A.field(t("Часть В: по одной строке на задание"), tb, "wide")),
          [{ text: t("Отмена"), value: null }, { text: t("Применить"), value: 1, cls: "pri" }], true).then(function (ok) {
          if (!ok) return;
          parseKeys(ta.value, "a").forEach(function (line, i) {
            if (!spec.a[i]) return;
            var ks = (line.match(/[1-5]/g) || []).map(Number).filter(function (x, p, arr) { return arr.indexOf(x) === p; }).sort();
            spec.a[i].key = ks;
            if (ks.length >= 2 && spec.a[i].pts === 2) spec.a[i].mode = "012";
          });
          parseKeys(tb.value, "b").forEach(function (line, i) {
            if (!spec.b[i]) return;
            spec.b[i].key = line;
            if (/^[А-ДA-D]\d([А-ДA-D]\d)+$/i.test(line.replace(/\s/g, ""))) { spec.b[i].kind = "match"; }
          });
          drawA(); drawB();
        });
      }
      box.appendChild(h("div", { class: "card" }, h("div", { class: "acts" },
        h("button", { class: "pri", onclick: save }, t("Сохранить")), h("button", { onclick: bulk }, t("Вставить ключи списком")),
        h("button", { onclick: function () {
          ST.confirm(t("Удалить вариант?"), v.title, t("Удалить"), true).then(function (ok) {
            if (ok) api("DELETE", "/api/exam/variants/" + v.id).then(function () { A.go("#/exam"); }).catch(A.err);
          });
        } }, t("Удалить вариант")))));

      var rbox = h("div", { class: "card" });
      box.appendChild(rbox);
      api("GET", "/api/exam/variants/" + v.id + "/runs").then(function (r) {
        rbox.appendChild(h("h2", { style: { marginTop: 0 } }, t("Проведения")));
        if (!r.items.length) { rbox.appendChild(h("div", { class: "muted" }, t("Пока не проводилось."))); return; }
        rbox.appendChild(A.table([t("Дата"), t("Код"), t("Класс"), t("Результатов"), t("Статус"), ""], r.items.map(function (run) {
          var d = new Date(run.created_at * 1000);
          return [pad(d.getDate()) + "." + pad(d.getMonth() + 1) + "." + d.getFullYear(), run.code, run.class_name || "—", String(run.results),
            run.status === "open" ? t("Открыто") : t("Закрыто"), h("button", { class: "sm", onclick: function () { A.go("#/examrun/" + run.id); } }, t("Результаты"))];
        })));
      });
    });
  });

  function startRun(v) {
    api("GET", A.yearQ("/api/classes")).then(function (classes) {
      var cls = A.select([["", "— " + t("без списка класса (имя вводит ученик)") + " —"]].concat(classes.map(function (c) { return [c.id, c.name]; })), "");
      var show = A.select(SHOW, "score");
      ST.modal(t("Провести работу"), h("div", { class: "form" }, A.field(t("Класс"), cls, "wide"), A.field(t("Что видит ученик после отправки"), show, "wide"),
        h("div", { class: "muted small" }, t("Ответы с бумажных бланков можно вводить на странице результатов в любой момент."))),
        [{ text: t("Отмена"), value: null }, { text: t("Начать"), value: 1, cls: "pri" }]).then(function (ok) {
        if (!ok) return;
        api("POST", "/api/exam/variants/" + v.id + "/runs", { class_id: cls.value ? +cls.value : null, show: show.value })
          .then(function (r) { A.go("#/examrun/" + r.id); }).catch(A.err);
      });
    }).catch(A.err);
  }

  function printBlank(v, students) {
    api("GET", "/api/exam/templates").then(function (r) {
      var s = r.subjects.filter(function (x) { return x.code === v.subject; })[0] || {};
      var base = { na: v.a_count, nb: v.b_count, subject_num: s.num, subject_name: s.name, variant_no: v.variant_no };
      var list = students && students.length ? students : [{ name: "" }];
      A.printHtml(v.title, list.map(function (st) { return ExamBlank.printHtml(Object.assign({}, base, { fio: st.name })); }).join(""), ExamBlank.PRINT_CSS);
    });
  }

  /* ---------------- результаты проведения ---------------- */
  A.route("examrun", function (box, args) {
    var rid = +args[0];
    var timer = null;
    A.onLeave(function () { clearInterval(timer); });
    var entry = null;                       // состояние формы ввода с бланка
    return api("GET", "/api/exam_runs/" + rid).then(function (R) {
      var top = h("div"), body = h("div");
      A.head(box, R.title, (R.subject || "") + (R.variant_no ? " · " + t("вариант") + " " + R.variant_no : "") + (R.class_name ? " · " + R.class_name : ""), [
        h("button", { onclick: function () { A.go("#/examvar/" + R.variant_id); } }, "← " + t("К варианту")),
        h("button", { onclick: function () { printBlank({ title: R.title, subject: R.subject, variant_no: R.variant_no, a_count: R.a_count, b_count: R.b_count }, R.students); }, disabled: R.students.length ? null : "disabled" }, t("Печать бланков класса")),
        h("a", { class: "btn", href: "/api/exam_runs/" + R.id + "/xlsx", download: "" }, "Excel"),
        R.status === "open" ? h("button", { onclick: function () {
          ST.confirm(t("Закрыть приём ответов?"), t("Учащиеся больше не смогут отправлять бланки по коду."), t("Закрыть")).then(function (ok) {
            if (ok) api("POST", "/api/exam_runs/" + R.id + "/close").then(A.render).catch(A.err);
          });
        } }, t("Закрыть приём")) : null]);
      box.appendChild(top);
      box.appendChild(body);

      function draw(R) {
        top.innerHTML = "";
        top.appendChild(h("div", { class: "card", style: { display: "flex", gap: "24px", alignItems: "center", flexWrap: "wrap" } },
          h("div", null, h("div", { class: "muted small" }, t("Код для учащихся")), h("div", { class: "code-big" }, R.status === "open" ? R.code : "—")),
          h("div", null, h("div", { class: "muted small" }, t("Статус")), h("b", null, R.status === "open" ? t("Приём открыт") : t("Закрыто"))),
          h("div", null, h("div", { class: "muted small" }, t("Сдано")), h("b", null, String(R.results.length) + (R.students.length ? " / " + R.students.length : "")))));
        body.innerHTML = "";
        body.appendChild(resultsCard(R));
        body.appendChild(entryCard(R));
        body.appendChild(analysisCard(R));
      }

      function viewResult(x) {
        var d = x.detail;
        ST.modal(x.name, h("div", null, h("div", { class: "xr-score" }, d.primary + " / " + d.max),
          h("div", { class: "muted" }, t("часть А") + ": " + d.a + " · " + t("часть В") + ": " + d.b + (d.test !== null && d.test !== undefined ? " · " + t("тестовый балл") + ": " + d.test : "")),
          h("div", { class: "xr-items" }, d.items.filter(function (i) { return i.keyed; }).map(function (i) {
            var cls = i.pts === i.max ? "ok" : (i.pts > 0 ? "half" : "bad");
            var g = Array.isArray(i.given) ? i.given.join(", ") : i.given, k = Array.isArray(i.key) ? i.key.join(", ") : i.key;
            return h("div", { class: "xr-it " + cls }, h("b", null, i.t + ": " + i.pts + "/" + i.max), h("div", null, g || "—"),
              i.pts === i.max ? null : h("div", { class: "muted" }, "✓ " + k));
          }))), [{ text: t("Закрыть"), value: null }], true);
      }

      function resultsCard(R) {
        var c = h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Результаты")));
        if (!R.results.length) { c.appendChild(h("div", { class: "muted" }, t("Пока нет ни одного бланка."))); return c; }
        c.appendChild(A.table([t("Учащийся"), t("Ввод"), "A", "B", t("Первичный"), t("Тестовый"), ""], R.results.map(function (x) {
          return [x.name, x.source === "paper" ? t("бланк") : t("онлайн"), String(x.a), String(x.b), x.primary + " / " + x.max,
            x.test === null || x.test === undefined ? "—" : String(x.test), h("div", { class: "acts" },
              h("button", { class: "sm", onclick: function () { viewResult(x); } }, t("Разбор")),
              h("button", { class: "sm", onclick: function () {
                entry = { sid: x.student_id, name: x.name, blank: x.blank }; draw(R);
                window.scrollTo(0, document.body.scrollHeight);
              } }, t("Исправить")),
              h("button", { class: "sm", onclick: function () {
                ST.confirm(t("Удалить результат?"), x.name, t("Удалить"), true).then(function (ok) {
                  if (ok) api("DELETE", "/api/exam_results/" + x.id).then(reload).catch(A.err);
                });
              } }, t("Удалить")))];
        })));
        return c;
      }

      function entryCard(R) {
        var c = h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Ввод с бумажного бланка")));
        c.appendChild(h("p", { class: "muted small" }, t("Выберите учащегося и перенесите отметки с его бланка. Повторный ввод заменяет прежний результат.")));
        var who = null, nameInp = null;
        if (R.students.length) {
          who = A.select([["", "— " + t("выберите") + " —"]].concat(R.students.map(function (s) { return [s.id, (s.done ? "✓ " : "") + s.name]; })), entry && entry.sid ? entry.sid : "");
        } else {
          nameInp = h("input", { type: "text", placeholder: t("Фамилия Имя"), value: entry ? entry.name : "" });
        }
        var blank = ExamBlank.build({ na: R.a_count, nb: R.b_count, value: entry ? entry.blank : null });
        var msg = h("span", { class: "muted" });
        function nextUndone(cur) {
          var rest = R.students.filter(function (s) { return !s.done && String(s.id) !== String(cur); });
          return rest.length ? rest[0].id : "";
        }
        var save = h("button", { class: "pri", onclick: function () {
          var data = { blank: blank.get() };
          if (who) { if (!who.value) { ST.toast(t("Выберите учащегося"), true); return; } data.student_id = +who.value; }
          else { if (!nameInp.value.trim()) { ST.toast(t("Введите имя"), true); return; } data.name = nameInp.value.trim(); }
          api("PUT", "/api/exam_runs/" + R.id + "/paper", data).then(function (r) {
            ST.toast(r.primary + " / " + r.max + (r.test !== null && r.test !== undefined ? " · " + r.test : ""));
            var nxt = who ? nextUndone(who.value) : "";
            entry = who && nxt ? { sid: nxt, name: "", blank: null } : null;
            reload();
          }).catch(A.err);
        } }, t("Сохранить результат"));
        c.appendChild(h("div", { class: "form" }, who ? A.field(t("Учащийся"), who, "wide") : A.field(t("Имя"), nameInp, "wide")));
        c.appendChild(blank.el);
        c.appendChild(h("div", { class: "xb-bar" }, save, h("button", { onclick: function () { entry = null; draw(R); } }, t("Очистить")), msg));
        return c;
      }

      function analysisCard(R) {
        var an = R.analysis, c = h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Разбор")));
        if (!an.n) { c.appendChild(h("div", { class: "muted" }, t("Появится после первых результатов."))); return c; }
        c.appendChild(h("div", { class: "meta" }, [ST.tf("Работ: {0}", an.n), t("средний первичный") + ": " + an.avg, t("мин.") + ": " + an.min, t("макс.") + ": " + an.max]
          .concat(an.avg_test !== null ? [t("средний тестовый") + ": " + an.avg_test] : []).join(" · ")));
        var mx = Math.max.apply(null, an.dist.map(function (d) { return d.n; }));
        c.appendChild(h("div", { class: "bar-hist", title: t("Распределение первичных баллов") }, an.dist.map(function (d) {
          return h("div", { style: { height: Math.max(6, d.n * 100 / mx) + "%" }, title: d.primary + ": " + d.n }, h("span", null, String(d.primary)));
        })));
        c.appendChild(h("h3", null, t("Самые трудные задания")));
        c.appendChild(h("div", null, an.hardest.map(function (i) { return h("span", { class: "pill", style: { marginRight: "6px" } }, i.t + " — " + i.pct + "%"); })));
        c.appendChild(h("h3", null, t("Верно выполнили, % учащихся")));
        c.appendChild(h("div", { class: "xr-items" }, an.items.map(function (i) {
          return h("div", { class: "xr-it " + (i.pct >= 70 ? "ok" : (i.pct >= 40 ? "half" : "bad")) }, h("b", null, i.t), " — " + i.pct + "%");
        })));
        return c;
      }

      function reload() {
        return api("GET", "/api/exam_runs/" + rid).then(function (r) { R = r; draw(R); });
      }
      draw(R);
      timer = setInterval(function () { if (!document.hidden && R.status === "open" && !entry) reload().catch(function () {}); }, 6000);
    });
  });
})();
