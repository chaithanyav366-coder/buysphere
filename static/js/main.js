document.addEventListener("DOMContentLoaded", function () {
  // ---------- Mobile menu ----------
  var toggle = document.getElementById("menuToggle");
  var links = document.getElementById("navLinks");
  if (toggle && links) toggle.addEventListener("click", function () { links.classList.toggle("open"); });

  // ---------- Dismissible + auto-hiding alerts ----------
  document.querySelectorAll(".alert").forEach(function (a) {
    var close = a.querySelector(".close");
    if (close) close.addEventListener("click", function () { a.remove(); });
    setTimeout(function () { a.remove(); }, 5000);
  });

  // ---------- Quantity +/- steppers ----------
  document.querySelectorAll(".qty").forEach(function (box) {
    var input = box.querySelector("input");
    box.querySelectorAll("button").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var step = parseInt(btn.dataset.step, 10);
        var min = parseInt(input.min || "1", 10);
        var max = parseInt(input.max || "999", 10);
        var val = (parseInt(input.value, 10) || min) + step;
        input.value = Math.max(min, Math.min(max, val));
      });
    });
  });

  // ---------- Click sounds (no audio files needed) ----------
  var soundOn = true;
  try { soundOn = localStorage.getItem("bsSound") !== "off"; } catch (e) {}
  var ctx = null;

  function audio() {
    if (!ctx) {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      ctx = new AC();
    }
    if (ctx.state === "suspended") ctx.resume();
    return ctx;
  }

  function tone(freq, start, dur, type, vol) {
    var c = audio();
    if (!c) return;
    var o = c.createOscillator();
    var g = c.createGain();
    var t = c.currentTime + start;
    o.type = type || "sine";
    o.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol || 0.15, t + 0.01);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g);
    g.connect(c.destination);
    o.start(t);
    o.stop(t + dur + 0.02);
  }

  var sounds = {
    click:  function () { tone(660, 0, 0.08, "sine", 0.15); },
    add:    function () { tone(523, 0, 0.10, "triangle", 0.18); tone(784, 0.09, 0.16, "triangle", 0.18); },
    heart:  function () { tone(880, 0, 0.09, "sine", 0.15); tone(1175, 0.08, 0.14, "sine", 0.15); },
    remove: function () { tone(440, 0, 0.10, "sine", 0.15); tone(330, 0.09, 0.14, "sine", 0.15); },
    pick:   function () { tone(587, 0, 0.09, "triangle", 0.17); tone(880, 0.08, 0.15, "triangle", 0.17); }
  };

  function play(name) {
    if (soundOn && sounds[name]) sounds[name]();
  }

  function soundFor(el) {
    var form = el.closest("form");
    var action = form ? (form.getAttribute("action") || "") : "";
    if (action.indexOf("/cart/add/") !== -1) return "add";
    if (action.indexOf("/wishlist/toggle/") !== -1) return "heart";
    if (action.indexOf("/cart/remove/") !== -1 || action.indexOf("/cancel/") !== -1) return "remove";
    return "click";
  }

  document.addEventListener("click", function (e) {
    var el = e.target.closest("button, a.btn, a.thumb, .card h3 a, .cat-tile, .price-tiles a, .links a, .cat-bar a");
    if (!el || el.id === "soundToggle" || el.disabled) return;
    var name = soundFor(el);
    var isSubmit = el.tagName === "BUTTON" && el.type === "submit" && el.form;
    if (isSubmit && soundOn && !e.defaultPrevented) {
      // let the sound play before the page reloads
      e.preventDefault();
      play(name);
      var f = el.form;
      setTimeout(function () {
        if (f.requestSubmit) f.requestSubmit(el); else f.submit();
      }, 110);
      return;
    }
    var href = el.tagName === "A" ? el.getAttribute("href") : null;
    var isLink = href && href.charAt(0) !== "#" && !el.target && !e.ctrlKey && !e.metaKey && !e.shiftKey;
    if (isLink && soundOn && !e.defaultPrevented) {
      // let the sound play before the next page opens
      e.preventDefault();
      play(el.classList.contains("thumb") ? "pick" : name);
      var url = el.href;
      setTimeout(function () { window.location.href = url; }, 130);
      return;
    }
    play(name);
  });

  // ---------- Soft tick when the mouse moves over a product image ----------
  var lastHover = 0;
  document.addEventListener("mouseover", function (e) {
    var t = e.target.closest(".card .thumb");
    if (!t || t.contains(e.relatedTarget) || !soundOn) return;
    var now = Date.now();
    if (now - lastHover < 150) return;
    lastHover = now;
    tone(1046, 0, 0.05, "sine", 0.05);
  });

  // ---------- Sound on/off button (bottom-right corner) ----------
  var tgl = document.createElement("button");
  tgl.id = "soundToggle";
  tgl.type = "button";
  tgl.style.cssText = "position:fixed;right:18px;bottom:18px;z-index:99;width:46px;height:46px;border-radius:50%;border:0;background:#4f46e5;color:#fff;font-size:1.25rem;cursor:pointer;box-shadow:0 6px 18px rgba(0,0,0,.25)";
  function paint() {
    tgl.textContent = soundOn ? "🔊" : "🔇";
    tgl.title = soundOn ? "Sound on (click to mute)" : "Sound off (click to turn on)";
  }
  paint();
  tgl.addEventListener("click", function () {
    soundOn = !soundOn;
    try { localStorage.setItem("bsSound", soundOn ? "on" : "off"); } catch (e) {}
    paint();
    if (soundOn) play("click");
  });
  document.body.appendChild(tgl);
});