// Murder Mystery Vault: the only script on the site. No libraries.
// Shows the mobile sticky buy bar once the main buy button scrolls out of view.
(function () {
  var bar = document.querySelector('.sticky-bar');
  var anchor = document.querySelector('[data-buy-anchor]');
  if (!bar || !anchor || !('IntersectionObserver' in window)) {
    if (bar) bar.classList.add('is-on');
    return;
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      bar.classList.toggle('is-on', !e.isIntersecting);
    });
  }, { rootMargin: '0px 0px -10% 0px' });
  io.observe(anchor);
})();
