/* مانی رائیٹس ورق پلٹنے والا ریڈر (v3)
   بِلڈ ٹائم پر بنے ہوئے صفحات (.flip-page) پر چلتا ہے۔
   ڈیسک ٹاپ: دو صفحوں کا پھیلاؤ، پتّا (leaf) گھوم کر پلٹتا ہے۔
   موبائل (680 پکسل سے کم): ایک صفحہ، عارضی پتّا۔
   اردو (RTL): ریڑھ کی ہڈی دائیں، آگے = بائیں نصف / ArrowLeft،
   پلٹنا مثبت rotateY، مرکز دائیں کنارہ۔ انگریزی (LTR) میں سب الٹا۔
   ہندسہ ایڈ سائٹ کے samples/reader.js جیسا ہے؛ صفحہ بندی یہاں
   بِلڈ ٹائم پر build_site.py کرتا ہے، اس لیے دوبارہ ناپنے کی ضرورت نہیں۔
   آواز sound.js سے آتی ہے؛ نوٹس annotations.js سے جڑتے ہیں۔ */
(function () {
  'use strict';

  var book = document.getElementById('book');
  if (!book) return;
  var RTL = (book.getAttribute('data-dir') || 'rtl') === 'rtl';
  var EN = book.classList.contains('en');
  var bar = document.getElementById('progress-bar');
  var dotsEl = document.getElementById('dots');
  var prevBtn = document.getElementById('prevBtn');
  var nextBtn = document.getElementById('nextBtn');
  var countEl = document.getElementById('count');
  var RM = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var T = EN ? {
    page: 'Page', pages: 'Pages', of: 'of', to: 'to'
  } : {
    page: 'صفحہ', pages: 'صفحات', of: 'از', to: 'تا'
  };

  var pages = Array.prototype.slice.call(book.querySelectorAll('.flip-page'));
  var total = pages.length;
  var leaves = [];
  var spread = 0;   // ڈیسک ٹاپ: موجودہ پھیلاؤ
  var page = 0;     // موبائل: موجودہ صفحہ
  var flipping = false;
  var singlePageEl = null;

  function isSingle() {
    return window.matchMedia('(max-width: 680px)').matches;
  }
  function totalSpreads() { return Math.ceil(total / 2); }
  function blankHtml() { return '<div class="flip-page blank"></div>'; }

  /* ---------- خط کا سائز (پہلے والا رویہ برقرار) ---------- */
  var FONT_KEY = 'mani-writes-font-size';
  var sizes = [18, 20, 22, 24];
  var fidx = 1;
  try {
    var saved = parseInt(localStorage.getItem(FONT_KEY), 10);
    if (sizes.indexOf(saved) >= 0) fidx = sizes.indexOf(saved);
  } catch (e) { /* localStorage دستیاب نہیں */ }
  function applyFont() {
    book.style.fontSize = sizes[fidx] + 'px';
    try { localStorage.setItem(FONT_KEY, String(sizes[fidx])); } catch (e) { /* نظر انداز کریں */ }
  }
  var smaller = document.getElementById('font-smaller');
  var bigger = document.getElementById('font-bigger');
  if (smaller) smaller.addEventListener('click', function () {
    if (fidx > 0) { fidx--; applyFont(); }
  });
  if (bigger) bigger.addEventListener('click', function () {
    if (fidx < sizes.length - 1) { fidx++; applyFont(); }
  });
  applyFont();

  /* ---------- آواز کا بٹن ---------- */
  var soundBtn = document.getElementById('sound-toggle');
  function paintSoundBtn() {
    if (!soundBtn) return;
    var on = window.__mwSound ? window.__mwSound.isEnabled() : true;
    soundBtn.textContent = on ? 'آواز: آن' : 'آواز: بند';
  }
  if (soundBtn) soundBtn.addEventListener('click', function () {
    if (!window.__mwSound) return;
    window.__mwSound.setEnabled(!window.__mwSound.isEnabled());
    paintSoundBtn();
  });
  paintSoundBtn();

  function playFlipSound() {
    if (window.__mwSound) window.__mwSound.playFlip();
  }
  function emitFlip() {
    var cur = isSingle() ? page : Math.min(spread * 2 + 2, total - 1);
    try {
      window.dispatchEvent(new CustomEvent('mw-flip', { detail: { page: cur, pages: total } }));
    } catch (e) { /* نظر انداز کریں */ }
  }

  /* ---------- ڈیسک ٹاپ پھیلاؤ بنانا ---------- */
  function setLeafZ(leaf, z) { leaf.style.zIndex = String(z); }

  function buildDesktop() {
    book.classList.remove('single');
    book.innerHTML = '';
    var L = totalSpreads();
    var base = document.createElement('div');
    base.className = 'base';
    base.appendChild(pages[0].cloneNode(true));
    book.appendChild(base);
    leaves = [];
    for (var i = 0; i < L; i++) {
      var leaf = document.createElement('div');
      leaf.className = 'leaf';
      leaf.dataset.i = String(i);
      var front = pages[2 * i + 1], back = pages[2 * i + 2];
      var f = document.createElement('div');
      f.className = 'face front';
      f.appendChild(front ? front.cloneNode(true) : document.createElement('div'));
      if (!front) f.firstChild.className = 'flip-page blank';
      var b = document.createElement('div');
      b.className = 'face back';
      b.appendChild(back ? back.cloneNode(true) : document.createElement('div'));
      if (!back) b.firstChild.className = 'flip-page blank';
      leaf.appendChild(f);
      leaf.appendChild(b);
      book.appendChild(leaf);
      leaves.push(leaf);
    }
    applySpread(spread, true);
  }

  function applySpread(s, instant) {
    spread = Math.max(0, Math.min(totalSpreads() - 1, s));
    var L = leaves.length;
    if (instant || RM) { book.classList.add('noanim'); }
    leaves.forEach(function (leaf, i) {
      var flipped = i < spread;
      leaf.classList.toggle('flipped', flipped);
      setLeafZ(leaf, flipped ? i + 1 : L - i);
    });
    if (instant || RM) {
      void book.offsetWidth;
      book.classList.remove('noanim');
    }
    updateControls();
  }

  /* ---------- موبائل: ایک صفحہ ---------- */
  function renderSinglePage() {
    singlePageEl.innerHTML = '';
    singlePageEl.appendChild(pages[page].cloneNode(true));
    if (window.__mwNotes && window.__mwNotes.reapply) {
      window.__mwNotes.reapply(singlePageEl);
    }
  }
  function buildSingle() {
    book.classList.add('single');
    book.innerHTML = '';
    singlePageEl = document.createElement('div');
    singlePageEl.className = 'single-page';
    book.appendChild(singlePageEl);
    leaves = [];
    renderSinglePage();
    updateControls();
  }

  /* ---------- پلٹنا ---------- */
  /* اختتام اصل transition کے ختم ہونے پر ہو، مقررہ گھڑی پر نہیں:
     مقررہ 1000ms پر پتا ہٹانے سے پلٹا ہوا صفحہ پہلے غائب ہوتا تھا
     اور پرانا صفحہ لمحے بھر واپس نظر آتا تھا۔ */
  function leafCos(leaf) {
    var m = window.getComputedStyle(leaf).transform;
    if (m && m.indexOf('matrix3d') === 0) {
      return parseFloat(m.slice(9, -1).split(',')[0]);
    }
    return 1;
  }
  function finishFlip(leaf, toFlipped, fn) {
    if (RM) { fn(); return; }
    var done = false;
    function doneOnce() { if (!done) { done = true; fn(); } }
    function settled() {
      var c = leafCos(leaf);
      return toFlipped ? c <= -0.9995 : c >= 0.9995;
    }
    /* تکمیل پتّے کی اصل حالت سے ہو: جب تک زاویہ آخری حالت پر نہ پہنچے،
       انتظار کریں۔ مقررہ گھڑی صرف آخری سہارا ہے (چھپا ہوا ٹیب وغیرہ)۔ */
    var settledFrames = 0;
    function tick() {
      if (done) return;
      if (settled()) {
        settledFrames++;
        if (settledFrames >= 2) { doneOnce(); return; }
      } else {
        settledFrames = 0;
      }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
    leaf.addEventListener('transitionend', function (e) {
      if (e.target === leaf && e.propertyName === 'transform' && settled()) doneOnce();
    });
    setTimeout(doneOnce, 3000);
  }

  /* پتّا 90 درجے سے گزرے تو نیچے والا صفحہ بدلیں (اس لمحے پتّا
     کنارے پر کھڑا ہوتا ہے، تبدیلی نظر نہیں آتی) */
  function swapBeneathAtCrossing(leaf, swap) {
    var swapped = false;
    function once() { if (!swapped) { swapped = true; swap(); } }
    function tick() {
      if (swapped) return;
      if (leafCos(leaf) >= -0.02) { once(); return; }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
    return once;
  }

  function next() {
    if (flipping) return;
    if (isSingle()) {
      if (page >= total - 1) return;
      playFlipSound();
      flipping = true;
      var oldPage = page;
      page++;
      /* نیا صفحہ پہلے نیچے رکھیں: پتّا پلٹتے ہوئے اسی کو ظاہر کرے گا،
         پرانا صفحہ واپس نہیں آئے گا */
      renderSinglePage();
      var leaf = document.createElement('div');
      leaf.className = 'leaf';
      leaf.style.zIndex = '10';
      var f1 = document.createElement('div');
      f1.className = 'face front';
      f1.appendChild(pages[oldPage].cloneNode(true));
      var b1 = document.createElement('div');
      b1.className = 'face back';
      b1.appendChild(pages[page].cloneNode(true));
      leaf.appendChild(f1);
      leaf.appendChild(b1);
      book.appendChild(leaf);
      void leaf.offsetWidth;
      leaf.classList.add('flipped');
      finishFlip(leaf, true, function () {
        leaf.remove();
        flipping = false;
        updateControls();
        emitFlip();
      });
    } else {
      if (spread >= totalSpreads() - 1) return;
      playFlipSound();
      flipping = true;
      var lf = leaves[spread];
      setLeafZ(lf, totalSpreads() + 10);
      lf.classList.add('flipped');
      finishFlip(lf, true, function () {
        spread++;
        setLeafZ(lf, spread);
        flipping = false;
        updateControls();
        emitFlip();
      });
    }
  }

  function prev() {
    if (flipping) return;
    if (isSingle()) {
      if (page <= 0) return;
      playFlipSound();
      flipping = true;
      var oldPage = page;
      page--;
      var leaf = document.createElement('div');
      leaf.className = 'leaf flipped';
      leaf.style.zIndex = '10';
      var f1 = document.createElement('div');
      f1.className = 'face front';
      f1.appendChild(pages[page].cloneNode(true));
      var b1 = document.createElement('div');
      b1.className = 'face back';
      b1.appendChild(pages[oldPage].cloneNode(true));
      leaf.appendChild(f1);
      leaf.appendChild(b1);
      book.appendChild(leaf);
      void leaf.offsetWidth;
      leaf.classList.remove('flipped');
      var swapBeneath = swapBeneathAtCrossing(leaf, renderSinglePage);
      finishFlip(leaf, false, function () {
        swapBeneath();
        leaf.remove();
        flipping = false;
        updateControls();
        emitFlip();
      });
    } else {
      if (spread <= 0) return;
      playFlipSound();
      flipping = true;
      spread--;
      var lf = leaves[spread];
      setLeafZ(lf, totalSpreads() + 10);
      lf.classList.remove('flipped');
      finishFlip(lf, false, function () {
        setLeafZ(lf, totalSpreads() - spread);
        flipping = false;
        updateControls();
        emitFlip();
      });
    }
  }

  function goToPage(n, instant) {
    n = Math.max(0, Math.min(total - 1, n));
    if (isSingle()) {
      page = n;
      renderSinglePage();
    } else {
      applySpread(Math.floor(n / 2), instant !== false);
    }
    updateControls();
    emitFlip();
  }

  function goToUnit(unitId) {
    for (var i = 0; i < total; i++) {
      if (pages[i].getAttribute('data-unit') === unitId) { goToPage(i); return true; }
    }
    return false;
  }

  function goToNote(noteId, pid) {
    var root = book;
    var mark = root.querySelector('mark[data-note-id="' + noteId + '"]');
    if (mark) {
      mark.scrollIntoView({ behavior: 'smooth', block: 'center' });
      mark.classList.add('hl-flash');
      setTimeout(function () { mark.classList.remove('hl-flash'); }, 2000);
      return true;
    }
    /* موبائل میں صرف موجودہ صفحہ DOM میں ہے: pid سے صفحہ ڈھونڈیں */
    if (pid) {
      for (var i = 0; i < total; i++) {
        if (pages[i].querySelector('[data-pid="' + pid + '"]')) {
          goToPage(i);
          setTimeout(function () {
            var m = book.querySelector('mark[data-note-id="' + noteId + '"]');
            if (m) {
              m.scrollIntoView({ behavior: 'smooth', block: 'center' });
              m.classList.add('hl-flash');
              setTimeout(function () { m.classList.remove('hl-flash'); }, 2000);
            }
          }, 60);
          return true;
        }
      }
    }
    return false;
  }

  /* ---------- کنٹرول: نقطے، گنتی، پیش رفت ---------- */
  function updateControls() {
    var nDots = totalSpreads();
    var active = isSingle() ? Math.floor(page / 2) : spread;
    var MAX_DOTS = 12, start = 0;
    if (nDots > MAX_DOTS) {
      start = Math.max(0, Math.min(nDots - MAX_DOTS, active - Math.floor(MAX_DOTS / 2)));
    }
    if (dotsEl) {
      dotsEl.innerHTML = '';
      for (var i = start; i < Math.min(nDots, start + MAX_DOTS); i++) {
        (function (k) {
          var d = document.createElement('button');
          d.type = 'button';
          d.className = 'rd-dot' + (k === active ? ' on' : '');
          d.setAttribute('aria-label', String(k + 1));
          d.addEventListener('click', function () { goToPage(k * 2); });
          dotsEl.appendChild(d);
        })(i);
      }
    }
    var cur, first, last;
    if (isSingle()) {
      cur = page + 1;
      if (countEl) countEl.textContent = T.page + ' ' + cur + ' ' + T.of + ' ' + total;
      if (prevBtn) prevBtn.disabled = page <= 0;
      if (nextBtn) nextBtn.disabled = page >= total - 1;
    } else {
      first = spread * 2 + 1;
      last = Math.min(spread * 2 + 2, total);
      if (countEl) {
        countEl.textContent = first === last
          ? T.page + ' ' + first + ' ' + T.of + ' ' + total
          : T.pages + ' ' + first + ' ' + T.to + ' ' + last + ' ' + T.of + ' ' + total;
      }
      if (prevBtn) prevBtn.disabled = spread <= 0;
      if (nextBtn) nextBtn.disabled = spread >= nDots - 1;
      cur = last;
    }
    if (bar) bar.style.width = (total > 0 ? (cur / total) * 100 : 0) + '%';
  }

  /* ---------- واقعات ---------- */
  if (nextBtn) nextBtn.addEventListener('click', next);
  if (prevBtn) prevBtn.addEventListener('click', prev);

  document.addEventListener('keydown', function (e) {
    var tag = (e.target && e.target.tagName) || '';
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;
    if (e.key === 'ArrowLeft') { RTL ? next() : prev(); }
    else if (e.key === 'ArrowRight') { RTL ? prev() : next(); }
  });

  book.addEventListener('click', function (e) {
    if (e.target.closest('a,button,mark')) return;
    var sel = window.getSelection();
    if (sel && !sel.isCollapsed) return;
    var r = book.getBoundingClientRect();
    var left = (e.clientX - r.left) < r.width / 2;
    if (RTL) { left ? next() : prev(); } else { left ? prev() : next(); }
  });

  var tx = null, ty = null;
  book.addEventListener('touchstart', function (e) {
    tx = e.touches[0].clientX; ty = e.touches[0].clientY;
  }, { passive: true });
  book.addEventListener('touchend', function (e) {
    if (tx === null) return;
    var dx = e.changedTouches[0].clientX - tx;
    var dy = e.changedTouches[0].clientY - ty;
    tx = null; ty = null;
    if (Math.abs(dx) < 50 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
    if (RTL) { dx < 0 ? next() : prev(); } else { dx > 0 ? next() : prev(); }
  }, { passive: true });

  /* فہرست کے لنک: صحیح صفحے پر لے جائیں */
  document.querySelectorAll('.toc a[data-page]').forEach(function (a) {
    a.addEventListener('click', function (ev) {
      ev.preventDefault();
      var n = parseInt(a.getAttribute('data-page'), 10);
      if (!isNaN(n)) goToPage(n);
      var stage = document.getElementById('book-stage');
      if (stage) stage.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });

  /* ---------- سائز بدلنے پر دوبارہ بنائیں، جگہ برقرار رکھیں ---------- */
  var resizeTimer = null;
  var lastSingle = null;
  function anchorPage() {
    return isSingle() ? page : Math.min(spread * 2 + 1, total - 1);
  }
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      var s = isSingle();
      if (s === lastSingle) return;
      lastSingle = s;
      var anchor = anchorPage();
      if (s) { page = anchor; buildSingle(); }
      else { spread = Math.floor(anchor / 2); buildDesktop(); }
      if (window.__mwNotes && window.__mwNotes.reapplyAll) {
        window.__mwNotes.reapplyAll();
      }
    }, 300);
  });

  /* ---------- شروعات ---------- */
  lastSingle = isSingle();
  if (isSingle()) { buildSingle(); } else { buildDesktop(); }

  window.__mwReader = {
    next: next, prev: prev, goToPage: goToPage,
    goToUnit: goToUnit, goToNote: goToNote,
    state: function () {
      return {
        single: isSingle(), page: page, spread: spread,
        pages: total, spreads: totalSpreads(), rtl: RTL
      };
    }
  };
})();
