// Gentle fade-in as things scroll into view.
(function () {
  var els = document.querySelectorAll('.reveal');
  if (!('IntersectionObserver' in window)) { els.forEach(function (e) { e.classList.add('in'); }); return; }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
  }, { rootMargin: '0px 0px -40px 0px' });
  els.forEach(function (e) { io.observe(e); });
})();

// Photo slideshow: arrow buttons, swipe (native scroll), keyboard arrows.
document.querySelectorAll('[data-slideshow]').forEach(function (show) {
  var track = show.querySelector('.slides');
  var slides = show.querySelectorAll('.slide');
  var count = show.querySelector('[data-count]');
  function current() { return Math.round(track.scrollLeft / track.clientWidth); }
  function go(i) {
    i = (i + slides.length) % slides.length;
    track.scrollTo({ left: i * track.clientWidth, behavior: 'smooth' });
  }
  show.querySelector('[data-prev]').addEventListener('click', function () { go(current() - 1); });
  show.querySelector('[data-next]').addEventListener('click', function () { go(current() + 1); });
  track.addEventListener('scroll', function () { count.textContent = (current() + 1) + ' / ' + slides.length; });
  track.setAttribute('tabindex', '0');
  track.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowRight') { e.preventDefault(); go(current() + 1); }
    if (e.key === 'ArrowLeft') { e.preventDefault(); go(current() - 1); }
  });
});
