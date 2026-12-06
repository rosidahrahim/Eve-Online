/* Pertama Trading: floating "Back to top" button, added to every page. */
(function () {
  var b = document.createElement("button");
  b.type = "button";
  b.className = "pt-top";
  b.setAttribute("aria-label", "Back to top");
  b.setAttribute("title", "Back to top");
  b.setAttribute("data-nodoc", "");
  b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5"/><path d="M5 12l7-7 7 7"/></svg>';
  document.body.appendChild(b);
  var on = false;
  function update() {
    var show = (window.pageYOffset || document.documentElement.scrollTop || 0) > 400;
    if (show !== on) { on = show; b.classList.toggle("show", show); }
  }
  window.addEventListener("scroll", update, { passive: true });
  update();
  b.addEventListener("click", function () {
    var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: 0, behavior: calm ? "auto" : "smooth" });
  });
})();
