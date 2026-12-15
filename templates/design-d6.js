/* Phase 4 D6 — fenêtre « Comment pouvons-nous vous aider ? » (4 choix WhatsApp).
   Déclencheurs : liens marqués data-wa-popup au build (bouton flottant, pilule du pied de page, liens génériques).
   Ouverture automatique : une seule fois par session, vers 70 % de la page, uniquement si data-auto="1"
   (pages de contenu) ; jamais après une fermeture par le visiteur. */
(function () {
  var pop = document.getElementById("wa-pop");
  if (!pop) return;
  var panel = pop.querySelector(".wa-pop__panel");
  var lastTrigger = null, closeTimer = null;
  var KEY_DONE = "mip_wa_pop_done";   // posée à l'ouverture auto ou à la fermeture : plus d'ouverture auto
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");

  function ss(get, val) {
    try { return get ? sessionStorage.getItem(KEY_DONE) : sessionStorage.setItem(KEY_DONE, val); } catch (e) { return null; }
  }
  function focusables() {
    return Array.prototype.slice.call(panel.querySelectorAll("a[href], button:not([disabled])"));
  }
  function isOpen() { return !pop.hidden && pop.classList.contains("is-open"); }

  function open(trigger) {
    if (isOpen()) return;
    clearTimeout(closeTimer);
    lastTrigger = trigger || null;
    pop.hidden = false;
    document.documentElement.classList.add("wa-pop-lock");
    // laisser le navigateur peindre l'état fermé avant l'animation d'ouverture
    requestAnimationFrame(function () { requestAnimationFrame(function () { pop.classList.add("is-open"); }); });
    if (reduce.matches) pop.classList.add("is-open");
    var first = panel.querySelector(".wa-pop__opt");
    if (first) first.focus({ preventScroll: true });
  }
  function close(byVisitor) {
    if (pop.hidden) return;
    pop.classList.remove("is-open");
    document.documentElement.classList.remove("wa-pop-lock");
    if (byVisitor) ss(false, "1");
    var done = function () { pop.hidden = true; };
    if (reduce.matches) done(); else closeTimer = setTimeout(done, 260);
    if (lastTrigger && document.contains(lastTrigger)) lastTrigger.focus({ preventScroll: true });
    lastTrigger = null;
  }

  // déclencheurs manuels (capture : passe avant les autres gestionnaires ; href conservé pour le cas sans JS)
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[data-wa-popup]");
    if (!a) return;
    e.preventDefault();
    e.stopPropagation();
    open(a);
  }, true);

  pop.addEventListener("click", function (e) {
    if (e.target.closest("[data-wa-close]")) { close(true); return; }
    if (e.target.closest(".wa-pop__opt")) {          // le lien WhatsApp s'ouvre (nouvel onglet), puis on ferme
      ss(false, "1");
      setTimeout(function () { close(false); }, 0);
    }
  });
  document.addEventListener("keydown", function (e) {
    if (!isOpen()) return;
    if (e.key === "Escape") { e.preventDefault(); close(true); return; }
    if (e.key === "Tab") {                          // piège de focus dans la fenêtre
      var f = focusables(); if (!f.length) return;
      var i = f.indexOf(document.activeElement);
      if (e.shiftKey && (i <= 0)) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && (i === f.length - 1 || i === -1)) { e.preventDefault(); f[0].focus(); }
    }
  });

  // ouverture automatique : une fois par session, vers 70 % de la page, pas quand le pied de page est à l'écran
  if (pop.getAttribute("data-auto") === "1" && !ss(true)) {
    var footer = document.querySelector(".site-footer"), footerVisible = false, ticking = false;
    if (footer && "IntersectionObserver" in window) {
      new IntersectionObserver(function (en) { footerVisible = en[0].isIntersecting; }).observe(footer);
    }
    var check = function () {
      ticking = false;
      if (ss(true)) { window.removeEventListener("scroll", onScroll); return; }
      var max = document.documentElement.scrollHeight - window.innerHeight;
      if (max <= 0) return;
      if (window.scrollY / max >= 0.7 && !footerVisible && !isOpen()) {
        ss(false, "1");
        window.removeEventListener("scroll", onScroll);
        open(null);
      }
    };
    var onScroll = function () { if (!ticking) { ticking = true; requestAnimationFrame(check); } };
    window.addEventListener("scroll", onScroll, { passive: true });
  }
})();
