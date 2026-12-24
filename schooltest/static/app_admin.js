/* SchoolTest — классы, администрирование, справка */
"use strict";
(function () {
  var h = ST.h, t = ST.t, api = ST.api;

  /* ---------------- классы и ученики ---------------- */
  A.route("classes", function (box, args, q) {
    var admin = A.isAdmin();
    var acts = [];
    if (admin) {
      acts.push(h("button", { class: "pri", onclick: addClass }, "＋ " + A.N("new_class")));
      acts.push(h("button", { onclick: importTable }, "⬆ " + t("Из таблицы")));
      if (A.isSchool()) acts.push(h("button", { onclick: sgFile }, "⬆ " + t("Файл SchoolGrade")));
      if (A.isSchool() && A.me.settings.sg.enabled && A.me.settings.sg.import_classes) acts.push(h("button", { onclick: sgSync }, "⟳ " + t("Обновить из SchoolGrade")));
    }
    A.head(box, A.N("classes"), admin ? null : t("Списки ведёт администратор"), acts);
    var wrap = h("div", { class: "grid-cls", style: { display: "grid", gridTemplateColumns: "minmax(200px,260px) 1fr", gap: "16px" } });
    box.appendChild(wrap);
    return api("GET", A.yearQ("/api/classes")).then(function (classes) {
      var left = h("div", { class: "card", style: { padding: "8px" } });
      var right = h("div");
      wrap.appendChild(left);
      wrap.appendChild(right);
      if (!classes.length) { left.appendChild(h("div", { class: "empty" }, A.N("no_classes"))); return; }
      var cur = +(q.c || classes[0].id);
      classes.forEach(function (c) {
        left.appendChild(h("a", { href: "#/classes?c=" + c.id, style: { display: "flex", justifyContent: "space-between", padding: "6px 10px",
          borderRadius: "6px", background: c.id === cur ? "var(--sel)" : null, fontWeight: c.id === cur ? 600 : null } },
          h("span", null, c.name, c.sg_id ? h("span", { class: "muted small", title: "SchoolGrade" }, " ⟲") : null), h("span", { class: "muted" }, String(c.students))));
      });
      var C = classes.filter(function (c) { return c.id === cur; })[0] || classes[0];
      return showClass(right, C, admin);
    });
  });

  function showClass(box, C, admin) {
    return api("GET", "/api/classes/" + C.id + "/students" + (admin ? "?all=1" : "")).then(function (all) {
      var st = all.filter(function (x) { return x.active; }), gone = all.filter(function (x) { return !x.active; });
      var acts = [];
      if (admin) {
        acts.push(h("button", { class: "sm", onclick: function () { addStudent(C); } }, "＋ " + A.N("add_student")));
        acts.push(h("button", { class: "sm", onclick: function () { pasteList(C); } }, t("Вставить список")));
        acts.push(h("button", { class: "sm", onclick: function () {
          A.prompt(t("Переименовать"), t("Название"), C.name).then(function (v) { if (v) api("PUT", "/api/classes/" + C.id, { name: v }).then(A.render).catch(A.err); });
        } }, t("Переименовать")));
        acts.push(h("button", { class: "sm danger", onclick: function () {
          ST.confirm(t("Удалить?"), C.name + ". " + t("Если по списку уже проводились тесты, он будет перенесён в архив."), t("Удалить"), true).then(function (ok) {
            if (ok) api("DELETE", "/api/classes/" + C.id).then(function () { A.go("#/classes"); }).catch(A.err);
          });
        } }, t("Удалить")));
      }
      box.appendChild(h("div", { class: "bar" }, h("h2", { style: { margin: 0 } }, C.name), h("span", { class: "muted" }, ST.tf("{0} чел.", st.length)),
        h("div", { class: "sp" }), acts));
      box.appendChild(A.table(["№", t("Фамилия, имя, отчество"), ""], st.map(function (s, i) {
        return h("tr", null, h("td", { class: "num" }, String(i + 1)), h("td", null, s.name, s.sg_id ? h("span", { class: "muted small" }, " · SchoolGrade") : null),
          h("td", { class: "acts" }, h("a", { class: "btn sm", href: "#/student/" + s.id }, t("История")),
            admin ? h("button", { class: "sm", onclick: function () { editStudent(s); } }, t("Изменить")) : null,
            admin ? h("button", { class: "sm", title: t("Ученик выбыл: оценки сохранятся в архиве"), onclick: function () { leaveStudent(s); } }, t("Выбыл(а)")) : null,
            admin ? h("button", { class: "sm ghost danger", title: t("Удалить"), onclick: function () {
              ST.confirm(t("Удалить?"), s.name, t("Удалить"), true).then(function (ok) { if (ok) api("DELETE", "/api/students/" + s.id).then(A.render).catch(A.err); });
            } }, "✕") : null));
      }), { empty: t("Список пуст") }));
      if (gone.length) {
        box.appendChild(h("h3", null, t("Выбывшие ученики")));
        box.appendChild(h("p", { class: "muted small", style: { marginTop: 0 } }, t("Оценки выбывших сохраняются в архиве и остаются в результатах прошедших тестов.")));
        box.appendChild(A.table([t("Фамилия, имя, отчество"), t("Выбыл(а)"), t("Причина"), ""], gone.map(function (s) {
          return h("tr", { class: "left-row" }, h("td", null, s.name), h("td", null, s.left_date ? s.left_date.split("-").reverse().join(".") : ""), h("td", null, s.left_reason || ""),
            h("td", { class: "acts" }, h("a", { class: "btn sm", href: "#/student/" + s.id }, t("История")),
              h("button", { class: "sm", onclick: function () { api("PUT", "/api/students/" + s.id, { active: 1 }).then(function () { ST.toast(t("Ученик возвращён в список")); A.render(); }).catch(A.err); } }, t("Вернуть"))));
        }), { empty: "" }));
      }
    });
  }
  function leaveStudent(s) {
    var d = h("input", { type: "date" }); d.value = new Date().toISOString().slice(0, 10);
    var why = h("input", { type: "text", placeholder: t("например: переведён в другую школу") });
    ST.modal(t("Ученик выбыл") + ": " + s.name, h("div", null, h("p", { class: "muted", style: { marginTop: 0 } },
      t("Ученик исчезнет из списка класса и из новых тестов, а все его оценки сохранятся в архиве выбывших.")),
      h("div", { class: "form" }, A.field(t("Дата выбытия"), d), A.field(t("Причина"), why))),
      [{ text: t("Отмена"), value: null }, { text: t("В архив"), value: 1, cls: "pri" }]).then(function (v) {
      if (v) api("PUT", "/api/students/" + s.id, { active: 0, date: d.value, reason: why.value.trim() }).then(function () { ST.toast(t("Оценки сохранены в архиве выбывших")); A.render(); }).catch(A.err);
    });
  }

  /* ---------------- архив оценок выбывших ---------------- */
  A.route("leavers", function (box) {
    A.head(box, t("Архив оценок выбывших"), t("Оценки учеников, выбывших из школы, остаются здесь после их исключения из списков"),
      [h("button", { onclick: function () { ST.download(A.yearQ("/api/archive/leavers") + "&format=xlsx"); } }, "⬇ Excel")]);
    return api("GET", A.yearQ("/api/archive/leavers")).then(function (r) {
      if (!r.leavers.length) { box.appendChild(h("div", { class: "empty" }, t("Выбывших учеников в этом учебном году нет"))); return; }
      r.leavers.forEach(function (L) {
        var det = h("div", { class: "hidden", style: { marginTop: "6px" } });
        det.appendChild(L.grades.length ? A.table([t("Дата"), t("Тест"), t("Процент"), t("Отметка")], L.grades.map(function (g) {
          return h("tr", null, h("td", null, g.date.split("-").reverse().join(".")), h("td", null, g.test),
            h("td", null, g.paper || g.percent == null ? "" : String(Math.round(g.percent * 10) / 10).replace(".", ",") + " %"), h("td", null, String(g.mark || "")));
        })) : h("div", { class: "muted" }, t("Оценок нет")));
        var btn = h("button", { class: "sm", onclick: function () { det.classList.toggle("hidden"); } }, t("Оценки") + " (" + L.tests + ")");
        box.appendChild(h("div", { class: "card" }, h("div", { class: "bar" }, h("b", null, L.fio), h("span", { class: "muted" }, L.class_name),
          h("span", { class: "muted" }, L.left_date ? t("выбыл(а)") + " " + L.left_date.split("-").reverse().join(".") : ""),
          L.reason ? h("span", { class: "pill" }, L.reason) : null,
          L.avg != null ? h("span", { class: "pill ok" }, t("средняя отметка") + " " + String(L.avg).replace(".", ",")) : null,
          h("div", { class: "sp" }), btn), det));
      });
    });
  });
  function addClass() {
    A.prompt(A.N("new_class"), t("Название, например 7«А»"), "", t("Создать")).then(function (v) {
      if (v) api("POST", "/api/classes", { name: v, year_id: A.yearId() }).then(function (r) { A.go("#/classes?c=" + r.id); }).catch(A.err);
    });
  }
  function studentForm(s) {
    var l = h("input", { type: "text" }), f = h("input", { type: "text" }), m = h("input", { type: "text" });
    l.value = s.last_name || ""; f.value = s.first_name || ""; m.value = s.middle_name || "";
    return { el: h("div", { class: "form" }, A.field(t("Фамилия"), l), A.field(t("Имя"), f), A.field(t("Отчество"), m)),
             val: function () { return { last_name: l.value.trim(), first_name: f.value.trim(), middle_name: m.value.trim() }; } };
  }
  function addStudent(C) {
    var fm = studentForm({});
    ST.modal(A.N("add_student"), fm.el, [{ text: t("Отмена"), value: null }, { text: t("Добавить"), value: 1, cls: "pri" }]).then(function (v) {
      if (v) api("POST", "/api/classes/" + C.id + "/students", fm.val()).then(A.render).catch(A.err);
    });
  }
  function editStudent(s) {
    var fm = studentForm(s);
    ST.modal(s.name, fm.el, [{ text: t("Отмена"), value: null }, { text: t("Сохранить"), value: 1, cls: "pri" }]).then(function (v) {
      if (v) api("PUT", "/api/students/" + s.id, fm.val()).then(A.render).catch(A.err);
    });
  }
  function pasteList(C) {
    var ta = h("textarea", { rows: 12, placeholder: "Иванов Иван Иванович\nПетрова Анна Сергеевна" });
    ST.modal(t("Вставить список"), h("div", null, h("p", { class: "muted", style: { marginTop: 0 } },
      t("Один человек на строку: фамилия, имя, отчество. Повторы не добавляются.")), ta),
      [{ text: t("Отмена"), value: null }, { text: t("Добавить"), value: 1, cls: "pri" }]).then(function (v) {
      if (v) api("POST", "/api/classes/" + C.id + "/paste", { text: ta.value }).then(function (r) {
        ST.toast(ST.tf("Добавлено: {0}, уже были в списке: {1}", r.added, r.skipped)); A.render();
      }).catch(A.err);
    });
  }
  function importTable() {
    ST.pickFiles(".xlsx,.xls,.csv,.txt").then(function (fs) {
      if (!fs.length) return;
      return ST.readFile(fs[0]).then(function (d) {
        return api("POST", "/api/import/students/preview", { filename: d.name, data: d.data, year_id: A.yearId() });
      }).then(function (r) {
        var ok = r.rows.filter(function (x) { return !x.error; });
        var body = h("div", null,
          h("p", null, ST.tf("Строк: {0}, к загрузке: {1}", r.rows.length, ok.length) +
            (r.new_classes.length ? " · " + t("будут созданы:") + " " + r.new_classes.join(", ") : "")),
          A.table([A.N("class"), t("Фамилия"), t("Имя"), t("Отчество"), ""], r.rows.map(function (x) {
            return h("tr", { style: { background: x.error ? "var(--bad-soft)" : null } }, h("td", null, x.class), h("td", null, x.last), h("td", null, x.first),
              h("td", null, x.middle), h("td", null, x.error ? h("span", { class: "bad" }, t(x.error)) : x.exists ? h("span", { class: "muted" }, t("уже есть — обновится")) : h("span", { class: "ok" }, t("новый"))));
          })));
        return ST.modal(t("Проверьте данные"), body, [{ text: t("Отмена"), value: null }, { text: t("Загрузить"), value: 1, cls: "pri" }], true).then(function (v) {
          if (!v) return;
          return api("POST", "/api/import/students/commit", { rows: r.rows, year_id: A.yearId() }).then(function (res) {
            ST.toast(ST.tf("Добавлено: {0}, обновлено: {1}", res.added, res.updated)); A.render();
          });
        });
      });
    }).catch(A.err);
  }
  function sgFile() {
    ST.pickFiles(".json,.sgclasses").then(function (fs) {
      if (!fs.length) return;
      return ST.readFile(fs[0]).then(function (d) { return api("POST", "/api/import/schoolgrade_file", { data: d.data }); }).then(sgDone);
    }).catch(A.err);
  }
  function sgSync() { api("POST", "/api/sg/sync_classes", {}, { timeout: 60000 }).then(sgDone).catch(A.err); }
  function sgDone(r) {
    ST.modal(t("Списки обновлены"), h("ul", null, h("li", null, ST.tf("новых списков: {0}, обновлено: {1}", r.classes_new, r.classes_updated)),
      h("li", null, ST.tf("добавлено: {0}, обновлено: {1}, выбыли: {2}", r.added, r.updated, r.deactivated)))).then(A.render);
  }

  /* ---------------- настройки ---------------- */
  A.route("admin", function (box) {
    if (!A.isAdmin()) return A.go("#/tests");
    return api("GET", "/api/settings").then(function (S) {
      var first = !S.org_type;
      A.head(box, first ? t("Первоначальная настройка") : t("Настройки"), first ? t("Выберите тип организации — от него зависят названия и функции программы.") : null);
      var org = A.select([["", "—"]].concat(Object.keys(S.org_types).map(function (k) { return [k, t(S.org_types[k])]; })), S.org_type || "");
      var country = A.select([["BY", t("Беларусь")], ["RU", t("Россия")]], S.country || "BY");
      var name = h("input", { type: "text" }); name.value = S.school_name;
      var lang = A.select([["ru", "Русский"], ["be", "Беларуская"]], S.lang);
      var sw = A.check(t("Ученик может переключить язык на своём экране"), S.student_lang_switch);
      var up = h("input", { type: "number", min: 1, max: 50, style: { width: "90px" } }); up.value = S.upload_max_mb;
      var thr = S.default_scale.map(function (x) { return x.slice(); });
      var thrBox = h("div", { style: { display: "flex", gap: "6px", flexWrap: "wrap" } });
      thr.forEach(function (r) {
        var inp = h("input", { type: "number", min: 0, max: 100, step: "0.5", style: { width: "64px" } });
        inp.value = r[0];
        inp.addEventListener("input", function () { r[0] = parseFloat(inp.value.replace(",", ".")) || 0; });
        thrBox.appendChild(h("label", { class: "f", style: { alignItems: "center" } }, h("b", { style: { color: "var(--brand)", fontSize: "15px" } }, String(r[1])), inp));
      });
      box.appendChild(h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Организация")),
        h("div", { class: "form" }, A.field(t("Страна"), country), A.field(t("Тип организации"), org), A.field(t("Название учреждения"), name, "wide"),
          A.field(t("Язык интерфейса по умолчанию"), lang), A.field(t("Размер файла ответа ученика, МБ"), up)), sw));
      box.appendChild(h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Шкала отметок по умолчанию")),
        h("p", { class: "muted", style: { marginTop: 0 } }, t("Процент выполнения, с которого ставится отметка. Учитель может задать в тесте свою шкалу или выбрать нормы оценки.")),
        thrBox, h("button", { class: "sm", style: { marginTop: "8px" }, onclick: function () {
          var d = [[95, 10], [85, 9], [75, 8], [65, 7], [55, 6], [45, 5], [35, 4], [25, 3], [15, 2], [0, 1]];
          thrBox.querySelectorAll("input").forEach(function (i, k) { i.value = d[k][0]; thr[k][0] = d[k][0]; });
        } }, t("Вернуть стандартную"))));
      var sgCard = h("div", { class: "card" });
      var sgf = S.sg_full || {};
      var url = h("input", { type: "text", placeholder: "http://192.168.1.10:8080" }); url.value = sgf.url || "";
      var key = h("input", { type: "text", placeholder: t("ключ из настроек SchoolGrade") }); key.value = sgf.key || "";
      var imp = A.check(t("Импорт классов и учеников из SchoolGrade"), sgf.import_classes);
      var exp = A.check(t("Отправка отметок за тесты в журнал SchoolGrade"), sgf.export_marks);
      var sgStatus = h("span", { class: "small" });
      sgCard.appendChild(h("h2", { style: { marginTop: 0 } }, t("Связь с SchoolGrade")));
      sgCard.appendChild(h("p", { class: "muted", style: { marginTop: 0 } }, t("Адрес программы SchoolGrade в сети и ключ доступа (в SchoolGrade: «Настройки» → «Связь с SchoolTest»). Программа работает и без SchoolGrade.")));
      sgCard.appendChild(h("div", { class: "form" }, A.field(t("Адрес SchoolGrade"), url), A.field(t("Ключ доступа"), key)));
      sgCard.appendChild(imp);
      sgCard.appendChild(exp);
      sgCard.appendChild(h("div", { class: "bar", style: { marginTop: "8px" } }, h("button", { class: "sm", onclick: function () {
        sgStatus.textContent = t("Проверка…");
        sgStatus.className = "small muted";
        api("POST", "/api/sg/ping", { url: url.value, key: key.value }, { timeout: 30000 }).then(function (r) {
          sgStatus.className = "small ok"; sgStatus.textContent = "✓ " + t("Связь есть") + (r.school ? ": " + r.school : "") + (r.version ? " (SchoolGrade " + r.version + ")" : "");
        }).catch(function (e) { sgStatus.className = "small bad"; sgStatus.textContent = e.message; });
      } }, t("Проверить связь")), sgStatus));
      var orgNote = h("div");
      function upd() { sgCard.classList.toggle("hidden", org.value !== "school"); }
      org.addEventListener("change", upd);
      upd();
      box.appendChild(sgCard);
      box.appendChild(orgNote);
      box.appendChild(h("div", { class: "bar" }, h("button", { class: "pri", onclick: function () {
        if (!org.value) { ST.toast(t("Выберите тип организации"), true); return; }
        api("PUT", "/api/settings", { country: country.value, org_type: org.value, school_name: name.value, lang: lang.value,
          student_lang_switch: sw.querySelector("input").checked, upload_max_mb: +up.value || 10, default_scale: thr,
          sg: { url: url.value, key: key.value, import_classes: imp.querySelector("input").checked, export_marks: exp.querySelector("input").checked } })
          .then(function () { return A.reloadMe(); }).then(function () {
            ST.toast(t("Сохранено"));
            if (!ST.savedLang()) ST.setLang(lang.value);
            A.go(first ? "#/classes" : "#/admin");
          }).catch(A.err);
      } }, t("Сохранить"))));
    });
  });

  /* ---------------- пользователи ---------------- */
  A.route("users", function (box) {
    if (!A.isAdmin()) return A.go("#/tests");
    A.head(box, A.N("teachers"), t("Учётные записи для входа в программу"), [h("button", { class: "pri", onclick: addUser }, "＋ " + t("Добавить"))]);
    return api("GET", "/api/users").then(function (us) {
      box.appendChild(A.table([t("ФИО"), t("Логин"), t("Роль"), t("Тестов"), t("Последний вход"), t("Состояние"), ""], us.map(function (u) {
        return h("tr", null, h("td", null, u.full_name), h("td", null, u.login), h("td", null, u.role === "admin" ? t("администратор") :
          (u.role === "psychologist" ? t("педагог-психолог") : A.N("teacher").toLowerCase()) +
            ((u.roles || "") ? " + " + (u.roles.split(",").indexOf("psychologist") >= 0 ? t("педагог-психолог") : A.N("teacher").toLowerCase()) : "")),
          h("td", { class: "num" }, String(u.tests)), h("td", null, u.last_login ? A.date(u.last_login, true) : ""),
          h("td", null, u.active ? (u.must_change ? h("span", { class: "pill warn" }, t("ждёт смены пароля")) : h("span", { class: "pill ok" }, t("активен"))) :
            h("span", { class: "pill" }, t("отключён"))),
          h("td", { class: "acts" },
            h("button", { class: "sm", onclick: function () { editUser(u); } }, t("Изменить")),
            h("button", { class: "sm", onclick: function () {
              ST.confirm(t("Сбросить пароль?"), u.login, t("Сбросить")).then(function (ok) {
                if (ok) api("POST", "/api/users/" + u.id + "/reset", {}).then(function (r) { A.showPassword(t("Новый пароль"), u.login, r.password); }).catch(A.err);
              });
            } }, t("Сбросить пароль")),
            u.id !== A.me.user.id ? h("button", { class: "sm ghost danger", onclick: function () {
              ST.confirm(t("Удалить пользователя?"), u.login + (u.tests ? ". " + t("Его тесты останутся в программе.") : ""), t("Удалить"), true).then(function (ok) {
                if (ok) api("DELETE", "/api/users/" + u.id).then(A.render).catch(A.err);
              });
            } }, "✕") : null));
      })));
    });
  });
  function userForm(u) {
    var fn = h("input", { type: "text" }); fn.value = u.full_name || "";
    var lg = h("input", { type: "text", disabled: u.id ? true : null }); lg.value = u.login || "";
    var role = A.select([["teacher", A.N("teacher")], ["psychologist", t("Педагог-психолог")], ["admin", t("Администратор")]], u.role || "teacher");
    var act = A.check(t("Может входить"), u.id ? u.active : true);
    // 1.5: совмещение ролей «учитель» и «педагог-психолог»
    var extra = h("input", { type: "checkbox" }), extraLbl = h("span"), extraBox = h("label", { style: { display: "inline-flex", gap: "6px", alignItems: "center" } }, extra, extraLbl);
    extra.checked = !!(u.roles || "").trim();
    function syncExtra() {
      var other = role.value === "teacher" ? t("Педагог-психолог") : t("Учитель");
      extraLbl.textContent = t("Совмещает роль") + ": " + other;
      extraBox.style.display = role.value === "admin" ? "none" : "";
    }
    role.onchange = syncExtra; syncExtra();
    return { el: h("div", null, h("div", { class: "form" }, A.field(t("ФИО"), fn, "wide"), A.field(t("Логин"), lg), A.field(t("Роль"), role), A.field(t("Дополнительно"), extraBox)), u.id ? act : null),
             val: function () {
               var other = role.value === "teacher" ? "psychologist" : "teacher";
               return { full_name: fn.value.trim(), login: lg.value.trim(), role: role.value, roles: (extra.checked && role.value !== "admin") ? [other] : [], active: act.querySelector("input").checked ? 1 : 0 };
             } };
  }
  function addUser() {
    var f = userForm({});
    ST.modal(t("Новый пользователь"), f.el, [{ text: t("Отмена"), value: null }, { text: t("Создать"), value: 1, cls: "pri" }]).then(function (v) {
      if (!v) return;
      var d = f.val();
      api("POST", "/api/users", d).then(function (r) { A.showPassword(t("Пользователь создан"), d.login, r.password).then(A.render); }).catch(A.err);
    });
  }
  function editUser(u) {
    var f = userForm(u);
    ST.modal(u.login, f.el, [{ text: t("Отмена"), value: null }, { text: t("Сохранить"), value: 1, cls: "pri" }]).then(function (v) {
      if (v) api("PUT", "/api/users/" + u.id, f.val()).then(A.render).catch(A.err);
    });
  }

  /* ---------------- HTTPS и адрес (1.4) ---------------- */
  A.route("https", function (box) {
    if (!A.isAdmin()) return A.go("#/tests");
    A.head(box, t("HTTPS и адрес"), t("Адрес по имени компьютера и собственный сертификат безопасности школы. HTTP и HTTPS работают на одном порту."));
    return api("GET", "/api/https").then(function (D) {
      var host = (D.host || "").toUpperCase();
      var mono = { fontFamily: "Consolas, monospace" };
      box.appendChild(h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Адрес программы")),
        h("div", { class: "muted" }, t("Сообщите пользователям адрес по имени компьютера — он не меняется при смене IP-адреса.")),
        D.urls.map(function (u, i) { return h("div", { style: { fontFamily: mono.fontFamily, fontWeight: i === 0 ? "700" : "400" } }, u); })));
      var years = A.select([["0", t("Бессрочный (по умолчанию)")], ["1", t("1 год")], ["2", t("2 года")], ["5", t("5 лет")], ["10", t("10 лет")]], "0");
      var names = h("input", { type: "text", placeholder: t("дополнительные имена через пробел, например test.school.local"), style: { width: "100%" } });
      var newca = h("input", { type: "checkbox" });
      var en = h("input", { type: "checkbox" });
      en.checked = !!D.enabled; en.disabled = !D.has_server;
      en.onchange = function () {
        api("POST", "/api/https/enable", { enabled: en.checked }).then(function () { ST.toast(en.checked ? t("HTTPS включён на порту") + " " + D.port : t("HTTPS отключён")); A.render(); }).catch(A.err);
      };
      var nu = function (v) { return v === "unlimited" ? t("бессрочно") : v; };
      var info = D.has_server ? h("div", null,
        h("div", null, t("Корневой сертификат школы") + ": ", h("b", null, D.ca ? D.ca.subject : "—"), D.ca ? " · " + t("действует до") + " " + nu(D.ca.not_after) : ""),
        h("div", null, t("Сертификат сервера") + ": " + D.server.dns.join(", ") + " · " + t("до") + " " + nu(D.server.not_after)),
        D.server.covers_host ? null : h("div", { class: "warnbox" }, t("В сертификате нет имени этого компьютера") + " (" + D.host + ") — " + t("выпустите сертификат заново.")),
        D.server.expired ? h("div", { class: "warnbox" }, t("Срок действия сертификата истёк.")) : null,
        D.ca ? h("div", { class: "muted", style: { fontFamily: mono.fontFamily, fontSize: "11px", wordBreak: "break-all" } }, "SHA-256: " + D.ca.sha256) : null)
        : h("div", { class: "muted" }, t("Сертификат ещё не создан."));
      var gen = h("button", { class: "pri", onclick: function () {
        var go = function () {
          ST.toast(t("Создание ключей — подождите несколько секунд…"));
          api("POST", "/api/https/generate", { years: +years.value, names: names.value, new_ca: newca.checked }, { timeout: 120000 })
            .then(function () { ST.toast(t("Сертификат создан")); A.render(); }).catch(A.err);
        };
        if (D.has_ca && newca.checked) ST.confirm(t("Новый корневой сертификат"), t("Его придётся заново установить на всех компьютерах. Продолжить?")).then(function (ok) { if (ok) go(); });
        else go();
      } }, D.has_server ? t("Перевыпустить сертификат") : t("Создать сертификат"));
      box.appendChild(h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Сертификат безопасности (HTTPS)")),
        h("div", { class: "muted" }, t("Программа создаёт собственный корневой сертификат школы и сертификат сервера для адреса") + " https://" + host + ":" + D.port + ". " +
          t("Тот же комплект можно импортировать в SchoolGrade (на этот же или другой сервер школы).")),
        info,
        h("div", { class: "bar" }, h("label", null, t("Срок действия") + " "), years,
          h("label", { style: { marginLeft: "10px" } }, newca, " " + t("Создать новый корневой сертификат (потребует повторной установки на всех ПК)"))),
        h("div", { style: { margin: "6px 0" } }, names),
        h("div", { class: "bar" }, gen, h("label", { style: { marginLeft: "10px" } }, en, " " + t("Включить HTTPS")))));
      box.appendChild(h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Установка на компьютеры школы")),
        h("ol", null,
          h("li", null, t("Скачайте корневой сертификат") + ": ", h("a", { href: "/ca.cer" }, "schoolca.cer"), " (" + t("или откройте") + " http://" + host + ":" + D.port + "/ca.cer " + t("на нужном ПК") + ")."),
          h("li", null, t("Откройте файл → «Установить сертификат» → «Локальный компьютер» → «Поместить в следующее хранилище» → «Доверенные корневые центры сертификации».")),
          h("li", null, t("Перезапустите браузер и откройте") + " https://" + host + ":" + D.port + ". " + t("Для массовой установки используйте install_ca.bat из комплекта экспорта (от имени администратора) или групповую политику."))),
        h("div", { class: "muted" }, t("Устанавливайте только schoolca.cer. Закрытые ключи (*.key) никому не передавайте."))));
      box.appendChild(h("div", { class: "card" }, h("h2", { style: { marginTop: 0 } }, t("Экспорт и импорт")),
        h("div", { class: "muted" }, t("Комплект (ZIP) подходит для SchoolTest и SchoolGrade: корневой сертификат, сертификат сервера и ключи. При импорте на другой компьютер сертификат сервера выпускается заново для его имени из того же корневого — на компьютерах пользователей ничего переустанавливать не нужно. Можно импортировать и собственный сертификат: файлы .crt/.pem + .key.")),
        h("div", { class: "bar" },
          h("button", { disabled: !D.has_server, onclick: function () { ST.download("/api/https/export?keys=1"); } }, t("Экспорт с ключами (в тайне!)")),
          h("button", { disabled: !D.has_server, onclick: function () { ST.download("/api/https/export?keys=0"); } }, t("Экспорт без ключей")),
          h("button", { onclick: function () {
            ST.pickFiles(".zip,.crt,.cer,.pem,.key", true).then(function (fs) {
              if (!fs.length) return;
              return Promise.all(fs.map(function (f) { return ST.readFile(f); })).then(function (list) {
                return api("POST", "/api/https/import", { files: list.map(function (x) { return { name: x.name, data: x.data }; }) }, { timeout: 120000 });
              }).then(function (r) { ST.toast(t("Сертификат импортирован") + ((r.warnings || []).length ? ". " + r.warnings.join(" ") : "")); A.render(); });
            }).catch(A.err);
          } }, t("Импорт…")),
          D.has_server ? h("button", { class: "danger", onclick: function () {
            ST.confirm(t("Удалить сертификат?"), t("Сертификат будет удалён с этого компьютера, HTTPS отключится."), t("Удалить"), true).then(function (ok) {
              if (ok) api("DELETE", "/api/https").then(A.render).catch(A.err);
            });
          } }, t("Удалить")) : null)));
    });
  });

  /* ---------------- резервные копии ---------------- */
  A.route("backup", function (box) {
    if (!A.isAdmin()) {
      A.head(box, t("Резервные копии"), t("Копия создаётся автоматически раз в сутки. Все данные хранятся в одном файле schooltest.db рядом с программой."));
      box.appendChild(h("div", { class: "card" }, h("p", { style: { marginTop: 0 } }, t("Восстановить данные из копии может администратор.")),
        h("button", { class: "pri", onclick: function () { api("POST", "/api/backups", {}).then(function (r) { ST.toast(t("Копия создана") + ": " + r.name); }).catch(A.err); } },
          t("Создать копию сейчас"))));
      return;
    }
    A.head(box, t("Резервные копии"), t("Копия создаётся автоматически раз в сутки. Все данные хранятся в одном файле schooltest.db рядом с программой."), [
      h("button", { class: "pri", onclick: function () { api("POST", "/api/backups", {}).then(function () { ST.toast(t("Копия создана")); A.render(); }).catch(A.err); } }, t("Создать копию сейчас")),
      h("button", { onclick: function () {
        ST.pickFiles(".db").then(function (fs) {
          if (!fs.length) return;
          return ST.confirm(t("Восстановить из файла?"), t("Текущие данные будут заменены данными из копии. Перед этим программа сохранит копию текущего состояния."), t("Восстановить"), true).then(function (ok) {
            if (!ok) return;
            return ST.readFile(fs[0]).then(function (d) { return api("POST", "/api/backups/restore", { data: d.data }, { timeout: 180000 }); })
              .then(function () { ST.toast(t("Данные восстановлены")); setTimeout(function () { location.reload(); }, 800); });
          });
        }).catch(A.err);
      } }, t("Восстановить из файла…"))]);
    return api("GET", "/api/backups").then(function (list) {
      box.appendChild(A.table([t("Файл"), t("Размер"), ""], list.map(function (b) {
        return h("tr", null, h("td", null, b.name), h("td", null, Math.round(b.size / 1024) + " КБ"),
          h("td", { class: "acts" }, h("button", { class: "sm", onclick: function () { ST.download("/api/backups/" + encodeURIComponent(b.name)); } }, "⬇ " + t("Скачать")),
            h("button", { class: "sm danger", onclick: function () {
              ST.confirm(t("Восстановить эту копию?"), b.name + ". " + t("Текущие данные будут заменены. Перед этим программа сохранит копию текущего состояния."), t("Восстановить"), true)
                .then(function (ok) { if (ok) api("POST", "/api/backups/restore", { name: b.name }).then(function () { ST.toast(t("Данные восстановлены")); setTimeout(function () { location.reload(); }, 800); }).catch(A.err); });
            } }, t("Восстановить"))));
      }), { empty: t("Копий пока нет") }));
    });
  });

  A.route("audit", function (box) {
    if (!A.isAdmin()) return A.go("#/tests");
    A.head(box, t("Журнал действий"), t("Последние 500 событий"));
    return api("GET", "/api/audit").then(function (rows) {
      box.appendChild(A.table([t("Время"), t("Пользователь"), "IP", t("Действие"), t("Подробности")], rows.map(function (r) {
        return [A.date(r.created_at, true), r.login || "", r.ip || "", r.action, String(r.details || "").slice(0, 200)];
      })));
    });
  });

  A.route("password", function (box) {
    A.head(box, t("Смена пароля"));
    var o = h("input", { type: "password", autocomplete: "current-password" });
    var n1 = h("input", { type: "password", autocomplete: "new-password" });
    var n2 = h("input", { type: "password", autocomplete: "new-password" });
    box.appendChild(h("div", { class: "card", style: { maxWidth: "420px" } }, A.field(t("Текущий пароль"), o), h("br"), A.field(t("Новый пароль"), n1), h("br"),
      A.field(t("Повторите новый пароль"), n2), h("br"), h("button", { class: "pri", onclick: function () {
        if (n1.value !== n2.value) { ST.toast(t("Пароли не совпадают"), true); return; }
        api("POST", "/api/me/password", { old: o.value, new: n1.value }).then(function () { ST.toast(t("Пароль изменён")); A.go("#/tests"); }).catch(A.err);
      } }, t("Сохранить"))));
  });

  /* ---------------- справка (1.3: подробнее, по вкладкам) ---------------- */
  var HELP_CATS = [
    ["start", t("Начало работы"), [
      [t("Списки"), t("Администратор добавляет списки (вручную, вставкой, из таблицы Excel/CSV или из SchoolGrade) и учётные записи учителей, психологов и других администраторов.")],
      [t("Учебный год"), t("В конце года администратор переводит учащихся: «Учебные годы» → «Перевести на следующий год…». Прошлые годы выбираются в левой панели — там сохраняются классы, тесты и отметки.")],
      [t("Адрес программы"), t("Устройства учеников открывают адрес программы в браузере. Он показан в окне SchoolTest на компьютере учителя — обычно это http://192.168.1.10:8081 (адрес сети) или http://ИМЯ-КОМПЬЮТЕРА:8081 (имя компьютера учителя, если в сети работает DNS-разрешение имён).")],
      [t("Выбывшие учащиеся"), t("В списке класса кнопка «Выбыл(а)» убирает учащегося из класса и из новых тестов, но все его отметки сохраняются. «Архив выбывших» (меню администратора) показывает дату и причину выбытия, среднюю отметку и результаты по тестам; таблицу можно выгрузить в Excel, а учащегося — вернуть в класс.")],
      [t("Оформление и телефон"), t("Внешний вид выбирается на странице «Оформление» (ссылка под именем пользователя): современное или классическое оформление и тема — авто, светлая или тёмная. На телефоне внизу панель вкладок, остальные разделы — в «Ещё». Если программа открыта по HTTPS, её можно добавить на экран «Домой»: она запускается как приложение, а интерфейс открывается и без сети (данные всегда берутся с сервера школы).")]]],
    ["net", t("Сеть, HTTPS, автозапуск"), [
      [t("Адрес по имени компьютера"), t("В окне SchoolTest и в «Администрирование → HTTPS и адрес» первым в списке показан адрес по имени компьютера (http://ИМЯ-КОМПЬЮТЕРА:8081). Он не меняется при смене IP-адреса — сообщите его ученикам.")],
      [t("Автозапуск"), t("В окне программы отметьте «Запускать при старте Windows (автозагрузка)» и нажмите «Применить» (подтвердите запрос Windows). Программа создаст задание планировщика Windows: сервер будет стартовать вместе с компьютером, до входа пользователя в систему. Пока автозапуск включён, окно нельзя закрыть крестиком: снимите галочку и нажмите «Применить». Если настроить не удалось, программа покажет причину (она же записывается в файл service_cmd.log в папке данных).")],
      [t("Обновление программы"), t("В окне программы нажмите «Проверить обновления». Если вышла новая версия, нажмите «Обновить»: программа скачает архив нужной разрядности, создаст резервную копию данных, заменит exe и запустится снова. Данные школы не затрагиваются; если замена не удалась, запускается прежняя версия, а причина записывается в update.log. Если включён автозапуск, Windows запросит права администратора. Программа проверяет, что скрипт обновления действительно запустился, и пробует несколько способов запуска; если ни один не сработал, она покажет путь к файлу .bat — закройте программу и запустите его вручную.")],
      [t("HTTPS-сертификат"), t("«Администрирование → HTTPS и адрес» → «Создать сертификат». По умолчанию он бессрочный, можно выбрать 1, 2, 5 или 10 лет. HTTP и HTTPS работают на одном порту (8081) одновременно. Скачайте корневой сертификат schoolca.cer (адрес /ca.cer) и установите его на компьютеры в «Доверенные корневые центры сертификации» — тогда браузер не будет предупреждать об угрозе.")],
      [t("Экспорт и импорт сертификата"), t("Комплект (ZIP) подходит и для SchoolGrade: импортируйте его на другом компьютере или в другой программе школы — сертификат сервера будет выпущен заново для имени этого компьютера из того же корневого, поэтому на компьютерах пользователей ничего переустанавливать не нужно. Закрытые ключи (*.key) никому не передавайте.")]]],
    ["tests", t("Тесты"), [
      [t("Создание теста"), t("Создайте тест или загрузите готовый (файл SchoolTest, текст из Word, таблица Excel). Вопросы объединяются в задания; из задания можно выдавать случайные вопросы.")],
      [t("Шкала"), t("В настройках теста выберите шкалу: по проценту выполнения или по нормам оценки (таблица баллов → отметка).")],
      [t("Формулы"), t("Кнопка «ƒx» открывает редактор формул: палитра символов, запись LaTeX и предпросмотр. В тексте формула хранится между \\( и \\).")],
      [t("Банк вопросов"), t("Любой вопрос теста можно отправить в общий банк школы (кнопка «В банк»), указав предмет и теги. Из банка вопрос вставляется в любой другой тест — так удобно собирать новые тесты из уже проверенных вопросов.")],
      [t("Папки"), t("Раздел «Тесты» → кнопка «В папку» у карточки теста: тесты раскладываются по папкам произвольной вложенности (по предметам, классам и т.п.). Тест без папки остаётся в «корневой». На телефоне папки показаны компактной полосой над карточками. Папки бывают общими (видны всем, ими управляет администратор) и личными (значок замка: видны только владельцу и администратору, они же их переименовывают, перемещают и удаляют). При создании папки отметьте «Личная папка». При удалении папки тесты не удаляются, а переходят в корневую папку.")],
      [t("Избранное"), t("Звёздочка на карточке теста или методики закрепляет её в «Избранном» — своё у каждого пользователя.")],
      [t("Задачи с кодом"), t("Тип вопроса «Код»: условие, примеры, подзадачи с баллами и тестами (вручную или из ZIP-архива). Ученик пишет программу на разрешённом языке и отправляет её — проверка идёт сразу на компьютере с SchoolTest. Компиляторы — в разделе «Компиляторы».")],
      [t("Числовые вопросы с параметрами"), t("Тип «Числовой ответ»: задайте параметры (диапазон и шаг), формулу правильного ответа и допуск. В тексте пишите {s}, {t} — у каждого ученика будут свои числа. Единицы можно игнорировать, дробную часть ученик пишет через запятую или точку.")],
      [t("Матрица, рубрики, взаимопроверка"), t("Матричный вопрос — таблица «строки × столбцы» с галочками. Для эссе добавьте рубрику: критерии оцениваются ползунками. Включите взаимопроверку в настройках теста — ученики после сдачи оценивают работы одноклассников; оценки «всем максимум» не учитываются.")],
      [t("Попытки и доступ"), t("В настройках теста: число попыток, повтор не раньше чем через N часов (24 — сутки), окно доступа «с … до …». Кнопка «Сомневаюсь» и отчёт «Сомнения» показывают, где класс не уверен в ответах.")],
      [t("Экспорт в LaTeX и Markdown"), t("На странице теста: кнопки «LaTeX» и «Markdown» — условия и ключ; формулы сохраняются.")]]],
    ["run", t("Проведение"), [
      [t("Запуск"), t("Нажмите «Провести», выберите список. Ученики открывают адрес программы, вводят код и выбирают себя в списке.")],
      [t("Сбой у ученика"), t("Если компьютер ученика завис, он открывает тест на другом устройстве — в наблюдении появится кнопка «Разрешить продолжить». Ответы и таймер сохраняются.")],
      [t("Бумажный тест"), t("Выберите «На бумаге» при запуске: программа напечатает варианты и ключ, а после проверки вы внесёте отметки.")],
      [t("Проверка на списывание"), t("В настройках теста можно включить проверку на списывание: порог совпадения ответов у пары учащихся, подозрительно быстрые ответы, частый уход со страницы. Учитель выбирает — только показывать отчёт о подозрительных попытках или ещё и приостанавливать их до решения учителя (кнопка «Разблокировать» в наблюдении за проведением).")],
      [t("Блиц-опрос"), t("Настройки теста → «Режим Блиц-опрос». После запуска откройте «Общий экран» (адрес /blitz/КОД/screen) на проекторе, дождитесь учеников и нажмите «Начать игру». Вопросы идут по таймеру сами; после каждого показываются правильный ответ и рейтинг.")],
      [t("Компьютер ученика"), t("Программа запоминает, с какого компьютера ученик проходит тест: в наблюдении под фамилией показано имя компьютера (например, INF1-1), в отчёте о результатах — столбец «Компьютер». Имя определяется по сети; если сеть его не сообщает, показывается IP-адрес.")]]],
    ["check", t("Проверка и отчёты"), [
      [t("Проверка"), t("Развёрнутые ответы и файлы проверяются на вкладке «Проверка». Итоговая отметка появляется после проверки.")],
      [t("Отчёты"), t("Результаты, анализ вопросов и история ученика выгружаются в Excel и печатаются.")],
      [t("Динамика класса"), t("«Проведение и результаты → Динамика класса»: средний результат по тестам и освоение тем. Темы задаются полем «Темы вопроса» в редакторе.")]]],
    ["psy", t("Психодиагностика"), [
      [t("Проведение методик"), t("Педагог-психолог проводит методики по коду, как тест: ДДО Климова, КОС, EPI, карта интересов, ШТУР-2, социометрия, анкета школьной мотивации Лускановой, тест школьной тревожности Филлипса, шкала тревожности Спилбергера — Ханина, интересы (9 класс), анкета Басса, самооценка Фетискина, эмоциональный интеллект Холла, стиль поведения в конфликте Томаса, опросник суицидального риска Разуваевой и другие. Подсчёт по ключу, интерпретация, графики и сводка по классу — автоматически.")],
      [t("Анкета Басса"), t("Каждый из 27 пунктов показан учащемуся двумя вопросами: сначала он выбирает вариант, который подходит ему больше всего, затем — меньше всего. Если в обоих вопросах выбран один и тот же вариант, пункт не учитывается, а в результате появляется предупреждение.")],
      [t("Закрытая методика"), t("Опросник суицидального риска Разуваевой — закрытая методика: учащийся после ответов видит только благодарность, результат не показывается ему ни при каких настройках. При факторе риска не меньше 75% от максимума на странице учащегося появляется пометка «Требует внимания» (это порог программы, а не норма первоисточника).")],
      [t("Кто видит результаты"), t("Результаты психодиагностики видят только психологи и администратор; показ результата самому учащемуся включается в настройках конкретной методики.")],
      [t("Категории вверху списка"), t("Карточки вверху раздела «Психодиагностика» (Все методики, Избранное, затем по направлениям) быстро отфильтровывают список методик.")],
      [t("Профориентационный профиль"), t("На странице учащегося — сводный профиль по последним прохождениям ДДО, Карты интересов, интересов (9 класс), анкеты Басса, КОС и ШТУР-2: ведущие шкалы и краткий вывод. Чем больше методик пройдено, тем полнее профиль.")],
      [t("Сравнение повторных обследований"), t("Если учащийся проходил одну и ту же методику дважды, их можно сравнить: таблица «было — стало» по каждой шкале с разницей показывает динамику.")]]],
    ["exam", t("Подготовка к ЦЭ/ЦТ"), [
      [t("Вариант и ключи"), t("«Подготовка к ЦЭ/ЦТ» → «Создать вариант»: выберите предмет и номер варианта. Число заданий и баллы подставятся по схеме РИКЗ. Для каждого задания части А отметьте верные варианты, для части В введите ответ и тип проверки. Кнопка «Вставить ключи списком» заполняет всё сразу. Тексты заданий в программу не вводятся.")],
      [t("Тестовый балл"), t("В поле «Перевод в тестовый балл» запишите таблицу соответствия по одной паре в строке: первичный = тестовый (например, 35=78). Без таблицы показывается только первичный балл.")],
      [t("Онлайн-бланк"), t("«Провести» → выберите класс и что увидит ученик после отправки. Ученики открывают адрес программы, вводят код, выбирают себя и заполняют бланк: часть А, отмена ошибочных отметок, часть В, замена ответов. После отправки бланк подсчитывается автоматически.")],
      [t("Бумажные бланки"), t("«Печать бланков» выдаёт чёрно-белые бланки ответов по образцу РИКЗ с номером варианта и кодом предмета; учащийся вписывает остальное сам. Заполненные бланки вносятся на странице результатов в блоке «Ввод с бумажного бланка»: выберите учащегося, перенесите отметки, нажмите «Сохранить результат».")],
      [t("Разбор"), t("На странице результатов видны баллы по частям, разбор каждого бланка, средние значения, распределение баллов и самые трудные задания. Кнопка Excel выгружает таблицу.")]]],
    ["surveys", t("Анкеты"), [
      [t("Конструктор"), t("Раздел «Анкеты»: вопросы пяти типов — один вариант, несколько вариантов (можно ограничить: «не больше N»), шкала согласия, таблица с оценкой (например, каждое качество от 1 до 10), открытый ответ. К вариантам можно добавить «Другое» с полем для своего ответа. Анкета без баллов и правильных ответов.")],
      [t("Шаблоны"), t("Кнопка «Из шаблона» создаёт готовую анкету, например «Представление о педагогической профессии» (Лобашева, Потапова). Созданную анкету можно изменить.")],
      [t("Проведение"), t("Кнопка «Провести» выдаёт код анкеты. Респонденты открывают тот же адрес программы и тот же экран ввода кода, что и для теста — программа сама определит, что это анкета.")],
      [t("Аудитория"), t("Поле «Кому предлагается код» — это описание того, кому код раздаётся (учащимся по списку класса, анонимно, педагогам), не влияет на технический способ ответа — он всегда по коду.")],
      [t("Результаты"), t("По вопросам с вариантами ответа программа показывает частоты; по таблице оценок — среднее и распределение по каждой строке; по открытым вопросам и «Другое» — список ответов. Для анонимных анкет имена респондентов не сохраняются.")]]],
    ["admin", t("Администрирование"), [
      [t("Резервные копии"), t("Создать резервную копию может администратор или учитель. Восстановить из резервной копии может только администратор — восстановление заменяет все данные школы, поэтому перед восстановлением программа сама делает дополнительную копию текущего состояния.")],
      [t("Забыли пароль администратора"), t("В окне программы на компьютере, где установлен SchoolTest, есть кнопка «Сбросить пароль» — для неё нужен физический доступ к этому компьютеру.")],
      [t("Порт и сеть"), t("Порт программы по умолчанию — 8081. Если ученики не могут открыть адрес: компьютер с SchoolTest и устройства учеников должны быть в одной сети; откройте порт в брандмауэре Windows — запустите firewall_open_port.bat от имени администратора.")]]]
  ];
  var HELP_ICONS = { start: "rocket", net: "network-wired", tests: "clipboard-list", run: "play", check: "square-check",
    psy: "brain", exam: "file-pen", surveys: "square-poll-vertical", admin: "gear" };
  A.route("help", function (box, args, q) {
    var cur = (q && q.tab) || "start";
    A.head(box, t("Как пользоваться"));
    box.appendChild(A.tabs(HELP_CATS.map(function (c) {
      return [c[0], "#/help?tab=" + c[0], h("span", { class: "tabl" }, ICO.ico(HELP_ICONS[c[0]] || "circle-info", "mr"), c[1])];
    }), cur));
    var cat = HELP_CATS.filter(function (c) { return c[0] === cur; })[0] || HELP_CATS[0];
    box.appendChild(h("div", { class: "card" }, h("ol", null, cat[2].map(function (s) {
      return h("li", { style: { marginBottom: "10px" } }, h("b", null, s[0] + ". "), s[1]);
    }))));
    ST.math(box);
  });

  A.route("about", function (box) {
    var ab = A.me.about;
    var upd = h("div", { class: "upd" });
    A.head(box, t("О программе"));
    box.appendChild(h("div", { class: "card", style: { maxWidth: "640px" } },
      h("div", { style: { display: "flex", gap: "16px", alignItems: "center" } }, h("img", { src: "/icon.svg", alt: "", style: { width: "64px" } }),
        h("div", null, h("h1", null, ab.name + " " + ab.version), h("div", { class: "muted" }, t("Тестирование в локальной сети")))),
      h("p", null, t(ab.org)), h("p", null, t("Разработчик:") + " " + t(ab.author)), h("p", { class: "muted" }, ab.city),
      h("h2", null, t("Обновления")),
      h("p", null, t("Актуальная версия программы публикуется на GitHub:"), " ",
        h("a", { href: ab.releases.SchoolTest, target: "_blank", rel: "noopener" }, ab.releases.SchoolTest)),
      upd,
      h("p", { class: "muted small" }, t("Значки интерфейса — Font Awesome Free 6 (fontawesome.com), лицензия CC BY 4.0.")),
      h("p", null, t("Электронный журнал SchoolGrade (связь с SchoolTest: списки классов и отметки):"), " ",
        h("a", { href: ab.releases.SchoolGrade, target: "_blank", rel: "noopener" }, ab.releases.SchoolGrade)),
      h("p", { class: "muted small" }, t("Формулы отображаются библиотекой KaTeX (лицензия MIT)."))));
    upd.textContent = t("Проверка обновлений…");
    api("GET", "/api/update_check", null, { timeout: 15000 }).then(function (u) {
      upd.innerHTML = "";
      if (!u.enabled) upd.appendChild(h("span", { class: "muted" }, t("Автоматическая проверка обновлений выключена.")));
      else if (u.error) upd.appendChild(h("span", { class: "muted" }, t(u.error)));
      else if (u.newer) upd.appendChild(h("b", null, ST.tf("Доступна новая версия {0}", u.latest) + (u.published ? " (" + u.published + ")" : "") + ". ",
        h("a", { href: u.url, target: "_blank", rel: "noopener" }, t("Скачать"))));
      else upd.appendChild(h("span", { class: "ok" }, t("Установлена последняя версия.")));
      if (A.isAdmin()) upd.appendChild(h("div", { style: { marginTop: "6px" } }, A.check(t("Проверять наличие новой версии автоматически (нужен интернет; данные школы не передаются)"),
        u.enabled, function (v) { api("PUT", "/api/update_check", { enabled: v }).then(A.render).catch(A.err); })));
    }).catch(function () { upd.textContent = ""; });
  });
})();
