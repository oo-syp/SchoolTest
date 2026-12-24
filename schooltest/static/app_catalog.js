/* SchoolTest 2.0: каталог тестов СЮП — поиск, добавление к своим тестам, «Поделиться в каталоге». */
"use strict";
(function () {
  var h = ST.h, t = ST.t, api = ST.api;

  A.route("catalog", function (box, args, q) {
    A.head(box, t("Каталог тестов"), t("Готовые тесты учителей, проверенные модераторами ОО «Союз юных педагогов»"),
      [h("a", { class: "btn", href: "#/tests" }, "← " + t("Тесты"))]);
    var qs = h("input", { type: "search", placeholder: t("Название, тема, автор"), style: { minWidth: "260px" }, value: (q && q.q) || "" });
    var subj = h("input", { placeholder: t("Предмет"), list: "cat-subj", style: { width: "180px" } });
    var dl = h("datalist", { id: "cat-subj" }, ((A.me && A.me.refs && A.me.refs.subjects) || []).map(function (s) { return h("option", { value: s }); }));
    var grade = h("input", { type: "number", min: 1, max: 11, placeholder: t("Класс"), style: { width: "90px" } });
    var off = h("input", { type: "checkbox" });
    var list = h("div");
    box.appendChild(h("div", { class: "bar" }, qs, subj, dl, grade, h("label", { class: "chk" }, off, " " + t("Только официальные СЮП")),
      h("button", { class: "pri", onclick: load }, t("Найти"))));
    box.appendChild(list);
    qs.addEventListener("keydown", function (e) { if (e.key === "Enter") load(); });
    function load() {
      list.innerHTML = "";
      list.appendChild(h("div", { class: "muted" }, t("Загрузка…")));
      var p = [];
      if (qs.value.trim()) p.push("q=" + encodeURIComponent(qs.value.trim()));
      if (subj.value.trim()) p.push("subject=" + encodeURIComponent(subj.value.trim()));
      if (grade.value) p.push("grade=" + (+grade.value));
      if (off.checked) p.push("official=1");
      api("GET", "/api/catalog/search" + (p.length ? "?" + p.join("&") : "")).then(function (R) {
        list.innerHTML = "";
        if (!R.tests.length) { list.appendChild(h("div", { class: "empty" }, t("Ничего не найдено"))); return; }
        R.tests.forEach(function (x) {
          var grades = x.grade_from === x.grade_to ? ST.tf("{0} класс", x.grade_from) : ST.tf("{0}–{1} классы", x.grade_from, x.grade_to);
          list.appendChild(h("div", { class: "card cat-card" },
            h("div", { class: "bar" }, h("b", null, x.title), x.official ? h("span", { class: "pill ok" }, ICO.ico("circle-check", "mr"), t("Официальный тест СЮП")) : null,
              h("div", { class: "sp" }),
              h("button", { class: "pri", onclick: function () { take(x); } }, ICO.ico("download", "mr"), t("Добавить к моим тестам"))),
            h("div", { class: "muted" }, [x.subject, grades, x.level_name, ST.tf("вопросов: {0}", x.questions)].filter(Boolean).join(" · ")),
            x.topic ? h("div", null, t("Тема") + ": " + x.topic) : null,
            x.description ? h("p", { class: "muted small" }, x.description) : null,
            h("div", { class: "muted small" }, t("Автор") + ": " + x.author + (x.school ? ", " + x.school : "") + " · " + A.date(x.published))));
        });
      }).catch(function (e) { list.innerHTML = ""; list.appendChild(A.errorBox(e)); });
    }
    function take(x) {
      api("POST", "/api/catalog/import", { id: x.id }, { timeout: 120000 }).then(function (r) {
        ST.toast(t("Тест добавлен к вашим тестам"));
        if (r.errors && r.errors.length) ST.modal(t("Часть вопросов не загружена"), h("p", { style: { whiteSpace: "pre-wrap" } }, r.errors.join("\n")), [{ text: "OK", value: 1, cls: "pri" }]);
        A.go("#/test/" + r.id);
      }).catch(A.err);
    }
    load();
  });

  // «Поделиться в каталоге»: заявка уходит модераторам, после проверки тест публикуется
  A.shareTest = function (T) {
    api("GET", "/api/catalog/consent").then(function (C) {
      var f = {};
      function inp(k, v, attrs) { f[k] = h("input", Object.assign({ value: v == null ? "" : v }, attrs || {})); return f[k]; }
      var lvl = h("select", null, [h("option", { value: "" }, t("— выберите —"))].concat(Object.keys(C.levels || {}).map(function (k) { return h("option", { value: k }, C.levels[k]); })));
      var desc = h("textarea", { rows: 3, maxlength: 1500 }, T.description || "");
      var pd = h("input", { type: "checkbox" }), cons = h("input", { type: "checkbox" });
      var form = h("div", { class: "form" },
        h("p", { class: "muted" }, t("Тест получат модераторы каталога. После проверки он появится на сайте, ответ придёт на почту.")),
        A.field(t("Название"), inp("title", T.title, { maxlength: 200 })),
        A.field(t("Предмет"), inp("subject", T.subject, { maxlength: 160 })),
        A.field(t("Тема"), inp("topic", "", { maxlength: 200 })),
        h("div", { class: "bar" }, A.field(t("Классы с"), inp("grade_from", T.grade || "", { type: "number", min: 1, max: 11, style: { width: "80px" } })),
          A.field(t("по"), inp("grade_to", T.grade || "", { type: "number", min: 1, max: 11, style: { width: "80px" } })), A.field(t("Сложность"), lvl)),
        A.field(t("Описание"), desc),
        A.field(t("Автор (фамилия, имя, отчество)"), inp("author_name", (A.me && A.me.user && A.me.user.full_name) || "", { maxlength: 160 })),
        A.field(t("Учреждение образования (необязательно)"), inp("author_school", (A.me && A.me.settings && A.me.settings.school_name) || "", { maxlength: 255 })),
        A.field(t("Почта для ответа"), inp("author_email", "", { type: "email", maxlength: 190 })),
        h("details", { class: "card" }, h("summary", null, t("Условия публикации")), h("div", { class: "small", style: { whiteSpace: "pre-wrap" } }, C.text || "")),
        h("label", { class: "chk" }, pd, " " + t("Я подтверждаю, что в тесте нет персональных данных учащихся")),
        h("label", { class: "chk" }, cons, " " + t("Я автор теста (или у меня есть согласие автора) и согласен(-на) с условиями публикации")));
      ST.modal(t("Поделиться в каталоге"), form, [{ text: t("Отмена"), value: null }, { text: t("Отправить"), value: 1, cls: "pri" }]).then(function (v) {
        if (!v) return;
        var d = { consent_version: C.version, pd: pd.checked, consent: cons.checked, level: lvl.value, description: desc.value };
        Object.keys(f).forEach(function (k) { d[k] = f[k].value; });
        api("POST", "/api/tests/" + T.id + "/share", d, { timeout: 120000 }).then(function (r) {
          ST.modal(t("Тест отправлен"), h("p", null, ST.tf("Номер заявки: {0}. Ответ модератора придёт на указанную почту.", r.no || "—")), [{ text: "OK", value: 1, cls: "pri" }]);
        }).catch(A.err);
      });
    }).catch(A.err);
  };
})();
