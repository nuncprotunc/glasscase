/* Consideration Matrix: the four diagrams. Each one is complete as it stands. Its markers move once, the
   first time enough of it is on screen, and again only if the reader selects "Play again". Nothing moves,
   and the button stays hidden, when the device asks for reduced motion (WCAG 2.2.2, 2.3.3). */
(function () {
  'use strict';
  var figs = Array.prototype.slice.call(document.querySelectorAll('[data-mx-fig]'));
  if (!figs.length || !window.matchMedia) return;
  var still = window.matchMedia('(prefers-reduced-motion: reduce)');

  function play(fig) {
    fig.classList.remove('is-playing');
    void fig.offsetWidth;                       // lets the same animation start again
    fig.classList.add('is-playing');
  }
  function setButtons() {
    figs.forEach(function (fig) {
      fig.querySelector('.mx-fig__again').hidden = still.matches;
      if (still.matches) fig.classList.remove('is-playing');
    });
  }
  figs.forEach(function (fig) {
    fig.querySelector('.mx-fig__again').addEventListener('click', function () { play(fig); });
  });
  setButtons();
  if (still.addEventListener) still.addEventListener('change', setButtons);

  /* "Enough" is most of the diagram, or most of the screen when the diagram is taller than the screen.
     A diagram in a closed fold is not on screen, so it waits until the fold is open. */
  if (!('IntersectionObserver' in window)) return;
  var steps = [];
  for (var i = 1; i <= 20; i++) steps.push(i / 20);
  var seen = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      var screen = e.rootBounds ? e.rootBounds.height : window.innerHeight;
      if (!e.isIntersecting || (e.intersectionRatio < 0.7 && e.intersectionRect.height < screen * 0.6)) return;
      seen.unobserve(e.target);
      if (!still.matches) play(e.target);
    });
  }, { threshold: steps });
  figs.forEach(function (fig) { seen.observe(fig); });
})();
