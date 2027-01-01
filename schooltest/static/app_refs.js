/* SchoolTest 2.0 — справочники: общий справочник, свои пункты учреждения, обновление */
"use strict";
(function () {
  var h = ST.h, t = ST.t, api = ST.api;
  function ico(n) { return window.ICO ? ICO.ico(n, "mr") : ""; }
  function fmt(d) { var p = String(d || "").split("-"); return p.length === 3 ? p[2] + "." + p[1] + "." + p[0] : (d || ""); }
  function row(title, hint, ctl) {
    return h("div", { class: "set-row" }, h("div", { class: "st" }, h("div", { class: "t1" }, title), hint ? h("div", { class: "t2" }, hint) : null), h("div", { class: "sc" }, ctl));
  }

  /* подсказки предметов из справочника для поля ввода */
  A.subjectList = function (inp) {
    var list = (A.me && A.me.refs && A.me.refs.subjects) || [];
    if (!list.length) return inp;
    var id = "dl-subj-" + Math.random().toString(36).slice(2, 8);
    inp.setAttribute("list", id);
    inp.setAttribute("autocomplete", "off");
    var dl = h("datalist", { id: id }, list.map(function (n) { return h("option", { value: n }); }));
    return h("span", { style: { display: "contents" } }, inp, dl);
  };

  function mergeDialog(list) {
    if (!list || !list.length) return Promise.resolve();
    var checks = list.map(function () { return h("input", { type: "checkbox", checked: true, "data-native": "1" }); });
    return ST.modal(t("Объединить совпадающие пункты"), h("div", null,
      h("p", { class: "muted" }, t("В новом выпуске общего справочника есть пункты с теми же названиями, что и ваши свои. При объединении данные переходят на общий пункт, а свой удаляется.")),
      h("table", { class: "trows" }, h("thead", null, h("tr", null, h("th"), h("th", null, t("Список")), h("th", null, t("Свой пункт")), h("th", null, t("Общий пункт")), h("th", null, t("Записей")))),
        h("tbody", null, list.map(function (m, i) {
          return h("tr", null, h("td", null, checks[i]), h("td", null, m.list_title), h("td", null, m.custom_name), h("td", null, m.common_name), h("td", null, String(m.used)));
        })))),
      [{ text: t("Не объединять"), value: null }, { text: t("Объединить отмеченные"), value: 1, cls: "pri" }], true).then(function (v) {
      if (!v) return;
      var p = Promise.resolve();
      list.forEach(function (m, i) {
        if (checks[i].checked) p = p.then(function () { return api("POST", "/api/refs/custom/" + encodeURIComponent(m.custom_code) + "/replace", { target: m.common_code }); });
      });
      return p.then(function () { ST.toast(t("Объединено")); });
    });
  }
  function reloadMe() { return api("GET", "/api/me").then(function (me) { A.me = me; }); }

  A.route("refs", function (box, args, q) {
    if (!A.isAdmin()) return A.go("#/tests");
    A.head(box, t("Справочники"), t("Общий справочник — тот же, что в SchoolGrade. Свои пункты учреждения хранятся в базе программы и не меняются при обновлении."));
    return api("GET", "/api/refs").then(function (st) {
      var key = (q && q.list) || (st.lists[0] && st.lists[0].key);
      var auto = h("input", { type: "checkbox" }); auto.checked = !!st.auto_check;
      auto.addEventListener("change", function () { api("PUT", "/api/refs/settings", { auto_check: auto.checked }).then(function () { ST.toast(t("Сохранено")); }).catch(A.err); });
      var inst = h("input", { type: "checkbox" }); inst.checked = !!st.auto_install;
      inst.addEventListener("change", function () { api("PUT", "/api/refs/settings", { auto_install: inst.checked }).then(function () { ST.toast(t("Сохранено")); }).catch(A.err); });
      var file = h("input", { type: "file", accept: ".json,application/json", style: { display: "none" } });
      file.addEventListener("change", function () {
        var f = file.files[0]; if (!f) return;
        var rd = new FileReader();
        rd.onload = function () {
          var data; try { data = JSON.parse(rd.result); } catch (e) { ST.toast(t("Файл не читается как JSON"), true); return; }
          api("POST", "/api/refs/upload", { data: data }).then(function (r) {
            ST.toast(t("Справочник обновлён до выпуска") + " " + r.version);
            return mergeDialog(r.merge);
          }).then(reloadMe).then(A.render).catch(A.err);
        };
        rd.readAsText(f, "utf-8");
      });
      if (st.notice) box.appendChild(h("div", { class: "upd-banner" }, ico("circle-check"),
        ST.tf("Справочник обновлён автоматически до выпуска {0}.", st.notice.version), " ",
        st.notice.merge ? ST.tf("Свои пункты, совпадающие по названию с общими: {0}. Объединять их или нет — решаете вы.", st.notice.merge) + " " : "",
        st.notice.merge ? h("a", { href: "#", onclick: function (e) { e.preventDefault(); api("GET", "/api/refs/merge").then(function (r) { return mergeDialog(r.merge); }).then(A.render).catch(A.err); } }, t("Показать совпадения")) : null, " ",
        h("a", { href: "#", onclick: function (e) { e.preventDefault(); api("POST", "/api/refs/notice/dismiss", {}).then(reloadMe).then(A.render).catch(A.err); } }, t("Понятно"))));
      var stat = h("div", { class: "set-card" }, h("h3", null, ico("book-bookmark"), t("Общий справочник")),
        row(t("Действующий выпуск"), (st.source === "update" ? t("Обновлён администратором") : t("Поставляется с программой")) + (st.date ? " · " + fmt(st.date) : ""), h("b", null, st.version)),
        row(t("Страна"), t("Изменить: вкладка «Настройки»"), h("span", null, t((st.countries || {})[st.country] || st.country))),
        row(t("Проверять обновления раз в сутки"), st.last_check ? t("Последняя проверка") + ": " + st.last_check + (st.last_error ? " — " + st.last_error : "") : t("Нужен доступ в интернет к github.com"), auto),
        row(t("Устанавливать автоматически"), st.signature_check ? t("Новый выпуск с подписью автора ставится сам, в журнале действий остаётся запись. Выпуск без подписи всегда ждёт вашего решения") : t("В этой сборке нет ключа проверки подписи, поэтому выпуски ждут вашего решения"), inst),
        row(t("Обновить сейчас"), t("Или загрузите файл school_refs.json, скачанный вручную"), h("span", { style: { display: "flex", gap: "6px" } },
          h("button", { onclick: function () {
            api("POST", "/api/refs/check", {}).then(function (r) { ST.toast(r.newer ? t("Найден выпуск") + " " + r.latest : t("Новых выпусков нет")); A.render(); }).catch(A.err);
          } }, ico("arrows-rotate"), t("Проверить")),
          h("button", { onclick: function () { file.click(); } }, ico("upload"), t("Файл")), file)));
      var side;
      if (st.pending) {
        side = h("div", { class: "set-card upd" }, h("h3", null, ico("circle-info"), t("Доступно обновление справочника")),
          row(t("Выпуск") + " " + st.pending.version + (st.pending.date ? " · " + fmt(st.pending.date) : ""), (st.pending.signed ? "" : t("Выпуск не подписан ключом автора или подпись не прошла проверку, поэтому он не установлен автоматически. Принимайте, только если файл получен из надёжного источника.") + " ") + (st.pending.notes ? st.pending.notes.slice(0, 400) : t("Свои и скрытые пункты учреждения сохранятся.")), h("span")),
          h("div", { style: { display: "flex", gap: "8px", padding: "0 16px 14px" } },
            h("button", { class: "pri", onclick: function () {
              api("POST", "/api/refs/accept", {}).then(function (r) { ST.toast(t("Справочник обновлён до выпуска") + " " + r.version); return mergeDialog(r.merge); })
                .then(reloadMe).then(A.render).catch(A.err);
            } }, ico("check"), t("Принять")),
            h("button", { onclick: function () { api("POST", "/api/refs/decline", {}).then(reloadMe).then(function () { ST.toast(t("Обновление отклонено")); A.render(); }).catch(A.err); } }, ico("xmark"), t("Отклонить"))));
      } else {
        side = h("div", { class: "set-card" }, h("h3", null, ico("circle-check"), t("Обновлений нет")),
          h("div", { class: "set-row" }, h("div", { class: "st" }, h("div", { class: "t2" },
            ST.tf("Свои пункты учреждения: {0}, скрытых общих: {1}. Обновление общего справочника их не меняет.", st.custom_count, st.hidden_count)))));
      }
      box.appendChild(h("div", { class: "set-grid" }, h("div", null, stat), h("div", null, side)));
      if (!key) return;
      var ls = A.select(st.lists.map(function (l) { return [l.key, t(l.title) + " (" + (l.count - l.hidden + l.custom) + ")"]; }), key);
      ls.addEventListener("change", function () { A.go("#/refs?list=" + ls.value); });
      return api("GET", "/api/refs/list/" + key).then(function (L) {
        var qi = h("input", { type: "search", placeholder: t("Поиск в списке"), style: { width: "220px" } });
        var showHidden = h("input", { type: "checkbox", "data-native": "1" });
        var nm = h("input", { type: "text", placeholder: t("Название своего пункта"), style: { width: "280px" } });
        var add = h("button", { class: "pri", onclick: function () {
          api("POST", "/api/refs/custom", { list: key, name: nm.value }).then(function () { ST.toast(t("Пункт добавлен")); return reloadMe(); }).then(A.render).catch(A.err);
        } }, ico("plus"), t("Добавить свой пункт"));
        nm.addEventListener("keydown", function (e) { if (e.key === "Enter") add.click(); });
        var tb = h("tbody");
        function replaceDlg(it) {
          var opts = L.items.filter(function (x) { return x.code !== it.code; }).map(function (x) { return [x.code, x.name + (x.custom ? " (" + t("свой") + ")" : "") + (x.hidden ? " (" + t("скрыт") + ")" : "")]; });
          var s2 = A.select(opts, opts[0] && opts[0][0]);
          ST.modal(ST.tf("Заменить «{0}»", it.name), h("div", null,
            h("p", { class: "muted" }, ST.tf("Пункт используется в {0} записях. Они перейдут на выбранный пункт, а «{1}» будет удалён.", it.used, it.name)),
            A.field(t("Заменить на"), s2, "wide")),
            [{ text: t("Отмена"), value: null }, { text: t("Заменить и удалить"), value: 1, cls: "pri" }]).then(function (v) {
            if (!v) return;
            api("POST", "/api/refs/custom/" + encodeURIComponent(it.code) + "/replace", { target: s2.value })
              .then(function (r) { ST.toast(t("Перенесено записей") + ": " + r.moved); return reloadMe(); }).then(A.render).catch(A.err);
          });
        }
        function renameDlg(it) {
          var n2 = h("input", { type: "text", style: { width: "100%" } }); n2.value = it.name;
          ST.modal(t("Переименовать свой пункт"), h("div", null, A.field(t("Название"), n2, "wide")),
            [{ text: t("Отмена"), value: null }, { text: t("Сохранить"), value: 1, cls: "pri" }]).then(function (v) {
            if (!v) return;
            api("PUT", "/api/refs/custom/" + encodeURIComponent(it.code), { name: n2.value }).then(function () { ST.toast(t("Сохранено")); return reloadMe(); }).then(A.render).catch(A.err);
          });
        }
        function draw() {
          tb.innerHTML = "";
          var f = qi.value.trim().toLowerCase(), n = 0;
          L.items.forEach(function (it) {
            if ((!showHidden.checked && it.hidden) || (f && it.name.toLowerCase().indexOf(f) < 0)) return;
            n++;
            var acts = h("td", { class: "acts" });
            if (it.custom) {
              acts.appendChild(h("button", { class: "sm", onclick: function () { renameDlg(it); } }, ico("pen"), t("Переименовать")));
              if (it.used) acts.appendChild(h("button", { class: "sm", onclick: function () { replaceDlg(it); } }, ico("right-left"), t("Заменить на…")));
              else acts.appendChild(h("button", { class: "sm danger", onclick: function () {
                ST.confirm(t("Удалить свой пункт?"), it.name, t("Удалить"), true).then(function (v) {
                  if (v) api("DELETE", "/api/refs/custom/" + encodeURIComponent(it.code)).then(function () { ST.toast(t("Удалено")); return reloadMe(); }).then(A.render).catch(A.err);
                });
              } }, ico("trash-can"), t("Удалить")));
            } else {
              acts.appendChild(h("button", { class: "sm", onclick: function () {
                api("PUT", "/api/refs/hidden", { list: key, code: it.code, hidden: !it.hidden }).then(function () { it.hidden = !it.hidden; draw(); return reloadMe(); }).catch(A.err);
              } }, ico(it.hidden ? "eye" : "eye-slash"), it.hidden ? t("Показать") : t("Скрыть")));
            }
            tb.appendChild(h("tr", { class: it.hidden ? "muted" : null }, h("td", null, String(n)), h("td", null, it.name),
              h("td", null, it.custom ? h("span", { class: "pill ok" }, t("свой")) : h("span", { class: "muted" }, it.code)),
              h("td", null, it.hidden ? t("скрыт") : (it.custom && L.tracked ? t("записей") + ": " + it.used : "")), acts));
          });
          if (!n) tb.appendChild(h("tr", null, h("td", { colspan: 5, class: "muted" }, t("Ничего не найдено"))));
        }
        qi.addEventListener("input", draw); showHidden.addEventListener("change", draw);
        box.appendChild(h("div", { class: "card" },
          h("div", { class: "bar", style: { display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap" } }, h("b", null, t("Список")), ls, qi,
            h("label", { class: "chk-inline" }, showHidden, " " + t("показать скрытые"))),
          L.description ? h("p", { class: "muted small" }, t(L.description)) : null,
          h("div", { style: { display: "flex", gap: "8px", margin: "10px 0" } }, nm, add),
          h("p", { class: "muted small" }, t("Общий пункт удалить нельзя — его можно скрыть. Свой пункт можно удалить, если он нигде не используется; используемый пункт удаляется через «Заменить на…».")),
          h("table", { class: "trows" }, h("thead", null, h("tr", null, h("th", null, "№"), h("th", null, t("Название")), h("th", null, t("Код")), h("th", null, t("Состояние")), h("th"))), tb)));
        draw();
      });
    });
  });
})();
