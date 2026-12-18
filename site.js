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

// Bookshelf: click a spine to slide its cover out; spines borrow each cover's color.
document.querySelectorAll('.shelf').forEach(function (shelf) {
  var books = shelf.querySelectorAll('.shelf-book');
  var cap = shelf.parentNode.querySelector('.shelf-caption');
  function show(book) {
    books.forEach(function (b) {
      var on = b === book;
      b.classList.toggle('open', on);
      b.querySelector('.spine').setAttribute('aria-expanded', on ? 'true' : 'false');
      b.querySelector('.spine-cover').tabIndex = on ? 0 : -1;
    });
    if (!cap) return;
    cap.querySelector('.book-title').textContent = book.dataset.title;
    cap.querySelector('.book-author').textContent = book.dataset.author;
    cap.querySelector('.book-link').href = book.dataset.link;
  }
  books.forEach(function (book) {
    book.querySelector('.spine').addEventListener('click', function () {
      show(book);
      var left = book.offsetLeft - shelf.offsetLeft - 24;
      if (left < shelf.scrollLeft || left + 220 > shelf.scrollLeft + shelf.clientWidth) shelf.scrollTo({ left: left, behavior: 'smooth' });
    });
    var img = book.querySelector('img');
    if (!img) return;
    function tint() {
      try {
        var c = document.createElement('canvas'); c.width = c.height = 12;
        var x = c.getContext('2d'); x.drawImage(img, 0, 0, 12, 12);
        var d = x.getImageData(0, 0, 12, 12).data, r = 0, g = 0, bl = 0, n = d.length / 4;
        for (var i = 0; i < d.length; i += 4) { r += d[i]; g += d[i + 1]; bl += d[i + 2]; }
        r = Math.round(r / n); g = Math.round(g / n); bl = Math.round(bl / n);
        var spine = book.querySelector('.spine');
        spine.style.setProperty('--spine', 'rgb(' + r + ',' + g + ',' + bl + ')');
        spine.style.setProperty('--spine-ink', (0.299 * r + 0.587 * g + 0.114 * bl) > 150 ? '#1a1a1a' : '#fbfaf7');
      } catch (e) { /* cover not readable: keep the neutral spine */ }
    }
    if (img.complete && img.naturalWidth) tint(); else img.addEventListener('load', tint);
  });
  var first = shelf.querySelector('.shelf-book.open') || books[0];
  if (first) show(first);
});
