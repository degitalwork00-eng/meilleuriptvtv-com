/* Phase 4 D5 — FAQ en accordéon : bouton + aria-expanded, une question ouverte à la fois (comme avant).
   Le texte des réponses reste toujours dans le DOM ; seule la classe is-open change. */
(function () {
  document.querySelectorAll(".faq-list").forEach(function (list) {
    var items = list.querySelectorAll(".faq-item");
    function set(item, open) {
      item.classList.toggle("is-open", open);
      var b = item.querySelector(".faq-q");
      if (b) b.setAttribute("aria-expanded", open ? "true" : "false");
    }
    items.forEach(function (item) {
      var b = item.querySelector(".faq-q");
      if (!b) return;
      b.addEventListener("click", function () {
        var open = !item.classList.contains("is-open");
        if (open) items.forEach(function (o) { if (o !== item) set(o, false); });
        set(item, open);
      });
    });
  });
})();
