/* Phase 4 D4 — barre « Essai gratuit 24 h » (mobile ≤ 700 px).
   Visible après le héro (accueil) ou après le premier écran (autres pages) ;
   cachée quand les offres, une bande d'appel à l'action ou le pied de page sont à l'écran. */
(function () {
  var bar = document.getElementById("trial-bar");
  if (!bar || !("IntersectionObserver" in window)) return;
  var mq = window.matchMedia("(max-width: 700px)");
  var hero = document.querySelector(".hero-home");
  var zones = document.querySelectorAll("#offres, #formules, .plans, .end-cta, .cta-inline, .cta-box, .split-text .wp-block-buttons, .site-footer");
  var blocked = new Set(), ticking = false;

  function threshold() {
    if (hero) return hero.getBoundingClientRect().bottom + window.scrollY;
    return window.innerHeight;
  }
  function update() {
    ticking = false;
    var show = mq.matches && window.scrollY > threshold() && blocked.size === 0;
    bar.classList.toggle("is-visible", show);
    document.body.classList.toggle("trial-bar-on", show);
  }
  function schedule() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }

  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) blocked.add(e.target); else blocked.delete(e.target); });
    schedule();
  }, { rootMargin: "0px 0px 0px 0px", threshold: 0 });
  zones.forEach(function (z) { io.observe(z); });

  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule);
  if (mq.addEventListener) mq.addEventListener("change", schedule);
  update();
})();
