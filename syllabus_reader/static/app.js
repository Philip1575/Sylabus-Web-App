// Front-end behaviour: drag & drop upload, review-form editing, dashboard filters.
// AI assistance: written with help from Claude Code (Anthropic), https://claude.ai/code/session_01KsMxQtFXHXr9To9951qvvC
(function () {
  "use strict";

  // ---- Upload page -------------------------------------------------------------------------
  var zone = document.getElementById("dropzone");
  if (zone) {
    var input = document.getElementById("file-input"), list = document.getElementById("file-list"),
        btn = document.getElementById("upload-btn");
    var show = function () {
      list.innerHTML = "";
      Array.prototype.forEach.call(input.files, function (f) {
        var li = document.createElement("li");
        li.textContent = f.name + " (" + Math.max(1, Math.round(f.size / 1024)) + " KB)";  // textContent: no HTML injection
        list.appendChild(li);
      });
      btn.disabled = input.files.length === 0;
    };
    ["dragenter", "dragover"].forEach(function (ev) {
      zone.addEventListener(ev, function (e) { e.preventDefault(); zone.classList.add("over"); });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      zone.addEventListener(ev, function (e) { e.preventDefault(); zone.classList.remove("over"); });
    });
    zone.addEventListener("drop", function (e) { input.files = e.dataTransfer.files; show(); });
    input.addEventListener("change", show);
    show();
  }

  // ---- Review page -------------------------------------------------------------------------
  var form = document.getElementById("review-form");
  if (form) {
    var field = function (row, name) { return row.querySelector('[data-f="' + name + '"]'); };
    var updateTotal = function (course) {
      var total = 0;
      course.querySelectorAll('[data-list="grading"] tbody tr').forEach(function (r) {
        total += parseFloat(field(r, "weight").value) || 0;
      });
      var badge = course.querySelector("[data-total]");
      badge.textContent = (Math.round(total * 100) / 100) + "% of 100%";
      badge.classList.toggle("bad", Math.abs(total - 100) > 1);
    };
    var rowHtml = {
      grading: '<td><input class="in" data-f="label" aria-label="Component"></td>' +
        '<td><input class="in num" data-f="weight" type="number" min="0" max="100" step="0.5" aria-label="Weight"></td>',
      events: '<td><input type="checkbox" data-f="include" checked aria-label="Keep this item"></td>' +
        '<td><input class="in" data-f="date" type="date" aria-label="Date"></td>' +
        '<td><input class="in wide" data-f="title" aria-label="Title"></td>' +
        '<td><select class="in" data-f="kind" aria-label="Type"><option value="exam">Exam</option>' +
        '<option value="assignment" selected>Assignment</option></select></td>'
    };
    form.addEventListener("click", function (e) {
      var course = e.target.closest(".course");
      if (e.target.matches("[data-remove]")) {
        e.target.closest("tr").remove();
        updateTotal(course);
      } else if (e.target.matches("[data-add]")) {
        var kind = e.target.getAttribute("data-add"), tr = document.createElement("tr");
        tr.innerHTML = rowHtml[kind] + '<td><button type="button" class="x" data-remove aria-label="Remove row">&times;</button></td>';
        course.querySelector('[data-list="' + kind + '"] tbody').appendChild(tr);
        field(tr, kind === "grading" ? "label" : "date").focus();
      }
    });
    form.addEventListener("input", function (e) { updateTotal(e.target.closest(".course")); });
    form.querySelectorAll(".course").forEach(updateTotal);

    var meetingOf = function (c) {
      var box = c.querySelector("[data-meeting]"), m = { days: [] };
      box.querySelectorAll("[data-day]").forEach(function (d) { if (d.checked) m.days.push(d.getAttribute("data-day")); });
      box.querySelectorAll("[data-m]").forEach(function (i) { m[i.getAttribute("data-m")] = i.value; });
      return m;
    };
    form.addEventListener("submit", function () {
      var courses = [];
      form.querySelectorAll(".course").forEach(function (c) {
        var rows = function (list, names) {
          return Array.prototype.map.call(c.querySelectorAll('[data-list="' + list + '"] tbody tr'), function (r) {
            var o = {};
            names.forEach(function (n) {
              var el = field(r, n);
              o[n] = el.type === "checkbox" ? el.checked : el.value;
            });
            return o;
          });
        };
        courses.push({
          code: field(c.querySelector(".course-head"), "code").value,
          name: field(c.querySelector(".course-head"), "name").value,
          term: field(c.querySelector(".course-head"), "term").value,
          meeting: meetingOf(c),
          grading: rows("grading", ["label", "weight"]),
          events: rows("events", ["include", "date", "title", "kind"])
        });
      });
      document.getElementById("payload").value = JSON.stringify({ courses: courses });
    });
  }

  // ---- Dashboard reminder choice is copied into each download form ----------------------------
  var reminder = document.getElementById("reminder");
  if (reminder) {
    var sync = function () {
      document.querySelectorAll("[data-reminder]").forEach(function (i) { i.value = reminder.value; });
    };
    reminder.addEventListener("change", sync);
    sync();
  }

  // ---- Dashboard filters -------------------------------------------------------------------
  document.querySelectorAll(".chip").forEach(function (chip) {
    chip.addEventListener("click", function () {
      var kind = chip.getAttribute("data-filter");
      document.querySelectorAll(".chip").forEach(function (c) { c.classList.toggle("on", c === chip); });
      document.querySelectorAll(".item").forEach(function (item) {
        item.hidden = kind !== "all" && item.getAttribute("data-kind") !== kind;
      });
    });
  });
})();
