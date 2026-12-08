(function () {
  var S = window.meilleuriptvSettings || {};
  var number = (S.phone || "").replace(/\D/g, "");
  function waLink(msg) {
    return number ? "https://wa.me/" + number + "?text=" + encodeURIComponent(msg) : null;
  }

  // Bandeau d'information : bouton de fermeture mémorisé
  var notice = document.getElementById("notice");
  if (notice) {
    var closed = false;
    try { closed = localStorage.getItem("notice-closed") === "1"; } catch (e) {}
    if (closed) { notice.remove(); }
    else {
      var btn = document.createElement("button");
      btn.className = "notice-close"; btn.type = "button"; btn.setAttribute("aria-label", "Fermer le bandeau"); btn.textContent = "×";
      (notice.querySelector(".wrap") || notice).appendChild(btn);
      btn.addEventListener("click", function () {
        notice.remove();
        try { localStorage.setItem("notice-closed", "1"); } catch (e) {}
      });
    }
  }

  // Menu : page en cours en rouge (articles → « Blog »)
  var here = location.pathname.replace(/\/+$/, "/");
  var isPost = document.body.classList.contains("single-post");
  document.querySelectorAll(".site-header .wp-block-navigation-item__content").forEach(function (a) {
    var path;
    try { path = new URL(a.href, location.href).pathname; } catch (e) { return; }
    if (a.hash) return;
    if (path === here || (isPost && /\/blog\/$/.test(path))) {
      a.classList.add("is-current"); a.setAttribute("aria-current", "page");
    }
  });

  // Fenêtre de commande : le visiteur choisit son appareil, puis WhatsApp s'ouvre
  var orderBtns = document.querySelectorAll("[data-order-dur]");
  if (S.popup && number && orderBtns.length && typeof HTMLDialogElement === "function") {
    var devices = S.devices || [];
    var dlg = document.createElement("dialog");
    dlg.className = "order-dlg";
    dlg.setAttribute("aria-labelledby", "od-title");
    dlg.innerHTML =
      '<form class="od-form" method="dialog" novalidate>' +
        '<button type="button" class="od-close" aria-label="Fermer">✕</button>' +
        '<p class="od-kicker">Votre commande</p>' +
        '<h2 id="od-title" class="od-title"></h2>' +
        '<label class="od-field"><span>Votre appareil <b class="red">*</b></span>' +
          '<select name="device" required><option value="">Choisissez votre appareil…</option>' +
          devices.map(function (d) { return "<option>" + d.replace(/</g, "&lt;") + "</option>"; }).join("") +
          '</select><small class="od-err" hidden>Merci d’indiquer votre appareil.</small></label>' +
        '<label class="od-field"><span>Application utilisée <em>(facultatif)</em></span>' +
          '<input name="app" type="text" maxlength="60" placeholder="ex. IPTV Smarters, TiviMate…" autocomplete="off"></label>' +
        '<p class="od-label">Aperçu du message</p>' +
        '<pre class="od-preview"></pre>' +
        '<button type="submit" class="btn btn-red od-send">Envoyer sur WhatsApp</button>' +
        '<p class="od-note">Vous recevrez le lien de paiement sécurisé directement sur WhatsApp.</p>' +
      '</form>';
    document.body.appendChild(dlg);
    var f = dlg.querySelector("form"), current = null;
    var buildMsg = function () {
      return (S.order || "")
        .split("{duration}").join(current.dur)
        .split("{price}").join(current.price)
        .split("{currency}").join(S.currency || "€")
        .split("{device}").join(f.device.value || "(Smart TV, Fire Stick, box Android, iPhone…)")
        .split("{app}").join(f.app.value.trim() || "aucune pour le moment");
    };
    var refresh = function () { dlg.querySelector(".od-preview").textContent = buildMsg(); };
    f.device.addEventListener("change", function () { dlg.querySelector(".od-err").hidden = true; f.device.classList.remove("invalid"); refresh(); });
    f.app.addEventListener("input", refresh);
    dlg.querySelector(".od-close").addEventListener("click", function () { dlg.close(); });
    dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
    orderBtns.forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.preventDefault();
        current = { dur: btn.getAttribute("data-order-dur"), price: btn.getAttribute("data-order-price") };
        dlg.querySelector(".od-title").textContent = "Abonnement " + current.dur + " — " + current.price + " " + (S.currency || "€");
        dlg.querySelector(".od-err").hidden = true;
        f.device.classList.remove("invalid");
        refresh();
        dlg.showModal();
      });
    });
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      if (!f.device.value) {
        dlg.querySelector(".od-err").hidden = false; f.device.classList.add("invalid"); f.device.focus(); return;
      }
      window.open(waLink(buildMsg()), "_blank", "noopener");
      dlg.close();
    });
  }

  // Carrousel des guides
  document.querySelectorAll(".carousel").forEach(function (c) {
    var track = c.querySelector(".c-track");
    if (!track) return;
    var step = function () { return track.clientWidth * 0.8; };
    var prev = c.querySelector(".c-prev"), next = c.querySelector(".c-next");
    if (prev) prev.addEventListener("click", function () { track.scrollBy({ left: -step(), behavior: "smooth" }); });
    if (next) next.addEventListener("click", function () { track.scrollBy({ left: step(), behavior: "smooth" }); });
  });

  // FAQ : une seule question ouverte à la fois
  document.querySelectorAll(".faq-list").forEach(function (list) {
    var items = list.querySelectorAll("details");
    items.forEach(function (d) {
      d.addEventListener("toggle", function () {
        if (d.open) items.forEach(function (o) { if (o !== d) o.open = false; });
      });
    });
  });

  // Formulaire de contact → WhatsApp
  var form = document.getElementById("contact-form");
  if (form) form.addEventListener("submit", function (e) {
    e.preventDefault();
    var msg = (S.contact || "{message}")
      .split("{name}").join(form.name.value)
      .split("{subject}").join(form.subject.value)
      .split("{message}").join(form.message.value);
    var url = waLink(msg);
    if (url) window.open(url, "_blank", "noopener");
    else window.location.href = "mailto:?body=" + encodeURIComponent(msg);
  });
})();
