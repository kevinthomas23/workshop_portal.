/* Client-side validation for every <form data-validate>. Django re-validates everything on the server. */
(function () {
  "use strict";
  var ALLOWED_EXT = ["jpg", "jpeg", "png", "webp"];
  var MAX_MB = 2;
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

  function field(form, name) { return form.querySelector('[name="' + name + '"]'); }

  function customMessage(form, el) {
    var v = el.value;
    switch (el.name) {
      case "email":
      case "speaker_email":
        if (v && !EMAIL_RE.test(v)) return "Enter a valid email address.";
        break;
      case "title":
        if (v && v.trim().length < 5) return "Title must be at least 5 characters.";
        break;
      case "speaker_name":
        if (v && /\d/.test(v)) return "Speaker name cannot contain digits.";
        break;
      case "session_date":
        if (v) {
          var today = new Date(); today.setHours(0, 0, 0, 0);
          var d = new Date(v + "T00:00:00");
          var maxD = new Date(today); maxD.setFullYear(maxD.getFullYear() + 1);
          if (form.dataset.new === "true" && d < today) return "Session date cannot be in the past.";
          if (d > maxD) return "Session date must be within the next 12 months.";
        }
        break;
      case "seat_limit":
        if (v && (!/^\d+$/.test(v) || parseInt(v, 10) < 1 || parseInt(v, 10) > 1000)) return "Seat limit must be a whole number between 1 and 1000.";
        break;
      case "duration_minutes":
        if (v) {
          var mins = parseInt(v, 10);
          if (isNaN(mins) || mins < 30 || mins > 480) return "Duration must be between 30 and 480 minutes.";
          var start = field(form, "start_time");
          if (start && start.value) {
            var p = start.value.split(":");
            if (parseInt(p[0], 10) * 60 + parseInt(p[1], 10) + mins >= 24 * 60) return "The workshop must finish before midnight.";
          }
        }
        break;
      case "description":
        if (v && v.trim().length < 20) return "Description must be at least 20 characters.";
        break;
      case "password2":
        var p1 = field(form, "password1");
        if (p1 && v !== p1.value) return "Passwords do not match.";
        break;
      case "password1":
        if (v && v.length < 8) return "Password must be at least 8 characters.";
        break;
      case "profile_image":
      case "image":
        if (el.files && el.files.length) {
          var f = el.files[0];
          var ext = f.name.split(".").pop().toLowerCase();
          if (ALLOWED_EXT.indexOf(ext) === -1) return "Only JPG, PNG or WEBP images are allowed.";
          if (f.size > MAX_MB * 1024 * 1024) return "Image must be " + MAX_MB + " MB or smaller.";
        }
        break;
    }
    return "";
  }

  function showError(el, msg) {
    clearError(el);
    el.classList.add("invalid");
    var div = document.createElement("div");
    div.className = "client-error";
    div.textContent = msg;
    el.parentNode.appendChild(div);
  }
  function clearError(el) {
    el.classList.remove("invalid");
    var old = el.parentNode.querySelector(".client-error");
    if (old) old.remove();
  }

  function validateField(form, el) {
    if (!el.name || el.type === "hidden" || el.type === "submit" || el.type === "checkbox") return true;
    var msg = "";
    if (el.required && !el.value && el.type !== "file") msg = "This field is required.";
    else msg = customMessage(form, el);
    if (msg) { showError(el, msg); return false; }
    clearError(el);
    return true;
  }

  document.querySelectorAll("form[data-validate]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      var ok = true, first = null;
      form.querySelectorAll("input, select, textarea").forEach(function (el) {
        if (!validateField(form, el)) { ok = false; if (!first) first = el; }
      });
      if (!ok) { e.preventDefault(); first.focus(); }
    });
    form.querySelectorAll("input, select, textarea").forEach(function (el) {
      el.addEventListener("change", function () { validateField(form, el); });
    });
  });

  // Live preview of the chosen profile photo
  var fileInput = document.querySelector('input[type="file"][name="image"]');
  var preview = document.getElementById("photo-preview");
  if (fileInput && preview) {
    fileInput.addEventListener("change", function () {
      var f = fileInput.files[0];
      if (f && f.type.indexOf("image/") === 0) {
        preview.src = URL.createObjectURL(f);
        preview.hidden = false;
        var fb = document.getElementById("photo-fallback");
        if (fb) fb.hidden = true;
      }
    });
  }
})();
